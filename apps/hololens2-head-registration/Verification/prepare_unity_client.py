#!/usr/bin/env python
"""Prepare UnityClient by importing a validated head model and generating the scene."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Callable, Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "UnityClient"
DEFAULT_UNITY_ASSET = "Assets/HeadModels/SubjectHead.obj"
DEFAULT_SCENE_ASSET = "Assets/Scenes/MarkerlessHeadRegistration.unity"
DEFAULT_SCENE_LOG = ROOT / "UnityClientBuild" / "unity-scene.log"
IMPORT_MODULE = ROOT / "Verification" / "import_unity_head_model.py"
SCENE_MODULE = ROOT / "Verification" / "prepare_unity_scene.py"
EDITOR_SCENE_SCRIPT = Path("Assets/Editor/HoloLensSceneBuilder.cs")


class UnityClientPrepareError(RuntimeError):
    """Raised when UnityClient preparation cannot start or finish with required evidence."""


@dataclass(frozen=True)
class UnityClientPrepareConfig:
    unity_editor_path: Path
    source_asset_path: Path
    source_metadata_path: Path
    manual_pose_host: str
    manual_pose_port: int
    manual_pose_timeout_s: float
    unity_project_path: Path = DEFAULT_PROJECT
    unity_asset_path: str = DEFAULT_UNITY_ASSET
    scene_asset_path: str = DEFAULT_SCENE_ASSET
    scene_log_path: Path = DEFAULT_SCENE_LOG


@dataclass(frozen=True)
class UnityClientPrepareRecord:
    unity_asset_path: str
    imported_asset_path: str
    imported_metadata_path: str
    scene_asset_path: str
    scene_log_path: str

    def to_dict(self) -> dict[str, str]:
        return {
            "unity_asset_path": self.unity_asset_path,
            "imported_asset_path": self.imported_asset_path,
            "imported_metadata_path": self.imported_metadata_path,
            "scene_asset_path": self.scene_asset_path,
            "scene_log_path": self.scene_log_path,
        }


SceneRunner = Callable[[Any], object]


def prepare_unity_client(
    config: UnityClientPrepareConfig,
    *,
    scene_runner: SceneRunner | None = None,
) -> UnityClientPrepareRecord:
    import_module = _load_module("import_unity_head_model_for_prepare", IMPORT_MODULE)
    scene_module = _load_module("prepare_unity_scene_for_prepare", SCENE_MODULE)
    _preflight_scene_generation(config)

    import_record = import_module.import_unity_head_model(
        import_module.UnityHeadModelImportConfig(
            source_asset_path=config.source_asset_path,
            source_metadata_path=config.source_metadata_path,
            unity_project_path=config.unity_project_path,
            unity_asset_path=config.unity_asset_path,
        )
    )

    scene_config = scene_module.UnityScenePrepareConfig(
        unity_editor_path=config.unity_editor_path,
        project_path=config.unity_project_path,
        scene_asset_path=config.scene_asset_path,
        head_model_asset_path=import_record.unity_asset_path,
        manual_pose_host=config.manual_pose_host,
        manual_pose_port=config.manual_pose_port,
        manual_pose_timeout_s=config.manual_pose_timeout_s,
        log_path=config.scene_log_path,
    )
    runner = scene_runner if scene_runner is not None else scene_module.run_prepare_scene
    try:
        runner(scene_config)
        _require_scene_artifacts(config.unity_project_path, config.scene_asset_path, config.scene_log_path)
    except RuntimeError as exc:
        _remove_imported_files(import_record, config.unity_project_path)
        raise UnityClientPrepareError(f"Unity scene generation failed after head model import: {exc}") from exc

    return UnityClientPrepareRecord(
        unity_asset_path=import_record.unity_asset_path,
        imported_asset_path=import_record.imported_asset_path,
        imported_metadata_path=import_record.imported_metadata_path,
        scene_asset_path=config.scene_asset_path,
        scene_log_path=str(config.scene_log_path),
    )


def _preflight_scene_generation(config: UnityClientPrepareConfig) -> None:
    if not config.unity_editor_path.exists():
        raise UnityClientPrepareError(f"Unity Editor executable is required: {config.unity_editor_path}")
    if not config.unity_project_path.exists():
        raise UnityClientPrepareError(f"Unity project path is required: {config.unity_project_path}")
    if not (config.unity_project_path / "ProjectSettings" / "ProjectVersion.txt").exists():
        raise UnityClientPrepareError("Unity ProjectVersion.txt is required before client preparation")
    if not (config.unity_project_path / "Packages" / "manifest.json").exists():
        raise UnityClientPrepareError("Unity Packages/manifest.json is required before client preparation")
    if not (config.unity_project_path / EDITOR_SCENE_SCRIPT).exists():
        raise UnityClientPrepareError("Unity HoloLensSceneBuilder editor script is required before client preparation")
    if not config.scene_log_path.parent.exists():
        raise UnityClientPrepareError(f"Unity scene log parent directory is required: {config.scene_log_path.parent}")
    _validate_unity_asset_path("scene", config.scene_asset_path, ".unity")
    _validate_manual_pose_endpoint(config)


def _validate_unity_asset_path(label: str, asset_path: str, suffix: str | None) -> None:
    if not asset_path or asset_path.strip() != asset_path:
        raise UnityClientPrepareError(f"Unity {label} asset path is required")
    if "\\" in asset_path or not asset_path.startswith("Assets/"):
        raise UnityClientPrepareError(f"Unity {label} asset path must be inside Assets/: {asset_path}")
    if ":" in asset_path:
        raise UnityClientPrepareError(f"Unity {label} asset path contains unsafe character")
    if ".." in Path(asset_path).parts:
        raise UnityClientPrepareError(f"Unity {label} asset path must be inside Assets/: {asset_path}")
    if suffix is not None and not asset_path.lower().endswith(suffix):
        raise UnityClientPrepareError(f"Unity {label} asset path must end with {suffix}: {asset_path}")


def _validate_manual_pose_endpoint(config: UnityClientPrepareConfig) -> None:
    if not isinstance(config.manual_pose_host, str) or not config.manual_pose_host.strip():
        raise UnityClientPrepareError("Unity manual pose PC host is required")
    if not isinstance(config.manual_pose_port, int) or config.manual_pose_port < 1 or config.manual_pose_port > 65535:
        raise UnityClientPrepareError("Unity manual pose PC port must be in range 1..65535")
    if (
        not isinstance(config.manual_pose_timeout_s, (int, float))
        or isinstance(config.manual_pose_timeout_s, bool)
        or not math.isfinite(config.manual_pose_timeout_s)
        or config.manual_pose_timeout_s <= 0
    ):
        raise UnityClientPrepareError("Unity manual pose timeout must be positive")


def _load_module(module_name: str, module_path: Path):
    if not module_path.exists():
        raise UnityClientPrepareError(f"Required Unity preparation module is missing: {module_path}")
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    if spec is None or spec.loader is None:
        raise UnityClientPrepareError(f"Required Unity preparation module cannot be loaded: {module_path}")
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _remove_imported_files(import_record: Any, unity_project_path: Path) -> None:
    project_root = unity_project_path.resolve()
    for raw_path in (import_record.imported_metadata_path, import_record.imported_asset_path):
        path = Path(raw_path).resolve()
        try:
            path.relative_to(project_root)
        except ValueError as exc:
            raise UnityClientPrepareError(f"Imported path is outside Unity project: {path}") from exc
        if path.exists():
            path.unlink()


def _require_scene_artifacts(unity_project_path: Path, scene_asset_path: str, scene_log_path: Path) -> None:
    scene_path = unity_project_path / Path(scene_asset_path)
    if not scene_path.is_file():
        raise UnityClientPrepareError(f"generated Unity scene asset is required: {scene_path}")
    if not scene_log_path.is_file():
        raise UnityClientPrepareError(f"generated Unity scene log is required: {scene_log_path}")
    if scene_log_path.stat().st_size <= 0:
        raise UnityClientPrepareError(f"generated Unity scene log must be non-empty: {scene_log_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import a validated head model and generate the UnityClient scene.")
    parser.add_argument("--unity-editor", required=True, help="Path to Unity.exe for the pinned editor version.")
    parser.add_argument("--source-asset", required=True, help="Validated source head model OBJ path.")
    parser.add_argument("--source-metadata", required=True, help="Validated source head model metadata JSON path.")
    parser.add_argument("--manual-pose-host", required=True, help="PC host that receives Unity manual initial-pose evidence.")
    parser.add_argument("--manual-pose-port", type=int, required=True, help="PC TCP port for manual initial-pose evidence.")
    parser.add_argument("--manual-pose-timeout-s", type=float, required=True, help="TCP timeout for manual initial-pose evidence.")
    parser.add_argument("--unity-project", default=str(DEFAULT_PROJECT), help="UnityClient project path.")
    parser.add_argument("--unity-asset-path", default=DEFAULT_UNITY_ASSET, help="Destination Unity OBJ asset path.")
    parser.add_argument("--scene-path", default=DEFAULT_SCENE_ASSET, help="Generated Unity scene asset path.")
    parser.add_argument("--scene-log", default=str(DEFAULT_SCENE_LOG), help="Unity scene-generation log file.")
    args = parser.parse_args(argv)

    try:
        record = prepare_unity_client(
            UnityClientPrepareConfig(
                unity_editor_path=Path(args.unity_editor),
                source_asset_path=Path(args.source_asset),
                source_metadata_path=Path(args.source_metadata),
                manual_pose_host=args.manual_pose_host,
                manual_pose_port=args.manual_pose_port,
                manual_pose_timeout_s=args.manual_pose_timeout_s,
                unity_project_path=Path(args.unity_project),
                unity_asset_path=args.unity_asset_path,
                scene_asset_path=args.scene_path,
                scene_log_path=Path(args.scene_log),
            )
        )
    except (UnityClientPrepareError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(record.to_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
