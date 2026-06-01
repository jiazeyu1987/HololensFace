#!/usr/bin/env python
"""Import a validated head model asset into the UnityClient project."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "UnityClient"
HEAD_MODEL_VALIDATOR = ROOT / "RegistrationService" / "head_model_asset.py"


class UnityHeadModelImportError(RuntimeError):
    """Raised when a head model cannot be imported into UnityClient with required evidence."""


@dataclass(frozen=True)
class UnityHeadModelImportConfig:
    source_asset_path: Path
    source_metadata_path: Path
    unity_project_path: Path
    unity_asset_path: str


@dataclass(frozen=True)
class UnityHeadModelImportRecord:
    unity_asset_path: str
    unity_metadata_path: str
    imported_asset_path: str
    imported_metadata_path: str
    source_asset_path: str
    source_metadata_path: str
    unit: str
    orientation: str
    coordinate_frame: str
    scale_to_m: float

    def to_dict(self) -> dict[str, str | float]:
        return {
            "unity_asset_path": self.unity_asset_path,
            "unity_metadata_path": self.unity_metadata_path,
            "imported_asset_path": self.imported_asset_path,
            "imported_metadata_path": self.imported_metadata_path,
            "source_asset_path": self.source_asset_path,
            "source_metadata_path": self.source_metadata_path,
            "unit": self.unit,
            "orientation": self.orientation,
            "coordinate_frame": self.coordinate_frame,
            "scale_to_m": self.scale_to_m,
        }


def import_unity_head_model(config: UnityHeadModelImportConfig) -> UnityHeadModelImportRecord:
    validator = _load_head_model_validator()
    project = _validate_unity_project(config.unity_project_path)
    unity_asset_path = _validate_unity_asset_path(config.unity_asset_path)
    validated = validator.validate_head_model_asset(
        asset_path=config.source_asset_path,
        metadata_path=config.source_metadata_path,
    )
    if Path(validated.asset_path).suffix.lower() != ".obj":
        raise UnityHeadModelImportError("Unity display head model asset must be .obj for GameObject import")

    target_asset = project / Path(unity_asset_path)
    target_metadata = target_asset.with_name(target_asset.stem + ".metadata.json")
    _ensure_target_available(target_asset)
    _ensure_target_available(target_metadata)

    target_asset.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(validated.asset_path, target_asset)
    _write_imported_metadata(
        source_metadata_path=Path(validated.metadata_path),
        source_asset_path=Path(validated.asset_path),
        target_asset_path=target_asset,
        target_metadata_path=target_metadata,
    )
    imported_record = validator.validate_head_model_asset(
        asset_path=target_asset,
        metadata_path=target_metadata,
    )

    return UnityHeadModelImportRecord(
        unity_asset_path=unity_asset_path,
        unity_metadata_path=str(Path(unity_asset_path).with_name(Path(unity_asset_path).stem + ".metadata.json")).replace("\\", "/"),
        imported_asset_path=str(target_asset.resolve()),
        imported_metadata_path=str(target_metadata.resolve()),
        source_asset_path=validated.asset_path,
        source_metadata_path=validated.metadata_path,
        unit=imported_record.unit,
        orientation=imported_record.orientation,
        coordinate_frame=imported_record.coordinate_frame,
        scale_to_m=imported_record.scale_to_m,
    )


def _load_head_model_validator():
    spec = importlib.util.spec_from_file_location("head_model_asset_for_unity_import", HEAD_MODEL_VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    if spec is None or spec.loader is None:
        raise UnityHeadModelImportError(f"Head model validator cannot be loaded: {HEAD_MODEL_VALIDATOR}")
    sys.modules["head_model_asset_for_unity_import"] = module
    spec.loader.exec_module(module)
    return module


def _validate_unity_project(project_path: Path) -> Path:
    project = Path(project_path)
    if not project.exists():
        raise UnityHeadModelImportError(f"Unity project path is required: {project}")
    if not (project / "ProjectSettings" / "ProjectVersion.txt").exists():
        raise UnityHeadModelImportError("Unity ProjectVersion.txt is required before head model import")
    if not (project / "Packages" / "manifest.json").exists():
        raise UnityHeadModelImportError("Unity Packages/manifest.json is required before head model import")
    return project


def _validate_unity_asset_path(unity_asset_path: str) -> str:
    if not unity_asset_path or unity_asset_path.strip() != unity_asset_path:
        raise UnityHeadModelImportError("Unity head model asset path is required")
    if "\\" in unity_asset_path or not unity_asset_path.startswith("Assets/"):
        raise UnityHeadModelImportError("Unity head model asset path must be inside Assets/")
    if ":" in unity_asset_path:
        raise UnityHeadModelImportError("Unity head model asset path contains unsafe character")
    if Path(unity_asset_path).suffix.lower() != ".obj":
        raise UnityHeadModelImportError("Unity head model asset path must end with .obj")
    if ".." in Path(unity_asset_path).parts:
        raise UnityHeadModelImportError("Unity head model asset path must be inside Assets/")
    return unity_asset_path


def _ensure_target_available(path: Path) -> None:
    if path.exists():
        raise UnityHeadModelImportError(f"Unity import target already exists: {path}")


def _write_imported_metadata(
    *,
    source_metadata_path: Path,
    source_asset_path: Path,
    target_asset_path: Path,
    target_metadata_path: Path,
) -> None:
    try:
        metadata: dict[str, Any] = json.loads(source_metadata_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise UnityHeadModelImportError(f"Invalid JSON in source head model metadata: {exc}") from exc
    if not isinstance(metadata, dict):
        raise UnityHeadModelImportError("Source head model metadata JSON must be an object")
    metadata["asset_path"] = str(target_asset_path.resolve())
    metadata["source_asset_path"] = str(source_asset_path.resolve())
    metadata["source_metadata_path"] = str(source_metadata_path.resolve())
    target_metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import a validated OBJ head model into UnityClient.")
    parser.add_argument("--source-asset", required=True, help="Validated source head model OBJ path.")
    parser.add_argument("--source-metadata", required=True, help="Validated source head model metadata JSON path.")
    parser.add_argument("--unity-project", default=str(DEFAULT_PROJECT), help="UnityClient project path.")
    parser.add_argument("--unity-asset-path", required=True, help="Destination Unity asset path under Assets/.")
    args = parser.parse_args(argv)

    try:
        record = import_unity_head_model(
            UnityHeadModelImportConfig(
                source_asset_path=Path(args.source_asset),
                source_metadata_path=Path(args.source_metadata),
                unity_project_path=Path(args.unity_project),
                unity_asset_path=args.unity_asset_path,
            )
        )
    except (UnityHeadModelImportError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(record.to_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
