"""Head model geometry extraction for registration point clouds."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HEAD_MODEL_ASSET_PATH = ROOT / "RegistrationService" / "head_model_asset.py"


class ModelPointCloudError(ValueError):
    """Raised when model geometry cannot produce a valid MODEL point cloud."""


@dataclass(frozen=True)
class ModelPointCloudResult:
    points: list[list[float]]
    coordinate_frame: str
    metrics: dict[str, Any]


def _load_head_model_asset():
    spec = importlib.util.spec_from_file_location("head_registration_head_model_asset", HEAD_MODEL_ASSET_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load head model asset validator from {HEAD_MODEL_ASSET_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_head_model_asset"] = module
    spec.loader.exec_module(module)
    return module


head_model_asset = _load_head_model_asset()


def load_model_point_cloud(
    *,
    asset_path: str | Path,
    metadata_path: str | Path,
    min_vertices: int = 1500,
) -> ModelPointCloudResult:
    if not isinstance(min_vertices, int) or isinstance(min_vertices, bool) or min_vertices <= 0:
        raise ModelPointCloudError("min_vertices must be a positive integer")
    try:
        asset_record = head_model_asset.validate_head_model_asset(
            asset_path=asset_path,
            metadata_path=metadata_path,
        )
    except head_model_asset.HeadModelAssetError as exc:
        raise ModelPointCloudError(f"metadata validation failed: {exc}") from exc

    asset = Path(asset_record.asset_path)
    points, loader = _load_vertices(asset)
    _validate_points(points)
    if len(points) < min_vertices:
        raise ModelPointCloudError("model vertex count is below threshold")
    return ModelPointCloudResult(
        points=points,
        coordinate_frame="MODEL",
        metrics={
            "asset_path": asset_record.asset_path,
            "metadata_path": asset_record.metadata_path,
            "unit": asset_record.unit,
            "orientation": asset_record.orientation,
            "vertex_count": len(points),
            "bounds_m": _bounds(points),
            "loader": loader,
        },
    )


def _load_vertices(asset: Path) -> tuple[list[list[float]], str]:
    suffix = asset.suffix.lower()
    if suffix == ".obj":
        return _load_obj_vertices(asset), "OBJ"
    if suffix == ".ply":
        return _load_ascii_ply_vertices(asset), "PLY_ASCII"
    if suffix == ".stl":
        return _load_ascii_stl_vertices(asset), "STL_ASCII"
    raise ModelPointCloudError("head model suffix must be .obj, .ply, or .stl")


def _load_obj_vertices(asset: Path) -> list[list[float]]:
    points: list[list[float]] = []
    for line in asset.read_text(encoding="utf-8").splitlines():
        if not line.startswith("v "):
            continue
        parts = line.split()
        if len(parts) < 4:
            raise ModelPointCloudError("OBJ vertex rows must have x y z values")
        points.append(_parse_xyz(parts[1:4], "OBJ vertex"))
    return points


def _load_ascii_ply_vertices(asset: Path) -> list[list[float]]:
    lines = asset.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "ply":
        raise ModelPointCloudError("PLY file must start with ply")
    ascii_format = False
    vertex_count: int | None = None
    header_end: int | None = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped == "format ascii 1.0":
            ascii_format = True
            continue
        if stripped.startswith("element vertex "):
            parts = stripped.split()
            if len(parts) != 3:
                raise ModelPointCloudError("PLY vertex count header is invalid")
            vertex_count = _parse_count(parts[2], "PLY vertex count")
        if stripped == "end_header":
            header_end = index + 1
            break
    if vertex_count is None:
        raise ModelPointCloudError("PLY vertex count is required")
    if header_end is None:
        raise ModelPointCloudError("PLY end_header is required")
    if not ascii_format:
        raise ModelPointCloudError("PLY format must be ascii 1.0")
    vertex_lines = lines[header_end : header_end + vertex_count]
    if len(vertex_lines) != vertex_count:
        raise ModelPointCloudError("PLY vertex rows are incomplete")
    points: list[list[float]] = []
    for line in vertex_lines:
        parts = line.split()
        if len(parts) < 3:
            raise ModelPointCloudError("PLY vertex rows must have x y z values")
        points.append(_parse_xyz(parts[:3], "PLY vertex"))
    return points


def _load_ascii_stl_vertices(asset: Path) -> list[list[float]]:
    points: list[list[float]] = []
    for line in asset.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) == 4 and parts[0] == "vertex":
            points.append(_parse_xyz(parts[1:4], "STL vertex"))
    return points


def _parse_count(value: str, name: str) -> int:
    try:
        count = int(value)
    except ValueError as exc:
        raise ModelPointCloudError(f"{name} must be an integer") from exc
    if count <= 0:
        raise ModelPointCloudError(f"{name} must be positive")
    return count


def _parse_xyz(values: list[str], name: str) -> list[float]:
    try:
        point = [float(value) for value in values]
    except ValueError as exc:
        raise ModelPointCloudError(f"{name} values must be numeric") from exc
    for value in point:
        if not math.isfinite(value):
            raise ModelPointCloudError(f"{name} values must be finite")
    return point


def _validate_points(points: list[list[float]]) -> None:
    if not points:
        raise ModelPointCloudError("model vertex count is below threshold")
    for point in points:
        if len(point) != 3:
            raise ModelPointCloudError("model points must have 3 values")
        for value in point:
            if not isinstance(value, float) or not math.isfinite(value):
                raise ModelPointCloudError("model point values must be finite")


def _bounds(points: list[list[float]]) -> dict[str, list[float]]:
    columns = list(zip(*points))
    return {
        "min": [min(axis) for axis in columns],
        "max": [max(axis) for axis in columns],
    }
