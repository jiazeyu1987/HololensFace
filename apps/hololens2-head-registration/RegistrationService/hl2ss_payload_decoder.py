"""HL2SS PV and depth payload decoding for field-session registration input."""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
from typing import Any

import numpy as np

PV_PAYLOAD_MODES = {"DECODED", "RAW_PACKED"}
DEPTH_PAYLOAD_MODES = {"DECODED", "RAW_LONG_THROW", "RAW_AHAT"}
DEPTH_MODES = {"LONG_THROW", "AHAT"}


class HL2SSPayloadDecodeError(ValueError):
    """Raised when HL2SS payload evidence cannot be decoded for registration."""


@dataclass(frozen=True)
class DecodedHoloLensPayloads:
    frame_bgr: Any
    depth_m: list[list[float]]
    depth_intrinsics: Any
    camera_matrix: list[list[float]]


@dataclass(frozen=True)
class HoloLensPayloadDecoderConfig:
    hl2ss_module: Any
    hl2ss_3dcv_module: Any
    pv_payload_mode: str
    depth_payload_mode: str
    depth_mode: str
    pv_width: int
    pv_height: int
    depth_scale: Any
    depth_intrinsics: Any
    depth_decoder: Any | None = None
    pv_image_decoder: Any | None = None

    def validate(self) -> None:
        if self.pv_payload_mode not in PV_PAYLOAD_MODES:
            raise HL2SSPayloadDecodeError("pv_payload_mode must be DECODED or RAW_PACKED")
        if self.depth_payload_mode not in DEPTH_PAYLOAD_MODES:
            raise HL2SSPayloadDecodeError("depth_payload_mode must be DECODED, RAW_LONG_THROW, or RAW_AHAT")
        if self.depth_mode not in DEPTH_MODES:
            raise HL2SSPayloadDecodeError("depth_mode must be LONG_THROW or AHAT")
        if self.pv_payload_mode == "RAW_PACKED" and not callable(getattr(self.hl2ss_module, "unpack_pv", None)):
            raise HL2SSPayloadDecodeError("hl2ss_module.unpack_pv is required")
        if self.pv_payload_mode == "RAW_PACKED" and not callable(getattr(self.pv_image_decoder, "decode", None)):
            raise HL2SSPayloadDecodeError("PV image decoder is required for RAW_PACKED payloads")
        if not callable(getattr(self.hl2ss_3dcv_module, "rm_depth_normalize", None)):
            raise HL2SSPayloadDecodeError("hl2ss_3dcv_module.rm_depth_normalize is required")
        if self.depth_payload_mode == "RAW_LONG_THROW" and self.depth_mode != "LONG_THROW":
            raise HL2SSPayloadDecodeError("RAW_LONG_THROW depth payload mode requires LONG_THROW depth mode")
        if self.depth_payload_mode == "RAW_AHAT" and self.depth_mode != "AHAT":
            raise HL2SSPayloadDecodeError("RAW_AHAT depth payload mode requires AHAT depth mode")
        if self.depth_payload_mode != "DECODED" and self.depth_decoder is None:
            raise HL2SSPayloadDecodeError("depth decoder is required for raw depth payloads")
        _require_positive_integer(self.pv_width, "pv_width")
        _require_positive_integer(self.pv_height, "pv_height")
        if self.depth_intrinsics is None or not callable(getattr(self.depth_intrinsics, "validate", None)):
            raise HL2SSPayloadDecodeError("depth_intrinsics validation is required")
        try:
            self.depth_intrinsics.validate()
        except Exception as exc:
            raise HL2SSPayloadDecodeError(f"depth_intrinsics are invalid: {exc}") from exc
        _validate_depth_scale(self.depth_scale, self.depth_intrinsics)
        if self.depth_decoder is not None and not _has_depth_decode_entry(self.depth_decoder):
            raise HL2SSPayloadDecodeError("depth decoder must provide decode or be callable")


class HL2SSPayloadDecoder:
    def __init__(self, config: HoloLensPayloadDecoderConfig) -> None:
        config.validate()
        self.config = config

    def decode(self, *, rgb_frame: object, depth_frame: object) -> DecodedHoloLensPayloads:
        pv_frame = self._pv_frame(getattr(rgb_frame, "raw_payload", None))
        frame_bgr = _bgr_image_from_pv_frame(
            pv_frame.image,
            width=self.config.pv_width,
            height=self.config.pv_height,
        )
        camera_matrix = _opencv_camera_matrix(
            pv_frame.focal_length,
            pv_frame.principal_point,
            width=self.config.pv_width,
            height=self.config.pv_height,
        )
        depth_payload = self._depth_payload(getattr(depth_frame, "raw_payload", None))
        depth_m = self._normalize_depth(depth_payload.depth)
        _require_matching_depth_dimensions(depth_m, self.config.depth_intrinsics)
        if frame_bgr.shape[0] != self.config.depth_intrinsics.height:
            raise HL2SSPayloadDecodeError("PV image height must match aligned depth intrinsics")
        if frame_bgr.shape[1] != self.config.depth_intrinsics.width:
            raise HL2SSPayloadDecodeError("PV image width must match aligned depth intrinsics")
        return DecodedHoloLensPayloads(
            frame_bgr=frame_bgr,
            depth_m=depth_m,
            depth_intrinsics=self.config.depth_intrinsics,
            camera_matrix=camera_matrix,
        )

    def _pv_frame(self, payload: object) -> object:
        if self.config.pv_payload_mode == "DECODED":
            return _decoded_pv_frame(payload)
        unpacked = self._unpack_raw_pv(payload)
        image = _decode_raw_pv_image(unpacked.image, self.config.pv_image_decoder)
        return _PvFrameValues(
            image=image,
            focal_length=unpacked.focal_length,
            principal_point=unpacked.principal_point,
        )

    def _unpack_raw_pv(self, payload: object) -> object:
        if not isinstance(payload, (bytes, bytearray, memoryview)):
            raise HL2SSPayloadDecodeError("RAW_PACKED PV payload must be bytes-like")
        if len(bytes(payload)) <= 16:
            raise HL2SSPayloadDecodeError("RAW_PACKED PV payload must contain image bytes and calibration")
        try:
            return self.config.hl2ss_module.unpack_pv(payload)
        except Exception as exc:
            raise HL2SSPayloadDecodeError(f"PV payload cannot be unpacked: {exc}") from exc

    def _depth_payload(self, payload: object) -> object:
        if self.config.depth_payload_mode == "DECODED":
            if not hasattr(payload, "depth"):
                raise HL2SSPayloadDecodeError("decoded depth payload must expose depth")
            return payload
        return _decoded_depth_payload(payload, self.config.depth_decoder)

    def _normalize_depth(self, depth: object) -> list[list[float]]:
        try:
            normalized = self.config.hl2ss_3dcv_module.rm_depth_normalize(depth, self.config.depth_scale)
        except Exception as exc:
            raise HL2SSPayloadDecodeError(f"depth payload cannot be normalized: {exc}") from exc
        return _depth_rows_m(normalized)


def _has_depth_decode_entry(depth_decoder: object) -> bool:
    return callable(depth_decoder) or callable(getattr(depth_decoder, "decode", None))


@dataclass(frozen=True)
class _PvFrameValues:
    image: Any
    focal_length: Any
    principal_point: Any


def _decoded_pv_frame(payload: object) -> object:
    if not all(hasattr(payload, name) for name in ("image", "focal_length", "principal_point")):
        raise HL2SSPayloadDecodeError("decoded PV payload must expose image, focal_length, and principal_point")
    return payload


def _decode_raw_pv_image(image_payload: object, pv_image_decoder: object) -> object:
    if not isinstance(image_payload, (bytes, bytearray, memoryview)):
        raise HL2SSPayloadDecodeError("RAW_PACKED PV image payload must be bytes-like")
    if not bytes(image_payload):
        raise HL2SSPayloadDecodeError("RAW_PACKED PV image payload is empty")
    try:
        image = pv_image_decoder.decode(bytes(image_payload), "bgr24")
    except Exception as exc:
        raise HL2SSPayloadDecodeError(f"PV image decode failed: {exc}") from exc
    if image is None:
        raise HL2SSPayloadDecodeError("PV image decoder returned no image")
    return image


def _bgr_image_from_pv_frame(image: object, *, width: int, height: int) -> Any:
    shape = getattr(image, "shape", None)
    dtype = getattr(image, "dtype", None)
    if shape is not None:
        if tuple(shape) != (height, width, 3):
            raise HL2SSPayloadDecodeError("PV image dimensions must match configured BGR size")
        if str(dtype) != "uint8":
            raise HL2SSPayloadDecodeError("PV image must be uint8 BGR")
        return image
    raise HL2SSPayloadDecodeError("PV image must be decoded uint8 BGR")


def _opencv_camera_matrix(
    focal_length: object,
    principal_point: object,
    *,
    width: int,
    height: int,
) -> list[list[float]]:
    fx_raw, fy_raw = _float32_pair(focal_length, "PV focal length")
    cx, cy = _float32_pair(principal_point, "PV principal point")
    fx = abs(fx_raw)
    fy = abs(fy_raw)
    if fx <= 0.0 or fy <= 0.0:
        raise HL2SSPayloadDecodeError("PV focal length values must be nonzero")
    if cx < 0.0 or cy < 0.0 or cx >= float(width) or cy >= float(height):
        raise HL2SSPayloadDecodeError("PV principal point must be inside the image")
    return [
        [fx, 0.0, cx],
        [0.0, fy, cy],
        [0.0, 0.0, 1.0],
    ]


def _decoded_depth_payload(payload: object, depth_decoder: object | None) -> object:
    if depth_decoder is None:
        raise HL2SSPayloadDecodeError("depth decoder is required for raw depth payloads")
    try:
        if callable(getattr(depth_decoder, "decode", None)):
            decoded = depth_decoder.decode(payload)
        else:
            decoded = depth_decoder(payload)
    except Exception as exc:
        raise HL2SSPayloadDecodeError(f"depth payload cannot be decoded: {exc}") from exc
    if not hasattr(decoded, "depth"):
        raise HL2SSPayloadDecodeError("decoded depth payload must expose depth")
    return decoded


def _depth_rows_m(depth: object) -> list[list[float]]:
    shape = getattr(depth, "shape", None)
    if shape is not None:
        if len(shape) != 2:
            raise HL2SSPayloadDecodeError("depth payload must be a 2D grid")
        rows = [[depth[row, column] for column in range(shape[1])] for row in range(shape[0])]
    else:
        if not isinstance(depth, list) or not depth:
            raise HL2SSPayloadDecodeError("depth payload must be a 2D grid")
        rows = depth
    result: list[list[float]] = []
    width: int | None = None
    for row in rows:
        if not isinstance(row, (list, tuple)) or not row:
            raise HL2SSPayloadDecodeError("depth payload rows must be non-empty")
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise HL2SSPayloadDecodeError("depth payload rows must have consistent width")
        depth_row: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, Real):
                raise HL2SSPayloadDecodeError("depth values must be numeric")
            if not math.isfinite(float(value)):
                raise HL2SSPayloadDecodeError("depth values must be finite")
            if float(value) < 0.0:
                raise HL2SSPayloadDecodeError("depth values must be non-negative")
            depth_row.append(float(value))
        result.append(depth_row)
    return result


def _require_matching_depth_dimensions(depth_m: list[list[float]], intrinsics: Any) -> None:
    if len(depth_m) != intrinsics.height:
        raise HL2SSPayloadDecodeError("depth dimensions must match aligned depth intrinsics")
    for row in depth_m:
        if len(row) != intrinsics.width:
            raise HL2SSPayloadDecodeError("depth dimensions must match aligned depth intrinsics")


def _validate_depth_scale(value: object, intrinsics: Any) -> None:
    shape = getattr(value, "shape", None)
    if shape is not None:
        if tuple(shape) != (intrinsics.height, intrinsics.width):
            raise HL2SSPayloadDecodeError("depth_scale dimensions must match aligned depth intrinsics")
        for row in range(intrinsics.height):
            for column in range(intrinsics.width):
                _require_positive_number(value[row, column], "depth_scale")
        return
    if isinstance(value, list):
        if len(value) != intrinsics.height:
            raise HL2SSPayloadDecodeError("depth_scale dimensions must match aligned depth intrinsics")
        for row in value:
            if not isinstance(row, (list, tuple)) or len(row) != intrinsics.width:
                raise HL2SSPayloadDecodeError("depth_scale dimensions must match aligned depth intrinsics")
            for item in row:
                _require_positive_number(item, "depth_scale")
        return
    _require_positive_number(value, "depth_scale")


def _float32_pair(values: object, label: str) -> tuple[float, float]:
    shape = getattr(values, "shape", None)
    dtype = getattr(values, "dtype", None)
    if shape is None or dtype is None or tuple(shape) != (2,) or str(dtype) != "float32":
        raise HL2SSPayloadDecodeError(f"{label} must be float32[2]")
    first = values[0]
    second = values[1]
    return (_finite_number(first, label), _finite_number(second, label))


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise HL2SSPayloadDecodeError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise HL2SSPayloadDecodeError(f"{label} must be finite")
    return number


def _require_positive_number(value: object, label: str) -> None:
    number = _finite_number(value, label)
    if number <= 0.0:
        raise HL2SSPayloadDecodeError(f"{label} must be positive")


def _require_positive_integer(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise HL2SSPayloadDecodeError(f"{label} must be an integer")
    if value <= 0:
        raise HL2SSPayloadDecodeError(f"{label} must be positive")
