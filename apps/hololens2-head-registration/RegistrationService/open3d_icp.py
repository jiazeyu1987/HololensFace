"""Open3D point-to-plane ICP execution boundary."""

from __future__ import annotations

from dataclasses import dataclass
import importlib
import importlib.util
import math
from numbers import Real
from pathlib import Path
import sys
import time
from typing import Any, Callable

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
ICP_QUALITY_PATH = ROOT / "RegistrationService" / "icp_quality.py"


def _load_icp_quality():
    spec = importlib.util.spec_from_file_location("head_registration_icp_quality_for_open3d", ICP_QUALITY_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load ICP quality gate from {ICP_QUALITY_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_icp_quality_for_open3d"] = module
    spec.loader.exec_module(module)
    return module


icp_quality = _load_icp_quality()


class Open3dIcpError(ValueError):
    """Raised when Open3D point-to-plane ICP cannot produce registered evidence."""


@dataclass(frozen=True)
class PointToPlaneIcpInput:
    model_points_model: list[list[float]]
    observed_points_w_pc: list[list[float]]
    initial_transform_model_to_w_pc: list[list[float]]
    timestamp_ms: int
    roi_confidence: float
    pnp_reprojection_error_px: float
    initial_pose_mode: str
    marker_points_used: bool
    transform_age_ms: int
    consecutive_pass_frames: int
    max_correspondence_distance_m: float
    max_iteration: int


def load_open3d_module(*, importer: Callable[[str], Any] = importlib.import_module) -> Any:
    try:
        return importer("open3d")
    except ImportError as exc:
        raise Open3dIcpError("Open3D is required for point-to-plane ICP") from exc


def run_point_to_plane_icp(icp_input: PointToPlaneIcpInput, *, open3d_module: Any | None = None) -> Any:
    module = load_open3d_module() if open3d_module is None else open3d_module
    _validate_open3d_boundary(module)
    _validate_input(icp_input)

    source = _point_cloud(module, icp_input.model_points_model)
    target = _point_cloud(module, icp_input.observed_points_w_pc)
    target.estimate_normals(
        module.geometry.KDTreeSearchParamHybrid(
            radius=icp_input.max_correspondence_distance_m * 2.0,
            max_nn=30,
        )
    )
    initial = np.asarray(icp_input.initial_transform_model_to_w_pc, dtype=np.float64)
    started = time.perf_counter()
    try:
        registration = module.pipelines.registration.registration_icp(
            source,
            target,
            icp_input.max_correspondence_distance_m,
            initial,
            module.pipelines.registration.TransformationEstimationPointToPlane(),
            module.pipelines.registration.ICPConvergenceCriteria(max_iteration=icp_input.max_iteration),
        )
    except Exception as exc:
        raise Open3dIcpError(f"Open3D point-to-plane ICP failed: {exc}") from exc
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    evidence = icp_quality.IcpResultEvidence(
        source_frame="MODEL",
        target_frame="W_PC",
        matrix4x4=_registration_matrix(registration),
        timestamp_ms=icp_input.timestamp_ms,
        roi_confidence=icp_input.roi_confidence,
        valid_depth_points=len(icp_input.observed_points_w_pc),
        pnp_reprojection_error_px=icp_input.pnp_reprojection_error_px,
        fitness=_registration_scalar(registration, "fitness"),
        inlier_rmse_m=_registration_scalar(registration, "inlier_rmse"),
        elapsed_ms=elapsed_ms,
        iteration_count=icp_input.max_iteration,
        transform_age_ms=icp_input.transform_age_ms,
        consecutive_pass_frames=icp_input.consecutive_pass_frames,
        initial_pose_mode=icp_input.initial_pose_mode,
        marker_points_used=icp_input.marker_points_used,
    )
    try:
        return icp_quality.validate_icp_result(evidence)
    except Exception as exc:
        raise Open3dIcpError(f"ICP quality gate failed: {exc}") from exc


def _validate_open3d_boundary(module: Any) -> None:
    try:
        module.utility.Vector3dVector
        module.geometry.PointCloud
        module.geometry.KDTreeSearchParamHybrid
        module.pipelines.registration.registration_icp
        module.pipelines.registration.TransformationEstimationPointToPlane
        module.pipelines.registration.ICPConvergenceCriteria
    except AttributeError as exc:
        raise Open3dIcpError("Open3D module boundary is incomplete") from exc


def _point_cloud(module: Any, points: list[list[float]]) -> Any:
    cloud = module.geometry.PointCloud()
    cloud.points = module.utility.Vector3dVector(np.asarray(points, dtype=np.float64))
    return cloud


def _registration_matrix(registration: Any) -> list[list[float]]:
    value = getattr(registration, "transformation", None)
    if value is None:
        raise Open3dIcpError("Open3D ICP result transformation is required")
    matrix = np.asarray(value, dtype=np.float64)
    if matrix.shape != (4, 4):
        raise Open3dIcpError("Open3D ICP result transformation must be a 4x4 matrix")
    return matrix.tolist()


def _registration_scalar(registration: Any, name: str) -> float:
    value = getattr(registration, name, None)
    _validate_scalar(value, f"Open3D ICP result {name}")
    return float(value)


def _validate_input(icp_input: PointToPlaneIcpInput) -> None:
    _validate_points(icp_input.model_points_model, "model_points_model")
    _validate_points(icp_input.observed_points_w_pc, "observed_points_w_pc")
    _validate_matrix4x4(icp_input.initial_transform_model_to_w_pc, "initial transform matrix")
    if isinstance(icp_input.marker_points_used, bool):
        if icp_input.marker_points_used:
            raise Open3dIcpError("marker points are not allowed for point-to-plane ICP")
    else:
        raise Open3dIcpError("marker_points_used must be explicit boolean evidence")
    if not _is_int(icp_input.timestamp_ms) or icp_input.timestamp_ms < 0:
        raise Open3dIcpError("timestamp_ms must be non-negative")
    _validate_scalar(icp_input.roi_confidence, "ROI confidence")
    _validate_scalar(icp_input.pnp_reprojection_error_px, "PnP reprojection error")
    if icp_input.initial_pose_mode not in {"PnP", "ManualCoarseAlignment"}:
        raise Open3dIcpError("initial_pose_mode must be PnP or ManualCoarseAlignment")
    if not _is_int(icp_input.transform_age_ms) or icp_input.transform_age_ms < 0:
        raise Open3dIcpError("transform_age_ms must be non-negative")
    if not _is_int(icp_input.consecutive_pass_frames) or icp_input.consecutive_pass_frames < 0:
        raise Open3dIcpError("consecutive_pass_frames must be non-negative")
    _validate_positive_scalar(icp_input.max_correspondence_distance_m, "max_correspondence_distance_m")
    if not _is_int(icp_input.max_iteration) or icp_input.max_iteration <= 0:
        raise Open3dIcpError("max_iteration must be a positive integer")


def _validate_points(points: list[list[float]], name: str) -> None:
    if not isinstance(points, list) or not points:
        raise Open3dIcpError(f"{name} must be a non-empty list")
    for point in points:
        if not isinstance(point, list) or len(point) != 3:
            raise Open3dIcpError(f"{name} points must have three values")
        for value in point:
            _validate_scalar(value, f"{name} point value")


def _validate_matrix4x4(matrix: list[list[float]], name: str) -> None:
    if not isinstance(matrix, list) or len(matrix) != 4:
        raise Open3dIcpError(f"{name} must have 4 rows")
    for row in matrix:
        if not isinstance(row, list) or len(row) != 4:
            raise Open3dIcpError(f"{name} rows must have 4 values")
        for value in row:
            _validate_scalar(value, name)
    if matrix[3] != [0.0, 0.0, 0.0, 1.0]:
        raise Open3dIcpError(f"{name} last row must be [0, 0, 0, 1]")


def _validate_positive_scalar(value: object, name: str) -> None:
    _validate_scalar(value, name)
    if value <= 0.0:
        raise Open3dIcpError(f"{name} must be positive")


def _validate_scalar(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise Open3dIcpError(f"{name} must be numeric")
    if not math.isfinite(float(value)):
        raise Open3dIcpError(f"{name} must be finite")


def _is_int(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)
