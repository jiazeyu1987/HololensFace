"""Shared contracts for markerless HoloLens 2 head registration.

These contracts deliberately validate registered states aggressively. A caller must
carry real quality evidence before a transform can be treated as registered.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


ALLOWED_FRAMES = {
    "MNI",
    "RAS",
    "LPS",
    "W_PC",
    "W_HL",
    "MODEL",
    "RGB_CAMERA",
    "DEPTH_CAMERA",
    "OBSERVED_HEAD",
}

ALLOWED_PURPOSES = {"CONTROL", "DISPLAY"}
ALLOWED_STATUSES = {"Registered", "Warning", "Paused", "Fault"}
ALLOWED_FRAME_TYPES = {"RGB", "DEPTH", "POSE"}
ALLOWED_DEPTH_MODES = {"AHAT", "LONG_THROW"}
ALLOWED_POSE_QUALITIES = {"Tracked", "Uncertain", "Lost"}


class ContractError(ValueError):
    """Raised when a contract cannot represent a valid system state."""


@dataclass(frozen=True)
class QualityThresholds:
    roi_confidence: float = 0.75
    valid_depth_points: int = 1500
    pnp_reprojection_error_px: float = 8.0
    icp_fitness: float = 0.45
    icp_inlier_rmse_m: float = 0.02
    transform_age_ms: int = 300
    consecutive_pass_frames: int = 3


DEFAULT_THRESHOLDS = QualityThresholds()


@dataclass(frozen=True)
class QualityMetrics:
    roi_confidence: float
    valid_depth_points: int
    pnp_reprojection_error_px: float
    icp_fitness: float
    icp_inlier_rmse_m: float
    transform_age_ms: int
    consecutive_pass_frames: int

    def to_dict(self) -> dict[str, int | float]:
        return {
            "roi_confidence": self.roi_confidence,
            "valid_depth_points": self.valid_depth_points,
            "pnp_reprojection_error_px": self.pnp_reprojection_error_px,
            "icp_fitness": self.icp_fitness,
            "icp_inlier_rmse_m": self.icp_inlier_rmse_m,
            "transform_age_ms": self.transform_age_ms,
            "consecutive_pass_frames": self.consecutive_pass_frames,
        }


@dataclass(frozen=True)
class FramePacket:
    stream_id: str
    frame_type: str
    frame_index: int
    timestamp_ms: int
    source_frame: str

    def validate(self) -> None:
        if not self.stream_id:
            raise ContractError("Frame stream_id is required")
        if self.frame_type not in ALLOWED_FRAME_TYPES:
            raise ContractError(f"Unknown frame type: {self.frame_type}")
        _validate_non_negative_integer(self.frame_index, "Frame index")
        _validate_non_negative_integer(self.timestamp_ms, "Frame timestamp")
        _validate_frame(self.source_frame)

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "stream_id": self.stream_id,
            "frame_type": self.frame_type,
            "frame_index": self.frame_index,
            "timestamp_ms": self.timestamp_ms,
            "source_frame": self.source_frame,
        }


@dataclass(frozen=True)
class DepthFrame:
    packet: FramePacket
    depth_mode: str
    width: int
    height: int
    unit: str
    data_path: str

    def validate(self) -> None:
        self.packet.validate()
        if self.packet.frame_type != "DEPTH":
            raise ContractError("DepthFrame packet must have frame_type DEPTH")
        if self.depth_mode not in ALLOWED_DEPTH_MODES:
            raise ContractError(f"Unknown depth mode: {self.depth_mode}")
        if self.width <= 0 or self.height <= 0:
            raise ContractError("DepthFrame width and height must be positive")
        if self.unit != "m":
            raise ContractError("DepthFrame unit must be m")
        if not self.data_path:
            raise ContractError("DepthFrame data_path is required")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "packet": self.packet.to_dict(),
            "depth_mode": self.depth_mode,
            "width": self.width,
            "height": self.height,
            "unit": self.unit,
            "data_path": self.data_path,
        }


@dataclass(frozen=True)
class PoseStamped:
    frame: str
    position_m: list[float]
    rotation_xyzw: list[float]
    timestamp_ms: int
    quality: str

    def validate(self) -> None:
        _validate_frame(self.frame)
        _validate_vector(self.position_m, 3, "position_m")
        _validate_vector(self.rotation_xyzw, 4, "rotation_xyzw")
        if sum(value * value for value in self.rotation_xyzw) <= 0.0:
            raise ContractError("rotation_xyzw must be a non-zero quaternion")
        _validate_non_negative_integer(self.timestamp_ms, "Pose timestamp")
        if self.quality not in ALLOWED_POSE_QUALITIES:
            raise ContractError(f"Unknown pose quality: {self.quality}")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "frame": self.frame,
            "position_m": self.position_m,
            "rotation_xyzw": self.rotation_xyzw,
            "timestamp_ms": self.timestamp_ms,
            "quality": self.quality,
        }


@dataclass(frozen=True)
class FailureState:
    code: str
    severity: str
    message: str
    timestamp_ms: int
    details: dict[str, Any] | None = None

    def validate(self) -> None:
        if not self.code:
            raise ContractError("Failure code is required")
        if self.severity not in {"Warning", "Paused", "Fault"}:
            raise ContractError("Failure severity must be Warning, Paused, or Fault")
        if not self.message:
            raise ContractError("Failure message is required")
        _validate_non_negative_integer(self.timestamp_ms, "Failure timestamp")


@dataclass(frozen=True)
class TransformRecord:
    source_frame: str
    target_frame: str
    purpose: str
    matrix4x4: list[list[float]]
    timestamp_ms: int
    quality: QualityMetrics

    def validate(self) -> None:
        _validate_frame(self.source_frame)
        _validate_frame(self.target_frame)
        if self.purpose not in ALLOWED_PURPOSES:
            raise ContractError(f"Unknown transform purpose: {self.purpose}")
        if self.purpose == "CONTROL" and (self.source_frame == "W_HL" or self.target_frame == "W_HL"):
            raise ContractError("W_HL is display-only and cannot be used as a control frame")
        _validate_matrix4x4(self.matrix4x4)
        _validate_non_negative_integer(self.timestamp_ms, "Transform timestamp")
        failures = evaluate_quality(self.quality)
        if failures:
            raise ContractError(f"Transform quality gate failed: {', '.join(failures)}")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "source_frame": self.source_frame,
            "target_frame": self.target_frame,
            "purpose": self.purpose,
            "matrix4x4": self.matrix4x4,
            "timestamp_ms": self.timestamp_ms,
            "quality": self.quality.to_dict(),
        }


@dataclass(frozen=True)
class RegistrationResult:
    status: str
    transform: TransformRecord | None
    quality: QualityMetrics
    failure: FailureState | None

    def validate(self) -> None:
        if self.status not in ALLOWED_STATUSES:
            raise ContractError(f"Unknown registration status: {self.status}")
        quality_evidence_failures = _quality_evidence_failures(self.quality)
        quality_failures = evaluate_quality(self.quality)
        if self.status == "Registered":
            if self.transform is None:
                raise ContractError("Registered result requires a transform")
            if self.failure is not None:
                raise ContractError("Registered result cannot include a failure state")
            if quality_failures:
                raise ContractError(f"Registered result quality gate failed: {', '.join(quality_failures)}")
            self.transform.validate()
            return

        if self.failure is None:
            raise ContractError("Failure state is required for non-registered results")
        self.failure.validate()
        if quality_evidence_failures:
            raise ContractError(f"Non-registered result quality evidence invalid: {', '.join(quality_evidence_failures)}")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "status": self.status,
            "transform": self.transform.to_dict() if self.transform else None,
            "quality": self.quality.to_dict(),
            "failure": self.failure.__dict__ if self.failure else None,
        }


@dataclass(frozen=True)
class UnityDisplayMessage:
    message_type: str
    sequence_id: int
    sent_timestamp_ms: int
    result: RegistrationResult

    def validate(self) -> None:
        if self.message_type != "RegistrationResult":
            raise ContractError("Unity message_type must be RegistrationResult")
        _validate_non_negative_integer(self.sequence_id, "Unity sequence_id")
        _validate_non_negative_integer(self.sent_timestamp_ms, "Unity sent_timestamp_ms")
        self.result.validate()
        if self.result.status == "Registered":
            transform = self.result.transform
            if (
                transform is None
                or transform.source_frame != "MODEL"
                or transform.target_frame != "W_HL"
                or transform.purpose != "DISPLAY"
            ):
                raise ContractError("Unity overlay requires a MODEL to W_HL display transform")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "message_type": self.message_type,
            "sequence_id": self.sequence_id,
            "sent_timestamp_ms": self.sent_timestamp_ms,
            "result": self.result.to_dict(),
        }


def evaluate_quality(
    quality: QualityMetrics,
    thresholds: QualityThresholds = DEFAULT_THRESHOLDS,
) -> list[str]:
    failures = _quality_evidence_failures(quality)
    if failures:
        return failures
    if quality.roi_confidence < thresholds.roi_confidence:
        failures.append("ROI_CONFIDENCE_LOW")
    if quality.valid_depth_points < thresholds.valid_depth_points:
        failures.append("DEPTH_POINTS_INSUFFICIENT")
    if quality.pnp_reprojection_error_px > thresholds.pnp_reprojection_error_px:
        failures.append("PNP_REPROJECTION_HIGH")
    if quality.icp_fitness < thresholds.icp_fitness:
        failures.append("ICP_FITNESS_LOW")
    if quality.icp_inlier_rmse_m > thresholds.icp_inlier_rmse_m:
        failures.append("ICP_RMSE_HIGH")
    if quality.transform_age_ms > thresholds.transform_age_ms:
        failures.append("TRANSFORM_STALE")
    if quality.consecutive_pass_frames < thresholds.consecutive_pass_frames:
        failures.append("CONSECUTIVE_FRAMES_INSUFFICIENT")
    return failures


def _quality_evidence_failures(quality: QualityMetrics) -> list[str]:
    failures: list[str] = []
    finite_checks = (
        ("ROI_CONFIDENCE", quality.roi_confidence),
        ("PNP_REPROJECTION", quality.pnp_reprojection_error_px),
        ("ICP_FITNESS", quality.icp_fitness),
        ("ICP_RMSE", quality.icp_inlier_rmse_m),
    )
    for prefix, value in finite_checks:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            failures.append(f"{prefix}_NOT_NUMERIC")
            continue
        if not math.isfinite(value):
            failures.append(f"{prefix}_NONFINITE")
    count_checks = (
        ("DEPTH_POINTS", quality.valid_depth_points),
        ("TRANSFORM_AGE", quality.transform_age_ms),
        ("CONSECUTIVE_FRAMES", quality.consecutive_pass_frames),
    )
    for prefix, value in count_checks:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            failures.append(f"{prefix}_NOT_NUMERIC")
            continue
        if not math.isfinite(value):
            failures.append(f"{prefix}_NONFINITE")
            continue
        if isinstance(value, float) and not value.is_integer():
            failures.append(f"{prefix}_NOT_INTEGER")
    return failures


def _validate_frame(frame: str) -> None:
    if frame not in ALLOWED_FRAMES:
        raise ContractError(f"Unknown coordinate frame: {frame}")


def _validate_non_negative_integer(value: Any, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ContractError(f"{name} must be a non-negative integer")


def _validate_matrix4x4(matrix: list[list[float]]) -> None:
    if len(matrix) != 4:
        raise ContractError("Transform matrix must have 4 rows")
    for row in matrix:
        if len(row) != 4:
            raise ContractError("Transform matrix must have 4 columns")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ContractError("Transform matrix values must be numeric")
            if not math.isfinite(value):
                raise ContractError("Transform matrix values must be finite")


def _validate_vector(values: list[float], length: int, name: str) -> None:
    if len(values) != length:
        raise ContractError(f"{name} must have {length} values")
    for value in values:
        if not isinstance(value, (int, float)):
            raise ContractError(f"{name} values must be numeric")
        if not math.isfinite(value):
            raise ContractError(f"{name} values must be finite")
