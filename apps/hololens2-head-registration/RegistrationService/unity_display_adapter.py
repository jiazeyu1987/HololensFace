"""Build Unity overlay results from PC registration evidence."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
UNITY_TRANSPORT_PATH = ROOT / "RegistrationService" / "unity_transport.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


unity_transport = _load_module("head_registration_unity_transport_for_display_adapter", UNITY_TRANSPORT_PATH)
contracts = unity_transport.contracts


class UnityDisplayAdapterError(RuntimeError):
    """Raised when PC registration evidence cannot become a Unity overlay result."""


def build_unity_display_result(
    registration_result: object,
    *,
    w_pc_to_w_hl_matrix4x4: list[list[float]],
    display_timestamp_ms: int,
) -> object:
    if getattr(registration_result, "status", None) != "Registered":
        raise UnityDisplayAdapterError("Registered registration result is required for Unity overlay output")
    if not isinstance(display_timestamp_ms, int) or isinstance(display_timestamp_ms, bool) or display_timestamp_ms < 0:
        raise UnityDisplayAdapterError("Unity display timestamp must be a non-negative integer")

    try:
        registration_result.validate()
    except contracts.ContractError as exc:
        raise UnityDisplayAdapterError(f"Registration result rejected: {exc}") from exc

    control_transform = getattr(registration_result, "transform", None)
    if control_transform is None:
        raise UnityDisplayAdapterError("Registered registration result requires a MODEL to W_PC control transform")
    if (
        getattr(control_transform, "source_frame", None) != "MODEL"
        or getattr(control_transform, "target_frame", None) != "W_PC"
        or getattr(control_transform, "purpose", None) != "CONTROL"
    ):
        raise UnityDisplayAdapterError("Unity overlay input requires a MODEL to W_PC CONTROL transform")

    control_matrix = _validated_matrix4x4(
        getattr(control_transform, "matrix4x4", None),
        label="MODEL to W_PC control",
    )
    display_mapping = _validated_matrix4x4(
        w_pc_to_w_hl_matrix4x4,
        label="W_PC to W_HL display",
    )
    display_matrix = _multiply_matrix4x4(display_mapping, control_matrix)
    transform_quality = _copy_quality(control_transform.quality)
    result_quality = _copy_quality(registration_result.quality)

    display_transform = contracts.TransformRecord(
        source_frame="MODEL",
        target_frame="W_HL",
        purpose="DISPLAY",
        matrix4x4=display_matrix,
        timestamp_ms=display_timestamp_ms,
        quality=transform_quality,
    )
    result = contracts.RegistrationResult(
        status="Registered",
        transform=display_transform,
        quality=result_quality,
        failure=None,
    )
    result.validate()
    return result


def _validated_matrix4x4(matrix: object, *, label: str) -> list[list[float]]:
    if not isinstance(matrix, list) or len(matrix) != 4:
        raise UnityDisplayAdapterError(f"{label} matrix must have 4 rows")
    validated: list[list[float]] = []
    for row in matrix:
        if not isinstance(row, list) or len(row) != 4:
            raise UnityDisplayAdapterError(f"{label} matrix rows must have 4 values")
        values: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise UnityDisplayAdapterError(f"{label} matrix values must be numeric")
            if not math.isfinite(value):
                raise UnityDisplayAdapterError(f"{label} matrix values must be finite")
            values.append(float(value))
        validated.append(values)
    if validated[3] != [0.0, 0.0, 0.0, 1.0]:
        raise UnityDisplayAdapterError(f"{label} matrix must be homogeneous with last row [0.0, 0.0, 0.0, 1.0]")
    return validated


def _multiply_matrix4x4(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    return [
        [sum(left[row][index] * right[index][column] for index in range(4)) for column in range(4)]
        for row in range(4)
    ]


def _copy_quality(quality: object) -> object:
    return contracts.QualityMetrics(
        roi_confidence=quality.roi_confidence,
        valid_depth_points=quality.valid_depth_points,
        pnp_reprojection_error_px=quality.pnp_reprojection_error_px,
        icp_fitness=quality.icp_fitness,
        icp_inlier_rmse_m=quality.icp_inlier_rmse_m,
        transform_age_ms=quality.transform_age_ms,
        consecutive_pass_frames=quality.consecutive_pass_frames,
    )
