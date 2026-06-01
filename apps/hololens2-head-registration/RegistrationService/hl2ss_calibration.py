"""Local HL2SS calibration evidence for field-session depth decoding."""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
from pathlib import Path
from typing import Any

import numpy as np

import importlib.util
import sys


ROOT = Path(__file__).resolve().parents[1]
POINT_CLOUD_PATH = ROOT / "RegistrationService" / "point_cloud.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


point_cloud = _load_module("head_registration_point_cloud_for_hl2ss_calibration", POINT_CLOUD_PATH)

DEPTH_MODES = {"LONG_THROW", "AHAT"}


class HL2SSCalibrationError(ValueError):
    """Raised when local HoloLens calibration evidence is incomplete or invalid."""


@dataclass(frozen=True)
class HL2SSDepthCalibrationConfig:
    hl2ss_module: Any
    hl2ss_3dcv_module: Any
    calibration_root: str | Path
    depth_mode: str

    def validate(self) -> None:
        if self.depth_mode not in DEPTH_MODES:
            raise HL2SSCalibrationError("depth_mode must be LONG_THROW or AHAT")
        root = Path(self.calibration_root)
        if not root.exists() or not root.is_dir():
            raise HL2SSCalibrationError("calibration_root must be an existing directory")
        if not callable(getattr(self.hl2ss_module, "get_port_name", None)):
            raise HL2SSCalibrationError("hl2ss_module.get_port_name is required")
        if not callable(getattr(self.hl2ss_3dcv_module, "_load_calibration_rm", None)):
            raise HL2SSCalibrationError("hl2ss_3dcv_module._load_calibration_rm is required")
        if not callable(getattr(self.hl2ss_3dcv_module, "rm_depth_compute_rays", None)):
            raise HL2SSCalibrationError("hl2ss_3dcv_module.rm_depth_compute_rays is required")


@dataclass(frozen=True)
class HL2SSDepthCalibrationEvidence:
    depth_mode: str
    depth_intrinsics: Any
    normalization_scale: list[list[float]]
    depth_rays: Any
    depth_camera_extrinsics_matrix4x4: list[list[float]]
    calibration_directory: str


def load_depth_calibration_for_decoder(config: HL2SSDepthCalibrationConfig) -> HL2SSDepthCalibrationEvidence:
    config.validate()
    port = _depth_port(config.hl2ss_module, config.depth_mode)
    port_name = _port_name(config.hl2ss_module, port)
    calibration_directory = Path(config.calibration_root) / port_name
    _require_calibration_files(calibration_directory, config.depth_mode)
    try:
        calibration = config.hl2ss_3dcv_module._load_calibration_rm(port, str(calibration_directory))
    except Exception as exc:
        raise HL2SSCalibrationError(f"local depth calibration cannot be loaded: {exc}") from exc

    width, height = _depth_dimensions(config.hl2ss_module, config.depth_mode)
    intrinsics = _depth_intrinsics(calibration, width=width, height=height)
    extrinsics = _matrix4x4_rows(getattr(calibration, "extrinsics", None), "depth extrinsics")
    raw_scale = _depth_raw_scale(config.hl2ss_module, calibration, config.depth_mode)
    uv2xy = _uv2xy(getattr(calibration, "uv2xy", None), width=width, height=height)
    try:
        rays, normalization_scale = config.hl2ss_3dcv_module.rm_depth_compute_rays(uv2xy, raw_scale)
    except Exception as exc:
        raise HL2SSCalibrationError(f"depth rays cannot be computed: {exc}") from exc
    scale_grid = _scale_grid(normalization_scale, width=width, height=height)
    return HL2SSDepthCalibrationEvidence(
        depth_mode=config.depth_mode,
        depth_intrinsics=intrinsics,
        normalization_scale=scale_grid,
        depth_rays=rays,
        depth_camera_extrinsics_matrix4x4=extrinsics,
        calibration_directory=str(calibration_directory),
    )


def _depth_port(hl2ss_module: Any, depth_mode: str) -> int:
    stream_port = getattr(hl2ss_module, "StreamPort", None)
    if stream_port is None:
        raise HL2SSCalibrationError("hl2ss StreamPort is required")
    if depth_mode == "AHAT":
        return _integer(getattr(stream_port, "RM_DEPTH_AHAT", None), "RM_DEPTH_AHAT port")
    return _integer(getattr(stream_port, "RM_DEPTH_LONGTHROW", None), "RM_DEPTH_LONGTHROW port")


def _port_name(hl2ss_module: Any, port: int) -> str:
    try:
        value = hl2ss_module.get_port_name(port)
    except Exception as exc:
        raise HL2SSCalibrationError(f"HL2SS port name cannot be resolved: {exc}") from exc
    if not isinstance(value, str) or not value:
        raise HL2SSCalibrationError("HL2SS port name must be a non-empty string")
    return value


def _require_calibration_files(directory: Path, depth_mode: str) -> None:
    required = [
        "uv2xy.bin",
        "extrinsics.bin",
        "scale.bin",
        "undistort_map.bin",
        "intrinsics.bin",
    ]
    if depth_mode == "AHAT":
        required.append("alias.bin")
    missing = [name for name in required if not (directory / name).is_file()]
    if missing:
        raise HL2SSCalibrationError("missing local calibration files: " + ", ".join(missing))


def _depth_dimensions(hl2ss_module: Any, depth_mode: str) -> tuple[int, int]:
    parameters_name = "Parameters_RM_DEPTH_AHAT" if depth_mode == "AHAT" else "Parameters_RM_DEPTH_LONGTHROW"
    parameters = getattr(hl2ss_module, parameters_name, None)
    if parameters is None:
        raise HL2SSCalibrationError(f"{parameters_name} is required")
    width = _positive_integer(getattr(parameters, "WIDTH", None), "depth width")
    height = _positive_integer(getattr(parameters, "HEIGHT", None), "depth height")
    return width, height


def _depth_intrinsics(calibration: object, *, width: int, height: int) -> object:
    matrix = _matrix4x4_rows(getattr(calibration, "intrinsics", None), "depth intrinsics")
    try:
        intrinsics = point_cloud.CameraIntrinsics(
            width=width,
            height=height,
            fx=matrix[0][0],
            fy=matrix[1][1],
            cx=matrix[2][0],
            cy=matrix[2][1],
        )
        intrinsics.validate()
    except Exception as exc:
        raise HL2SSCalibrationError(f"depth intrinsics are invalid: {exc}") from exc
    return intrinsics


def _depth_raw_scale(hl2ss_module: Any, calibration: object, depth_mode: str) -> float:
    scale = _single_positive_scale(getattr(calibration, "scale", None))
    if depth_mode == "AHAT":
        factor = _ahat_factor(hl2ss_module)
        return scale / factor
    return scale


def _ahat_factor(hl2ss_module: Any) -> float:
    parameters = getattr(hl2ss_module, "Parameters_RM_DEPTH_AHAT", None)
    if parameters is None:
        raise HL2SSCalibrationError("Parameters_RM_DEPTH_AHAT is required")
    factor = _positive_number(getattr(parameters, "FACTOR", None), "AHAT factor")
    return factor


def _uv2xy(value: object, *, width: int, height: int) -> Any:
    shape = getattr(value, "shape", None)
    dtype = getattr(value, "dtype", None)
    if shape is None or dtype is None or tuple(shape) != (height, width, 2) or str(dtype) != "float32":
        raise HL2SSCalibrationError("uv2xy must be float32 with shape height x width x 2")
    return value


def _scale_grid(value: object, *, width: int, height: int) -> list[list[float]]:
    shape = getattr(value, "shape", None)
    if shape is None or tuple(shape) != (height, width):
        raise HL2SSCalibrationError("normalization scale dimensions must match depth calibration")
    rows = [[value[row, column] for column in range(width)] for row in range(height)]
    result: list[list[float]] = []
    for row in rows:
        scale_row: list[float] = []
        for item in row:
            scale_row.append(_positive_number(item, "normalization scale"))
        result.append(scale_row)
    return result


def _matrix4x4_rows(matrix: object, label: str) -> list[list[float]]:
    shape = getattr(matrix, "shape", None)
    if shape is not None:
        if tuple(shape) != (4, 4):
            raise HL2SSCalibrationError(f"{label} must be a 4x4 matrix")
        rows = [[matrix[row, column] for column in range(4)] for row in range(4)]
    else:
        try:
            if len(matrix) != 4:
                raise HL2SSCalibrationError(f"{label} must be a 4x4 matrix")
            rows = [list(row) for row in matrix]
        except TypeError as exc:
            raise HL2SSCalibrationError(f"{label} must be a 4x4 matrix") from exc
    validated: list[list[float]] = []
    for row in rows:
        if len(row) != 4:
            raise HL2SSCalibrationError(f"{label} must be a 4x4 matrix")
        validated_row: list[float] = []
        for item in row:
            validated_row.append(_finite_number(item, label))
        validated.append(validated_row)
    if validated[3][3] == 0.0:
        raise HL2SSCalibrationError(f"{label} must be homogeneous")
    return validated


def _single_positive_scale(value: object) -> float:
    shape = getattr(value, "shape", None)
    if shape is not None:
        if int(np.asarray(value).size) != 1:
            raise HL2SSCalibrationError("depth scale must contain one value")
        return _positive_number(float(np.asarray(value).reshape(-1)[0]), "depth scale")
    return _positive_number(value, "depth scale")


def _integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise HL2SSCalibrationError(f"{label} must be an integer")
    return value


def _positive_integer(value: object, label: str) -> int:
    number = _integer(value, label)
    if number <= 0:
        raise HL2SSCalibrationError(f"{label} must be positive")
    return number


def _positive_number(value: object, label: str) -> float:
    number = _finite_number(value, label)
    if number <= 0.0:
        raise HL2SSCalibrationError(f"{label} must be positive")
    return number


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise HL2SSCalibrationError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise HL2SSCalibrationError(f"{label} must be finite")
    return number
