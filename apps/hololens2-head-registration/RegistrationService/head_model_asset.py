"""Head model asset metadata validation for markerless registration."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


ALLOWED_SUFFIXES = {".obj", ".ply", ".stl"}
ALLOWED_UNITS = {"m"}
ALLOWED_ORIENTATIONS = {"RAS", "LPS"}


class HeadModelAssetError(ValueError):
    """Raised when a head model asset cannot be used for registration."""


@dataclass(frozen=True)
class HeadModelAssetRecord:
    status: str
    asset_path: str
    metadata_path: str
    unit: str
    orientation: str
    coordinate_frame: str
    scale_to_m: float
    source: str

    def to_dict(self) -> dict[str, str | float]:
        return {
            "status": self.status,
            "asset_path": self.asset_path,
            "metadata_path": self.metadata_path,
            "unit": self.unit,
            "orientation": self.orientation,
            "coordinate_frame": self.coordinate_frame,
            "scale_to_m": self.scale_to_m,
            "source": self.source,
        }


def validate_head_model_asset(*, asset_path: str | Path, metadata_path: str | Path) -> HeadModelAssetRecord:
    asset = Path(asset_path)
    metadata = Path(metadata_path)
    _validate_asset_path(asset)
    data = _load_metadata(metadata)

    metadata_asset = data.get("asset_path")
    if not isinstance(metadata_asset, str) or not metadata_asset:
        raise HeadModelAssetError("asset_path is required in head model metadata")
    if Path(metadata_asset).resolve() != asset.resolve():
        raise HeadModelAssetError("asset_path in metadata must match the configured head model asset")

    unit = data.get("unit")
    if unit not in ALLOWED_UNITS:
        raise HeadModelAssetError("unit must be m")

    orientation = data.get("orientation")
    if orientation not in ALLOWED_ORIENTATIONS:
        raise HeadModelAssetError("orientation must be RAS or LPS")

    coordinate_frame = data.get("coordinate_frame")
    if coordinate_frame != "MODEL":
        raise HeadModelAssetError("coordinate_frame must be MODEL")

    scale_to_m = data.get("scale_to_m")
    if isinstance(scale_to_m, bool) or not isinstance(scale_to_m, (int, float)) or not math.isfinite(scale_to_m):
        raise HeadModelAssetError("scale_to_m must be numeric")
    if float(scale_to_m) != 1.0:
        raise HeadModelAssetError("scale_to_m must be 1.0 because head model geometry must already be in meters")

    source = data.get("source")
    if not isinstance(source, str) or not source.strip():
        raise HeadModelAssetError("source is required in head model metadata")

    return HeadModelAssetRecord(
        status="HeadModelAssetAccepted",
        asset_path=str(asset.resolve()),
        metadata_path=str(metadata.resolve()),
        unit=unit,
        orientation=orientation,
        coordinate_frame=coordinate_frame,
        scale_to_m=float(scale_to_m),
        source=source.strip(),
    )


def _validate_asset_path(asset: Path) -> None:
    if not asset.exists():
        raise HeadModelAssetError(f"head model asset is missing: {asset}")
    if asset.suffix.lower() not in ALLOWED_SUFFIXES:
        raise HeadModelAssetError("head model suffix must be .obj, .ply, or .stl")
    if not asset.is_file():
        raise HeadModelAssetError("head model asset must be a file")


def _load_metadata(metadata: Path) -> dict[str, Any]:
    if not metadata.exists():
        raise HeadModelAssetError(f"head model metadata is missing: {metadata}")
    if not metadata.is_file():
        raise HeadModelAssetError("head model metadata must be a file")
    try:
        data = json.loads(metadata.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HeadModelAssetError(f"Invalid JSON in head model metadata: {exc}") from exc
    if not isinstance(data, dict):
        raise HeadModelAssetError("head model metadata JSON must be an object")
    return data
