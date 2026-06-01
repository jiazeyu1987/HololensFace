#!/usr/bin/env python
"""Fail-fast command wrapper for the Unity HoloLens UWP build."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = ROOT / "UnityClient"
DEFAULT_BUILD_OUTPUT = ROOT / "UnityClientBuild" / "HoloLensUwp"
DEFAULT_LOG = ROOT / "UnityClientBuild" / "unity-build.log"
EDITOR_BUILD_SCRIPT = Path("Assets/Editor/HoloLensUwpBuild.cs")


class UnityBuildError(RuntimeError):
    """Raised when the Unity UWP build cannot start or complete with required evidence."""


@dataclass(frozen=True)
class UnityBuildConfig:
    unity_editor_path: Path
    project_path: Path = DEFAULT_PROJECT
    build_output_path: Path = DEFAULT_BUILD_OUTPUT
    log_path: Path = DEFAULT_LOG


@dataclass(frozen=True)
class UnityBuildRecord:
    build_output_path: Path
    solution_path: Path
    appx_manifest_path: Path
    log_path: Path

    def to_dict(self) -> dict[str, str]:
        return {
            "build_output_path": self.build_output_path.as_posix(),
            "solution_path": self.solution_path.as_posix(),
            "appx_manifest_path": self.appx_manifest_path.as_posix(),
            "log_path": self.log_path.as_posix(),
        }


ProcessRunner = Callable[..., object]


def build_command(config: UnityBuildConfig) -> list[str]:
    _validate_config(config)
    return [
        str(config.unity_editor_path),
        "-batchmode",
        "-quit",
        "-projectPath",
        str(config.project_path),
        "-executeMethod",
        "HoloLensUwpBuild.Build",
        "-logFile",
        str(config.log_path),
        "--build-output",
        str(config.build_output_path),
    ]


def run_build(config: UnityBuildConfig, *, process_runner: ProcessRunner | None = None) -> UnityBuildRecord:
    command = build_command(config)
    config.build_output_path.parent.mkdir(parents=True, exist_ok=True)
    config.log_path.parent.mkdir(parents=True, exist_ok=True)
    runner = process_runner or subprocess.run
    completed = runner(command, check=False, capture_output=True, text=True)
    returncode = getattr(completed, "returncode", None)
    if returncode != 0:
        raise UnityBuildError(f"Unity HoloLens UWP build failed with exit code {completed.returncode}")
    return _build_record(config)


def _build_record(config: UnityBuildConfig) -> UnityBuildRecord:
    if not config.build_output_path.is_dir():
        raise UnityBuildError(f"Unity UWP build output directory is required: {config.build_output_path}")
    solutions = sorted(config.build_output_path.glob("*.sln"))
    if not solutions:
        raise UnityBuildError(f"Unity UWP solution is required in build output: {config.build_output_path}")
    manifests = sorted(config.build_output_path.rglob("Package.appxmanifest"))
    if not manifests:
        raise UnityBuildError(f"Unity UWP Package.appxmanifest is required in build output: {config.build_output_path}")
    return UnityBuildRecord(
        build_output_path=config.build_output_path,
        solution_path=solutions[0],
        appx_manifest_path=manifests[0],
        log_path=config.log_path,
    )


def _validate_config(config: UnityBuildConfig) -> None:
    if not config.unity_editor_path.exists():
        raise UnityBuildError(f"Unity Editor executable is required: {config.unity_editor_path}")
    if not config.project_path.exists():
        raise UnityBuildError(f"Unity project path is required: {config.project_path}")
    if not (config.project_path / "ProjectSettings" / "ProjectVersion.txt").exists():
        raise UnityBuildError("Unity ProjectVersion.txt is required before build")
    if not (config.project_path / "Packages" / "manifest.json").exists():
        raise UnityBuildError("Unity Packages/manifest.json is required before build")
    if not (config.project_path / EDITOR_BUILD_SCRIPT).exists():
        raise UnityBuildError("Unity HoloLensUwpBuild editor script is required before build")
    if not config.build_output_path.parent.exists():
        raise UnityBuildError(f"Unity build output parent directory is required: {config.build_output_path.parent}")
    if not config.log_path.parent.exists():
        raise UnityBuildError(f"Unity build log parent directory is required: {config.log_path.parent}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Unity HoloLens UWP build entry.")
    parser.add_argument("--unity-editor", required=True, help="Path to Unity.exe for the pinned editor version.")
    parser.add_argument("--project-path", default=str(DEFAULT_PROJECT), help="Path to the UnityClient project.")
    parser.add_argument("--build-output", default=str(DEFAULT_BUILD_OUTPUT), help="UWP build output directory.")
    parser.add_argument("--log-file", default=str(DEFAULT_LOG), help="Unity batchmode log file.")
    args = parser.parse_args(argv)

    try:
        record = run_build(
            UnityBuildConfig(
                unity_editor_path=Path(args.unity_editor),
                project_path=Path(args.project_path),
                build_output_path=Path(args.build_output),
                log_path=Path(args.log_file),
            )
        )
    except UnityBuildError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(record.to_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
