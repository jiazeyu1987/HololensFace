"""Initial pose evidence gate for markerless head registration."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


ALLOWED_MODES = {"PnP", "ManualCoarseAlignment"}
MIN_PNP_LANDMARKS = 6
MAX_REPROJECTION_ERROR_PX = 8.0


class InitialPoseError(ValueError):
    """Raised when initial pose evidence cannot seed ICP."""


@dataclass(frozen=True)
class InitialPoseEvidence:
    mode: str
    source_frame: str
    target_frame: str
    matrix4x4: list[list[float]]
    timestamp_ms: int
    landmark_count: int
    reprojection_error_px: float | None
    marker_points_used: bool
    operator_id: str | None = None
    manual_reason: str | None = None


@dataclass(frozen=True)
class InitialPoseRecord:
    status: str
    mode: str
    source_frame: str
    target_frame: str
    matrix4x4: list[list[float]]
    timestamp_ms: int
    landmark_count: int
    reprojection_error_px: float | None
    marker_points_used: bool
    operator_id: str | None
    manual_reason: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "mode": self.mode,
            "source_frame": self.source_frame,
            "target_frame": self.target_frame,
            "matrix4x4": self.matrix4x4,
            "timestamp_ms": self.timestamp_ms,
            "landmark_count": self.landmark_count,
            "reprojection_error_px": self.reprojection_error_px,
            "marker_points_used": self.marker_points_used,
            "operator_id": self.operator_id,
            "manual_reason": self.manual_reason,
        }


def validate_initial_pose(evidence: InitialPoseEvidence) -> InitialPoseRecord:
    _validate_common(evidence)
    operator_id = evidence.operator_id
    manual_reason = evidence.manual_reason
    if evidence.mode == "PnP":
        _validate_pnp(evidence)
    elif evidence.mode == "ManualCoarseAlignment":
        _validate_manual(evidence)
        operator_id = evidence.operator_id.strip() if evidence.operator_id else None
        manual_reason = evidence.manual_reason.strip() if evidence.manual_reason else None
    else:
        raise InitialPoseError("mode must be PnP or ManualCoarseAlignment")
    return InitialPoseRecord(
        status="InitialPoseAccepted",
        mode=evidence.mode,
        source_frame=evidence.source_frame,
        target_frame=evidence.target_frame,
        matrix4x4=evidence.matrix4x4,
        timestamp_ms=evidence.timestamp_ms,
        landmark_count=evidence.landmark_count,
        reprojection_error_px=evidence.reprojection_error_px,
        marker_points_used=evidence.marker_points_used,
        operator_id=operator_id,
        manual_reason=manual_reason,
    )


def _validate_common(evidence: InitialPoseEvidence) -> None:
    if evidence.source_frame != "MODEL":
        raise InitialPoseError("source_frame must be MODEL")
    if evidence.target_frame != "W_PC":
        raise InitialPoseError("target_frame must be W_PC")
    if not isinstance(evidence.marker_points_used, bool):
        raise InitialPoseError("marker_points_used must be explicit boolean evidence")
    if evidence.marker_points_used:
        raise InitialPoseError("marker points are not allowed for initial pose")
    if not _is_int(evidence.timestamp_ms) or evidence.timestamp_ms < 0:
        raise InitialPoseError("timestamp_ms must be non-negative")
    _validate_matrix4x4(evidence.matrix4x4)


def _validate_pnp(evidence: InitialPoseEvidence) -> None:
    if not _is_int(evidence.landmark_count) or evidence.landmark_count < MIN_PNP_LANDMARKS:
        raise InitialPoseError("landmark_count is below PnP threshold")
    if not _is_number(evidence.reprojection_error_px):
        raise InitialPoseError("reprojection_error_px must be finite")
    if evidence.reprojection_error_px > MAX_REPROJECTION_ERROR_PX:
        raise InitialPoseError("reprojection error exceeds threshold")


def _validate_manual(evidence: InitialPoseEvidence) -> None:
    if not isinstance(evidence.operator_id, str) or not evidence.operator_id.strip():
        raise InitialPoseError("operator_id is required for ManualCoarseAlignment")
    if not isinstance(evidence.manual_reason, str) or not evidence.manual_reason.strip():
        raise InitialPoseError("manual_reason is required for ManualCoarseAlignment")


def _validate_matrix4x4(matrix: list[list[float]]) -> None:
    if len(matrix) != 4:
        raise InitialPoseError("matrix4x4 must have 4 rows")
    for row in matrix:
        if len(row) != 4:
            raise InitialPoseError("matrix4x4 rows must have 4 values")
        for value in row:
            if not _is_number(value):
                raise InitialPoseError("matrix4x4 values must be numeric")
    if matrix[3] != [0.0, 0.0, 0.0, 1.0]:
        raise InitialPoseError("matrix4x4 last row must be [0, 0, 0, 1]")


def _is_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _is_int(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)
