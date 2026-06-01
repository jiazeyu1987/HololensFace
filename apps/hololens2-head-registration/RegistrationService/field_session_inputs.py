"""Field-session input boundaries for live HoloLens registration frames."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from numbers import Real
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
POINT_CLOUD_PATH = ROOT / "RegistrationService" / "point_cloud.py"
REGISTRATION_PIPELINE_PATH = ROOT / "RegistrationService" / "registration_pipeline.py"
UNITY_DISPLAY_ADAPTER_PATH = ROOT / "RegistrationService" / "unity_display_adapter.py"

FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN = object()
hl2ss_stream: Any | None = None


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


point_cloud = _load_module("head_registration_point_cloud_for_field_inputs", POINT_CLOUD_PATH)
registration_pipeline = _load_module(
    "head_registration_pipeline_for_field_inputs",
    REGISTRATION_PIPELINE_PATH,
)
unity_display_adapter = _load_module(
    "head_registration_unity_display_adapter_for_field_inputs",
    UNITY_DISPLAY_ADAPTER_PATH,
)


def attach_hl2ss_stream_module(module: Any) -> None:
    global hl2ss_stream
    hl2ss_stream = module


class FieldSessionInputError(ValueError):
    """Raised when live HoloLens frame evidence cannot feed a field session."""


@dataclass(frozen=True)
class MarkerlessLandmarkEvidence:
    model_points_m: list[list[float]]
    image_points_px: list[list[float]]
    marker_points_used: bool

    def validate(self) -> None:
        if not isinstance(self.marker_points_used, bool):
            raise FieldSessionInputError("marker_points_used must be explicit boolean evidence")
        if self.marker_points_used:
            raise FieldSessionInputError("marker points are not allowed for FieldSession landmarks")
        if len(self.model_points_m) != len(self.image_points_px):
            raise FieldSessionInputError("landmark model/image points must have matching length")
        if len(self.model_points_m) < 6:
            raise FieldSessionInputError("at least six markerless landmarks are required")
        for point in self.model_points_m:
            _validate_vector(point, 3, "landmark model point")
        for point in self.image_points_px:
            _validate_vector(point, 2, "landmark image point")


@dataclass(frozen=True)
class HoloLensFrameInputBuilderConfig:
    depth_intrinsics: Any | None
    depth_scale_to_m: float
    detector_net: Any
    detector_config: Any
    head_model_asset_path: str | Path
    head_model_metadata_path: str | Path
    landmark_provider: Any
    camera_matrix: list[list[float]] | None
    distortion_coefficients: list[float]
    marker_points_used: bool
    transform_age_ms: int
    consecutive_pass_frames: int
    min_depth_points: int
    min_model_vertices: int
    max_correspondence_distance_m: float
    max_iteration: int
    open3d_module: Any | None = None
    manual_initial_pose: Any | None = None
    payload_decoder: Any | None = None

    def validate(self) -> None:
        if self.payload_decoder is not None and not callable(getattr(self.payload_decoder, "decode", None)):
            raise FieldSessionInputError("payload_decoder.decode is required")
        if self.depth_intrinsics is None:
            if self.payload_decoder is None:
                raise FieldSessionInputError("depth_intrinsics are required")
        else:
            self.depth_intrinsics.validate()
        _require_positive_number(self.depth_scale_to_m, "depth_scale_to_m")
        if self.detector_net is None:
            raise FieldSessionInputError("detector_net is required")
        if self.detector_config is None:
            raise FieldSessionInputError("detector_config is required")
        if not self.head_model_asset_path:
            raise FieldSessionInputError("head_model_asset_path is required")
        if not self.head_model_metadata_path:
            raise FieldSessionInputError("head_model_metadata_path is required")
        if self.manual_initial_pose is None:
            if not callable(getattr(self.landmark_provider, "detect_markerless_landmarks", None)):
                raise FieldSessionInputError("landmark_provider.detect_markerless_landmarks is required")
            if (
                getattr(self.landmark_provider, "field_session_source_token", None)
                is not FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN
            ):
                raise FieldSessionInputError("landmark_provider field source token is required")
        else:
            _manual_initial_pose(self.manual_initial_pose)
        if self.marker_points_used is not False:
            raise FieldSessionInputError("marker_points_used must be explicit False")
        if self.camera_matrix is None:
            if self.payload_decoder is None:
                raise FieldSessionInputError("camera_matrix is required")
        else:
            _validate_camera_matrix(self.camera_matrix)
        _validate_distortion(self.distortion_coefficients)
        _require_non_negative_integer(self.transform_age_ms, "transform_age_ms")
        _require_positive_integer(self.consecutive_pass_frames, "consecutive_pass_frames")
        _require_positive_integer(self.min_depth_points, "min_depth_points")
        _require_positive_integer(self.min_model_vertices, "min_model_vertices")
        _require_positive_number(self.max_correspondence_distance_m, "max_correspondence_distance_m")
        _require_positive_integer(self.max_iteration, "max_iteration")


class HoloLensFrameInputBuilder:
    """Build pipeline input from polled HL2SS frame records."""

    def __init__(self, config: HoloLensFrameInputBuilderConfig) -> None:
        stream_module = _attached_hl2ss_stream()
        config.validate()
        self.config = config
        self._field_session_source_token = stream_module.FIELD_HL2SS_STREAM_SOURCE_TOKEN

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def build(self, frames: tuple[object, ...]) -> object:
        frame_map = _frame_map(frames)
        rgb_frame = frame_map["RGB"]
        depth_frame = frame_map["DEPTH"]
        frame_bgr, depth_m, depth_intrinsics, camera_matrix = self._payloads_for_pipeline(
            rgb_frame,
            depth_frame,
        )
        rgb_camera_to_w_pc = _validated_pose_matrix(rgb_frame.raw_pose, "RGB pose")
        _validated_pose_matrix(depth_frame.raw_pose, "DEPTH pose")

        manual_initial_pose = None
        if self.config.manual_initial_pose is None:
            try:
                landmarks = self.config.landmark_provider.detect_markerless_landmarks(frame_bgr, rgb_frame)
            except Exception as exc:
                raise FieldSessionInputError(f"markerless landmark detection failed: {exc}") from exc
            if not isinstance(landmarks, MarkerlessLandmarkEvidence):
                raise FieldSessionInputError("markerless landmark evidence is required")
            landmarks.validate()
            landmark_model_points_m = landmarks.model_points_m
            landmark_image_points_px = landmarks.image_points_px
            marker_points_used = landmarks.marker_points_used
        else:
            manual_initial_pose = _manual_initial_pose(self.config.manual_initial_pose)
            landmark_model_points_m = []
            landmark_image_points_px = []
            marker_points_used = False

        return registration_pipeline.MarkerlessRegistrationPipelineInput(
            frame_bgr=frame_bgr,
            depth_m=depth_m,
            depth_unit="m",
            depth_intrinsics=depth_intrinsics,
            detector_net=self.config.detector_net,
            detector_config=self.config.detector_config,
            head_model_asset_path=self.config.head_model_asset_path,
            head_model_metadata_path=self.config.head_model_metadata_path,
            landmark_model_points_m=landmark_model_points_m,
            landmark_image_points_px=landmark_image_points_px,
            camera_matrix=camera_matrix,
            distortion_coefficients=self.config.distortion_coefficients,
            rgb_camera_to_w_pc_matrix4x4=rgb_camera_to_w_pc,
            timestamp_ms=rgb_frame.packet.timestamp_ms,
            marker_points_used=marker_points_used,
            transform_age_ms=self.config.transform_age_ms,
            consecutive_pass_frames=self.config.consecutive_pass_frames,
            min_depth_points=self.config.min_depth_points,
            min_model_vertices=self.config.min_model_vertices,
            max_correspondence_distance_m=self.config.max_correspondence_distance_m,
            max_iteration=self.config.max_iteration,
            open3d_module=self.config.open3d_module,
            manual_initial_pose=manual_initial_pose,
        )

    def _payloads_for_pipeline(self, rgb_frame: object, depth_frame: object) -> tuple[object, list[list[float]], Any, list[list[float]]]:
        if self.config.payload_decoder is not None:
            try:
                decoded = self.config.payload_decoder.decode(rgb_frame=rgb_frame, depth_frame=depth_frame)
            except Exception as exc:
                raise FieldSessionInputError(f"HL2SS payload decoding failed: {exc}") from exc
            frame_bgr = _bgr_frame_from_payload(decoded.frame_bgr)
            depth_m = _depth_grid_m(decoded.depth_m, 1.0)
            depth_intrinsics = decoded.depth_intrinsics
            if depth_intrinsics is None or not callable(getattr(depth_intrinsics, "validate", None)):
                raise FieldSessionInputError("decoded depth_intrinsics validation is required")
            try:
                depth_intrinsics.validate()
            except Exception as exc:
                raise FieldSessionInputError(f"decoded depth_intrinsics are invalid: {exc}") from exc
            camera_matrix = decoded.camera_matrix
            _validate_camera_matrix(camera_matrix)
            _require_matching_dimensions(frame_bgr, depth_m, depth_intrinsics)
            return frame_bgr, depth_m, depth_intrinsics, camera_matrix
        frame_bgr = _bgr_frame_from_payload(rgb_frame.raw_payload)
        depth_m = _depth_grid_m(depth_frame.raw_payload, self.config.depth_scale_to_m)
        depth_intrinsics = self.config.depth_intrinsics
        if depth_intrinsics is None:
            raise FieldSessionInputError("depth_intrinsics are required")
        camera_matrix = self.config.camera_matrix
        if camera_matrix is None:
            raise FieldSessionInputError("camera_matrix is required")
        _require_matching_dimensions(frame_bgr, depth_m, depth_intrinsics)
        return frame_bgr, depth_m, depth_intrinsics, camera_matrix


class HoloLensDisplayMappingProvider:
    """Provide explicit W_PC to W_HL display mapping from live Spatial Input evidence."""

    def __init__(self, *, w_pc_to_w_hl_matrix4x4: list[list[float]], spatial_input_module: Any) -> None:
        stream_module = _attached_hl2ss_stream()
        if not callable(getattr(spatial_input_module, "unpack_si", None)):
            raise FieldSessionInputError("spatial_input_module.unpack_si is required")
        try:
            self._mapping = unity_display_adapter._validated_matrix4x4(
                w_pc_to_w_hl_matrix4x4,
                label="W_PC to W_HL mapping",
            )
        except Exception as exc:
            raise FieldSessionInputError(f"display mapping is invalid: {exc}") from exc
        self.spatial_input_module = spatial_input_module
        self._field_session_source_token = stream_module.FIELD_HL2SS_STREAM_SOURCE_TOKEN

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def current_w_pc_to_w_hl_matrix4x4(self, frames: tuple[object, ...]) -> list[list[float]]:
        frame_map = _frame_map(frames)
        pose_frame = frame_map["POSE"]
        try:
            spatial_input = self.spatial_input_module.unpack_si(pose_frame.raw_payload)
        except Exception as exc:
            raise FieldSessionInputError(f"Spatial Input payload cannot be unpacked: {exc}") from exc
        if not callable(getattr(spatial_input, "is_valid_head_pose", None)):
            raise FieldSessionInputError("Spatial Input head pose validity is required")
        if not spatial_input.is_valid_head_pose():
            raise FieldSessionInputError("Spatial Input head pose is not valid")
        if not callable(getattr(spatial_input, "get_head_pose", None)):
            raise FieldSessionInputError("Spatial Input head pose is required")
        _validate_head_pose(spatial_input.get_head_pose())
        return [row[:] for row in self._mapping]


def _frame_map(frames: object) -> dict[str, object]:
    stream_module = _attached_hl2ss_stream()
    if not isinstance(frames, tuple):
        raise FieldSessionInputError("HL2SS frame evidence must be a tuple")
    if not frames:
        raise FieldSessionInputError("HL2SS frame evidence is required")
    result: dict[str, object] = {}
    for frame in frames:
        if not isinstance(frame, stream_module.HL2SSFrameRecord):
            raise FieldSessionInputError("HL2SSFrameRecord evidence is required")
        role = frame.role
        if role not in {"RGB", "DEPTH", "POSE"}:
            raise FieldSessionInputError(f"unsupported HL2SS frame role: {role}")
        if role in result:
            raise FieldSessionInputError(f"duplicate {role} frame evidence")
        result[role] = frame
    for role in ("RGB", "DEPTH", "POSE"):
        if role not in result:
            raise FieldSessionInputError(f"{role} frame evidence is required")
    return result


def _attached_hl2ss_stream() -> Any:
    if hl2ss_stream is None:
        raise FieldSessionInputError("HL2SS stream module is not attached")
    return hl2ss_stream


def _manual_initial_pose(evidence: Any) -> Any:
    try:
        return registration_pipeline._manual_initial_pose(evidence)
    except Exception as exc:
        raise FieldSessionInputError(f"manual initial pose is invalid: {exc}") from exc


def _bgr_frame_from_payload(payload: object) -> object:
    image = getattr(payload, "image", payload)
    shape = getattr(image, "shape", None)
    dtype = getattr(image, "dtype", None)
    if shape is None or len(shape) != 3 or shape[2] != 3:
        raise FieldSessionInputError("RGB payload must be a BGR image with 3 channels")
    if str(dtype) != "uint8":
        raise FieldSessionInputError("RGB payload must be uint8 BGR")
    return image


def _depth_grid_m(payload: object, scale_to_m: float) -> list[list[float]]:
    raw_depth = getattr(payload, "depth", payload)
    shape = getattr(raw_depth, "shape", None)
    if shape is not None:
        if len(shape) != 2:
            raise FieldSessionInputError("depth payload must be a 2D grid")
        rows = [[raw_depth[row, column] for column in range(shape[1])] for row in range(shape[0])]
    else:
        if not isinstance(raw_depth, list) or not raw_depth:
            raise FieldSessionInputError("depth payload must be a 2D grid")
        rows = raw_depth
    depth_m: list[list[float]] = []
    width: int | None = None
    for row in rows:
        if not isinstance(row, (list, tuple)) or not row:
            raise FieldSessionInputError("depth payload rows must be non-empty")
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise FieldSessionInputError("depth payload rows must have consistent width")
        depth_row: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, Real):
                raise FieldSessionInputError("depth payload values must be numeric")
            if not math.isfinite(float(value)):
                raise FieldSessionInputError("depth payload values must be finite")
            if float(value) < 0.0:
                raise FieldSessionInputError("depth payload values must be non-negative")
            depth_row.append(float(value) * scale_to_m)
        depth_m.append(depth_row)
    return depth_m


def _require_matching_dimensions(frame_bgr: object, depth_m: list[list[float]], intrinsics: Any) -> None:
    shape = getattr(frame_bgr, "shape", None)
    if shape[0] != intrinsics.height or shape[1] != intrinsics.width:
        raise FieldSessionInputError("RGB payload dimensions must match depth intrinsics")
    if len(depth_m) != intrinsics.height or any(len(row) != intrinsics.width for row in depth_m):
        raise FieldSessionInputError("depth payload dimensions must match depth intrinsics")


def _validated_pose_matrix(matrix: object, label: str) -> list[list[float]]:
    rows = _matrix4x4_rows(matrix, label)
    if rows[3][3] == 0.0:
        raise FieldSessionInputError(f"{label} must be a valid HL2SS pose")
    return rows


def _matrix4x4_rows(matrix: object, label: str) -> list[list[float]]:
    shape = getattr(matrix, "shape", None)
    if shape is not None:
        if tuple(shape) != (4, 4):
            raise FieldSessionInputError(f"{label} must be a 4x4 matrix")
        rows = [[matrix[row, column] for column in range(4)] for row in range(4)]
    else:
        try:
            if len(matrix) != 4:
                raise FieldSessionInputError(f"{label} must be a 4x4 matrix")
            rows = [list(row) for row in matrix]
        except TypeError as exc:
            raise FieldSessionInputError(f"{label} must be a 4x4 matrix") from exc
    validated: list[list[float]] = []
    for row in rows:
        if len(row) != 4:
            raise FieldSessionInputError(f"{label} must be a 4x4 matrix")
        validated_row: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, Real):
                raise FieldSessionInputError(f"{label} values must be numeric")
            if not math.isfinite(float(value)):
                raise FieldSessionInputError(f"{label} values must be finite")
            validated_row.append(float(value))
        validated.append(validated_row)
    return validated


def _validate_head_pose(head_pose: object) -> None:
    _validate_vector(getattr(head_pose, "position", None), 3, "head pose position")
    _validate_vector(getattr(head_pose, "forward", None), 3, "head pose forward")
    _validate_vector(getattr(head_pose, "up", None), 3, "head pose up")


def _validate_camera_matrix(matrix: list[list[float]]) -> None:
    if len(matrix) != 3:
        raise FieldSessionInputError("camera_matrix must have 3 rows")
    for row in matrix:
        if len(row) != 3:
            raise FieldSessionInputError("camera_matrix rows must have 3 values")
        for value in row:
            _validate_number(value, "camera_matrix value")
    if float(matrix[0][0]) <= 0.0 or float(matrix[1][1]) <= 0.0:
        raise FieldSessionInputError("camera_matrix focal lengths must be positive")
    if matrix[2] != [0.0, 0.0, 1.0]:
        raise FieldSessionInputError("camera_matrix bottom row must be [0, 0, 1]")


def _validate_distortion(values: list[float]) -> None:
    if len(values) not in {4, 5, 8, 12, 14}:
        raise FieldSessionInputError("distortion_coefficients length must be 4, 5, 8, 12, or 14")
    for value in values:
        _validate_number(value, "distortion coefficient")


def _validate_vector(values: object, length: int, label: str) -> None:
    if not isinstance(values, (list, tuple)) or len(values) != length:
        raise FieldSessionInputError(f"{label} must have {length} values")
    for value in values:
        _validate_number(value, label)


def _validate_number(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise FieldSessionInputError(f"{label} must be numeric")
    if not math.isfinite(float(value)):
        raise FieldSessionInputError(f"{label} must be finite")


def _require_positive_number(value: object, label: str) -> None:
    _validate_number(value, label)
    if float(value) <= 0.0:
        raise FieldSessionInputError(f"{label} must be positive")


def _require_non_negative_integer(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldSessionInputError(f"{label} must be an integer")
    if value < 0:
        raise FieldSessionInputError(f"{label} must be non-negative")


def _require_positive_integer(value: object, label: str) -> None:
    _require_non_negative_integer(value, label)
    if value <= 0:
        raise FieldSessionInputError(f"{label} must be positive")
