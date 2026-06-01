"""OpenCV solvePnP initial pose computation for markerless head registration."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
INITIAL_POSE_PATH = ROOT / "RegistrationService" / "initial_pose.py"
MIN_LANDMARKS = 6


class PnpSolveError(ValueError):
    """Raised when PnP evidence cannot produce an initial pose."""


def _load_initial_pose():
    spec = importlib.util.spec_from_file_location("head_registration_initial_pose", INITIAL_POSE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load initial pose module from {INITIAL_POSE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_initial_pose"] = module
    spec.loader.exec_module(module)
    return module


initial_pose = _load_initial_pose()


@dataclass(frozen=True)
class PnpInput:
    model_points_m: list[list[float]]
    image_points_px: list[list[float]]
    camera_matrix: list[list[float]]
    distortion_coefficients: list[float]
    camera_to_world_matrix4x4: list[list[float]]
    timestamp_ms: int
    marker_points_used: bool


def solve_pnp_initial_pose(pnp_input: PnpInput):
    cv2, np = _load_cv_modules()
    _validate_input(pnp_input)

    object_points = np.asarray(pnp_input.model_points_m, dtype=np.float64)
    image_points = np.asarray(pnp_input.image_points_px, dtype=np.float64)
    camera_matrix = np.asarray(pnp_input.camera_matrix, dtype=np.float64)
    distortion = np.asarray(pnp_input.distortion_coefficients, dtype=np.float64).reshape((-1, 1))

    try:
        solved, rvec, tvec = cv2.solvePnP(
            object_points,
            image_points,
            camera_matrix,
            distortion,
            flags=cv2.SOLVEPNP_ITERATIVE,
        )
    except cv2.error as exc:
        raise PnpSolveError(f"solvePnP failed: {exc}") from exc
    if not solved:
        raise PnpSolveError("solvePnP did not return a pose")

    projected, _ = cv2.projectPoints(object_points, rvec, tvec, camera_matrix, distortion)
    projected_points = projected.reshape((-1, 2))
    reprojection_error_px = float(np.sqrt(np.mean(np.sum((projected_points - image_points) ** 2, axis=1))))

    rotation, _ = cv2.Rodrigues(rvec)
    camera_from_model = np.eye(4, dtype=np.float64)
    camera_from_model[:3, :3] = rotation
    camera_from_model[:3, 3] = tvec.reshape((3,))
    world_from_camera = np.asarray(pnp_input.camera_to_world_matrix4x4, dtype=np.float64)
    world_from_model = world_from_camera @ camera_from_model

    evidence = initial_pose.InitialPoseEvidence(
        mode="PnP",
        source_frame="MODEL",
        target_frame="W_PC",
        matrix4x4=world_from_model.tolist(),
        timestamp_ms=pnp_input.timestamp_ms,
        landmark_count=len(pnp_input.model_points_m),
        reprojection_error_px=reprojection_error_px,
        marker_points_used=pnp_input.marker_points_used,
    )
    try:
        return initial_pose.validate_initial_pose(evidence)
    except initial_pose.InitialPoseError as exc:
        raise PnpSolveError(str(exc)) from exc


def _load_cv_modules():
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise PnpSolveError("OpenCV and NumPy are required for solvePnP") from exc
    return cv2, np


def _validate_input(pnp_input: PnpInput) -> None:
    if not isinstance(pnp_input.marker_points_used, bool):
        raise PnpSolveError("marker_points_used must be explicit boolean evidence")
    if pnp_input.marker_points_used:
        raise PnpSolveError("marker points are not allowed for solvePnP")
    if not _is_int(pnp_input.timestamp_ms) or pnp_input.timestamp_ms < 0:
        raise PnpSolveError("timestamp_ms must be non-negative")
    if len(pnp_input.model_points_m) != len(pnp_input.image_points_px):
        raise PnpSolveError("model_points_m and image_points_px must have matching length")
    if len(pnp_input.model_points_m) < MIN_LANDMARKS:
        raise PnpSolveError("at least six model/image landmarks are required")
    for point in pnp_input.model_points_m:
        _validate_vector(point, 3, "model_points_m")
    for point in pnp_input.image_points_px:
        _validate_vector(point, 2, "image_points_px")
    _validate_camera_matrix(pnp_input.camera_matrix)
    _validate_distortion(pnp_input.distortion_coefficients)
    _validate_matrix4x4(pnp_input.camera_to_world_matrix4x4, "camera_to_world_matrix4x4")


def _validate_camera_matrix(matrix: list[list[float]]) -> None:
    if len(matrix) != 3:
        raise PnpSolveError("camera_matrix must have 3 rows")
    for row in matrix:
        if len(row) != 3:
            raise PnpSolveError("camera_matrix rows must have 3 values")
        for value in row:
            _validate_number(value, "camera_matrix value")
    if matrix[0][0] <= 0.0 or matrix[1][1] <= 0.0:
        raise PnpSolveError("camera_matrix focal lengths must be positive")
    if matrix[2] != [0.0, 0.0, 1.0]:
        raise PnpSolveError("camera_matrix bottom row must be [0, 0, 1]")


def _validate_distortion(values: list[float]) -> None:
    if len(values) not in {4, 5, 8, 12, 14}:
        raise PnpSolveError("distortion_coefficients length must be 4, 5, 8, 12, or 14")
    for value in values:
        _validate_number(value, "distortion coefficient")


def _validate_matrix4x4(matrix: list[list[float]], name: str) -> None:
    if len(matrix) != 4:
        raise PnpSolveError(f"{name} must have 4 rows")
    for row in matrix:
        if len(row) != 4:
            raise PnpSolveError(f"{name} rows must have 4 values")
        for value in row:
            _validate_number(value, f"{name} value")
    if matrix[3] != [0.0, 0.0, 0.0, 1.0]:
        raise PnpSolveError(f"{name} last row must be [0, 0, 0, 1]")


def _validate_vector(values: list[float], length: int, name: str) -> None:
    if len(values) != length:
        raise PnpSolveError(f"{name} points must have {length} values")
    for value in values:
        _validate_number(value, f"{name} value")


def _validate_number(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PnpSolveError(f"{name} must be numeric")
    if not math.isfinite(value):
        raise PnpSolveError(f"{name} must be finite")


def _is_int(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)
