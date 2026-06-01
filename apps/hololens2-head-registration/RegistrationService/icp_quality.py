"""ICP evidence gate for markerless head registration."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
ALLOWED_INITIAL_POSE_MODES = {"PnP", "ManualCoarseAlignment"}


def _load_contracts():
    spec = importlib.util.spec_from_file_location("head_registration_contracts", CONTRACTS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load contracts from {CONTRACTS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_contracts"] = module
    spec.loader.exec_module(module)
    return module


contracts = _load_contracts()


class IcpQualityError(ValueError):
    """Raised when ICP evidence cannot produce a registered transform."""


@dataclass(frozen=True)
class IcpResultEvidence:
    source_frame: str
    target_frame: str
    matrix4x4: list[list[float]]
    timestamp_ms: int
    roi_confidence: float
    valid_depth_points: int
    pnp_reprojection_error_px: float
    fitness: float
    inlier_rmse_m: float
    elapsed_ms: float
    iteration_count: int
    transform_age_ms: int
    consecutive_pass_frames: int
    initial_pose_mode: str
    marker_points_used: bool


@dataclass(frozen=True)
class IcpResultRecord:
    status: str
    transform: Any
    registration_result: Any
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "transform": self.transform.to_dict(),
            "registration_result": self.registration_result.to_dict(),
            "metrics": self.metrics,
        }


def validate_icp_result(evidence: IcpResultEvidence) -> IcpResultRecord:
    _validate_common_evidence(evidence)
    quality = contracts.QualityMetrics(
        roi_confidence=evidence.roi_confidence,
        valid_depth_points=evidence.valid_depth_points,
        pnp_reprojection_error_px=evidence.pnp_reprojection_error_px,
        icp_fitness=evidence.fitness,
        icp_inlier_rmse_m=evidence.inlier_rmse_m,
        transform_age_ms=evidence.transform_age_ms,
        consecutive_pass_frames=evidence.consecutive_pass_frames,
    )
    quality_failures = contracts.evaluate_quality(quality)
    if quality_failures:
        raise IcpQualityError(f"quality gate failed: {', '.join(quality_failures)}")

    transform = contracts.TransformRecord(
        source_frame=evidence.source_frame,
        target_frame=evidence.target_frame,
        purpose="CONTROL",
        matrix4x4=evidence.matrix4x4,
        timestamp_ms=evidence.timestamp_ms,
        quality=quality,
    )
    registration_result = contracts.RegistrationResult(
        status="Registered",
        transform=transform,
        quality=quality,
        failure=None,
    )
    try:
        registration_result.validate()
    except contracts.ContractError as exc:
        raise IcpQualityError(str(exc)) from exc

    return IcpResultRecord(
        status="IcpAccepted",
        transform=transform,
        registration_result=registration_result,
        metrics={
            "fitness": evidence.fitness,
            "inlier_rmse_m": evidence.inlier_rmse_m,
            "elapsed_ms": evidence.elapsed_ms,
            "iteration_count": evidence.iteration_count,
            "valid_depth_points": evidence.valid_depth_points,
            "initial_pose_mode": evidence.initial_pose_mode,
        },
    )


def _validate_common_evidence(evidence: IcpResultEvidence) -> None:
    if evidence.source_frame != "MODEL":
        raise IcpQualityError("source_frame must be MODEL")
    if evidence.target_frame != "W_PC":
        raise IcpQualityError("target_frame must be W_PC")
    if not isinstance(evidence.marker_points_used, bool):
        raise IcpQualityError("marker_points_used must be explicit boolean evidence")
    if evidence.marker_points_used:
        raise IcpQualityError("marker points are not allowed for ICP evidence")
    if evidence.initial_pose_mode not in ALLOWED_INITIAL_POSE_MODES:
        raise IcpQualityError("initial_pose_mode must be PnP or ManualCoarseAlignment")
    if not isinstance(evidence.timestamp_ms, int) or evidence.timestamp_ms < 0:
        raise IcpQualityError("timestamp_ms must be non-negative")
    if not _positive_finite(evidence.elapsed_ms):
        raise IcpQualityError("elapsed_ms must be positive finite")
    if not _is_int(evidence.iteration_count) or evidence.iteration_count <= 0:
        raise IcpQualityError("iteration_count must be positive")
    if not _is_int(evidence.valid_depth_points):
        raise IcpQualityError("valid depth points must be an integer")
    if not _is_int(evidence.transform_age_ms) or evidence.transform_age_ms < 0:
        raise IcpQualityError("transform_age_ms must be non-negative")
    if not _is_int(evidence.consecutive_pass_frames) or evidence.consecutive_pass_frames < 0:
        raise IcpQualityError("consecutive_pass_frames must be non-negative")
    _validate_scalar(evidence.roi_confidence, "ROI confidence")
    _validate_scalar(evidence.pnp_reprojection_error_px, "PnP reprojection error")
    _validate_scalar(evidence.fitness, "ICP fitness")
    _validate_scalar(evidence.inlier_rmse_m, "ICP RMSE")
    _validate_matrix4x4(evidence.matrix4x4)

    thresholds = contracts.DEFAULT_THRESHOLDS
    if evidence.roi_confidence < thresholds.roi_confidence:
        raise IcpQualityError("ROI confidence is below threshold")
    if evidence.valid_depth_points < thresholds.valid_depth_points:
        raise IcpQualityError("valid depth points are below threshold")
    if evidence.pnp_reprojection_error_px > thresholds.pnp_reprojection_error_px:
        raise IcpQualityError("PnP reprojection error exceeds threshold")
    if evidence.fitness < thresholds.icp_fitness:
        raise IcpQualityError("ICP fitness is below threshold")
    if evidence.inlier_rmse_m > thresholds.icp_inlier_rmse_m:
        raise IcpQualityError("ICP RMSE exceeds threshold")


def _validate_matrix4x4(matrix: list[list[float]]) -> None:
    if len(matrix) != 4:
        raise IcpQualityError("matrix4x4 must have 4 rows")
    for row in matrix:
        if len(row) != 4:
            raise IcpQualityError("matrix4x4 rows must have 4 values")
        for value in row:
            _validate_scalar(value, "matrix4x4 value")


def _validate_scalar(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise IcpQualityError(f"{name} must be numeric")
    if not math.isfinite(value):
        raise IcpQualityError(f"{name} must be finite")


def _positive_finite(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value > 0.0


def _is_int(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)
