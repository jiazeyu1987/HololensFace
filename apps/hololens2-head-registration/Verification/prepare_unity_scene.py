#!/usr/bin/env python
"""Fail-fast command wrapper for generating the Unity registration scene."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import math
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "UnityClient"
DEFAULT_SCENE_ASSET = "Assets/Scenes/MarkerlessHeadRegistration.unity"
DEFAULT_LOG = ROOT / "UnityClientBuild" / "unity-scene.log"
EDITOR_SCENE_SCRIPT = Path("Assets/Editor/HoloLensSceneBuilder.cs")


class UnityScenePrepareError(RuntimeError):
    """Raised when Unity scene generation cannot start or finish with required evidence."""


@dataclass(frozen=True)
class UnityScenePrepareConfig:
    unity_editor_path: Path
    head_model_asset_path: str
    manual_pose_host: str
    manual_pose_port: int
    manual_pose_timeout_s: float
    project_path: Path = DEFAULT_PROJECT
    scene_asset_path: str = DEFAULT_SCENE_ASSET
    log_path: Path = DEFAULT_LOG


ProcessRunner = Callable[..., subprocess.CompletedProcess[str]]


def prepare_scene_command(config: UnityScenePrepareConfig) -> list[str]:
    _validate_config(config)
    return [
        str(config.unity_editor_path),
        "-batchmode",
        "-quit",
        "-projectPath",
        str(config.project_path),
        "-executeMethod",
        "HoloLensSceneBuilder.CreateRegistrationScene",
        "-logFile",
        str(config.log_path),
        "--scene-path",
        config.scene_asset_path,
        "--head-model-asset",
        config.head_model_asset_path,
        "--manual-pose-host",
        config.manual_pose_host,
        "--manual-pose-port",
        str(config.manual_pose_port),
        "--manual-pose-timeout-s",
        _format_float(config.manual_pose_timeout_s),
    ]


def run_prepare_scene(
    config: UnityScenePrepareConfig,
    *,
    process_runner: ProcessRunner = subprocess.run,
) -> subprocess.CompletedProcess[str]:
    command = prepare_scene_command(config)
    config.log_path.parent.mkdir(parents=True, exist_ok=True)
    completed = process_runner(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        raise UnityScenePrepareError(f"Unity scene generation failed with exit code {completed.returncode}")
    _require_generated_artifacts(config)
    return completed


def _validate_config(config: UnityScenePrepareConfig) -> None:
    if not config.unity_editor_path.exists():
        raise UnityScenePrepareError(f"Unity Editor executable is required: {config.unity_editor_path}")
    if not config.project_path.exists():
        raise UnityScenePrepareError(f"Unity project path is required: {config.project_path}")
    if not (config.project_path / "ProjectSettings" / "ProjectVersion.txt").exists():
        raise UnityScenePrepareError("Unity ProjectVersion.txt is required before scene generation")
    if not (config.project_path / "Packages" / "manifest.json").exists():
        raise UnityScenePrepareError("Unity Packages/manifest.json is required before scene generation")
    if not (config.project_path / EDITOR_SCENE_SCRIPT).exists():
        raise UnityScenePrepareError("Unity HoloLensSceneBuilder editor script is required before scene generation")
    _validate_asset_path("scene", config.scene_asset_path, ".unity")
    _validate_asset_path("head model", config.head_model_asset_path, None)
    _validate_manual_pose_endpoint(config)
    if not (config.project_path / Path(config.head_model_asset_path)).exists():
        raise UnityScenePrepareError(f"Unity head model asset is required: {config.head_model_asset_path}")
    if not config.log_path.parent.exists():
        raise UnityScenePrepareError(f"Unity scene log parent directory is required: {config.log_path.parent}")


def _validate_asset_path(label: str, asset_path: str, suffix: str | None) -> None:
    if not asset_path or asset_path.strip() != asset_path:
        raise UnityScenePrepareError(f"Unity {label} asset path is required")
    if "\\" in asset_path or not asset_path.startswith("Assets/"):
        raise UnityScenePrepareError(f"Unity {label} asset path must be inside Assets/: {asset_path}")
    if ":" in asset_path:
        raise UnityScenePrepareError(f"Unity {label} asset path contains unsafe character")
    if ".." in Path(asset_path).parts:
        raise UnityScenePrepareError(f"Unity {label} asset path must be inside Assets/: {asset_path}")
    if suffix is not None and not asset_path.lower().endswith(suffix):
        raise UnityScenePrepareError(f"Unity {label} asset path must end with {suffix}: {asset_path}")


def _validate_manual_pose_endpoint(config: UnityScenePrepareConfig) -> None:
    if not isinstance(config.manual_pose_host, str) or not config.manual_pose_host.strip():
        raise UnityScenePrepareError("Unity manual pose PC host is required")
    if not isinstance(config.manual_pose_port, int) or config.manual_pose_port < 1 or config.manual_pose_port > 65535:
        raise UnityScenePrepareError("Unity manual pose PC port must be in range 1..65535")
    if (
        not isinstance(config.manual_pose_timeout_s, (int, float))
        or isinstance(config.manual_pose_timeout_s, bool)
        or not math.isfinite(config.manual_pose_timeout_s)
        or config.manual_pose_timeout_s <= 0
    ):
        raise UnityScenePrepareError("Unity manual pose timeout must be positive")


def _format_float(value: float) -> str:
    return format(float(value), "g")


def _require_generated_artifacts(config: UnityScenePrepareConfig) -> None:
    scene_path = config.project_path / Path(config.scene_asset_path)
    if not scene_path.is_file():
        raise UnityScenePrepareError(f"generated Unity scene asset is required: {scene_path}")
    if not config.log_path.is_file():
        raise UnityScenePrepareError(f"generated Unity scene log is required: {config.log_path}")
    if config.log_path.stat().st_size <= 0:
        raise UnityScenePrepareError(f"generated Unity scene log must be non-empty: {config.log_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate the Unity markerless registration scene.")
    parser.add_argument("--unity-editor", required=True, help="Path to Unity.exe for the pinned editor version.")
    parser.add_argument("--project-path", default=str(DEFAULT_PROJECT), help="Path to the UnityClient project.")
    parser.add_argument("--scene-path", default=DEFAULT_SCENE_ASSET, help="Unity scene asset path under Assets/.")
    parser.add_argument("--head-model-asset", required=True, help="Unity head model asset path under Assets/.")
    parser.add_argument("--manual-pose-host", required=True, help="PC host that receives Unity manual initial-pose evidence.")
    parser.add_argument("--manual-pose-port", type=int, required=True, help="PC TCP port for manual initial-pose evidence.")
    parser.add_argument("--manual-pose-timeout-s", type=float, required=True, help="TCP timeout for manual initial-pose evidence.")
    parser.add_argument("--log-file", default=str(DEFAULT_LOG), help="Unity batchmode log file.")
    args = parser.parse_args(argv)

    try:
        run_prepare_scene(
            UnityScenePrepareConfig(
                unity_editor_path=Path(args.unity_editor),
                project_path=Path(args.project_path),
                scene_asset_path=args.scene_path,
                head_model_asset_path=args.head_model_asset,
                manual_pose_host=args.manual_pose_host,
                manual_pose_port=args.manual_pose_port,
                manual_pose_timeout_s=args.manual_pose_timeout_s,
                log_path=Path(args.log_file),
            )
        )
    except UnityScenePrepareError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
