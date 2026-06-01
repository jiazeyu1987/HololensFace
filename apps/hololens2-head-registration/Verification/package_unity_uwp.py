#!/usr/bin/env python
"""Fail-fast MSBuild package wrapper for the Unity HoloLens UWP project."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUILD_OUTPUT = ROOT / "UnityClientBuild" / "HoloLensUwp"
DEFAULT_PACKAGE_OUTPUT = ROOT / "UnityClientBuild" / "AppPackages"
DEFAULT_LOG = ROOT / "UnityClientBuild" / "msbuild-package.log"
PRIMARY_PACKAGE_SUFFIXES = (".appxbundle", ".msixbundle", ".appx", ".msix")


class UwpPackageError(RuntimeError):
    """Raised when the UWP app package cannot start or complete with required evidence."""


@dataclass(frozen=True)
class UwpPackageConfig:
    msbuild_path: Path
    solution_path: Path
    appx_manifest_path: Path
    package_output_path: Path = DEFAULT_PACKAGE_OUTPUT
    log_path: Path = DEFAULT_LOG
    configuration: str = "Release"
    platform: str = "ARM64"


@dataclass(frozen=True)
class UwpPackageRecord:
    solution_path: Path
    appx_manifest_path: Path
    package_output_path: Path
    package_path: Path
    log_path: Path

    def to_dict(self) -> dict[str, str]:
        return {
            "solution_path": self.solution_path.as_posix(),
            "appx_manifest_path": self.appx_manifest_path.as_posix(),
            "package_output_path": self.package_output_path.as_posix(),
            "package_path": self.package_path.as_posix(),
            "log_path": self.log_path.as_posix(),
        }


ProcessRunner = Callable[..., object]


def package_command(config: UwpPackageConfig) -> list[str]:
    msbuild = _validate_config(config)
    return [
        str(msbuild),
        str(config.solution_path),
        "/restore",
        f"/p:Configuration={config.configuration}",
        f"/p:Platform={config.platform}",
        "/p:AppxBundle=Always",
        "/p:UapAppxPackageBuildMode=SideloadOnly",
        f"/p:AppxPackageDir={config.package_output_path}\\",
        f"/flp:logfile={config.log_path};verbosity=normal",
    ]


def run_package(config: UwpPackageConfig, *, process_runner: ProcessRunner | None = None) -> UwpPackageRecord:
    command = package_command(config)
    config.package_output_path.mkdir(parents=True, exist_ok=True)
    config.log_path.parent.mkdir(parents=True, exist_ok=True)
    runner = process_runner or subprocess.run
    completed = runner(command, check=False, capture_output=True, text=True)
    returncode = getattr(completed, "returncode", None)
    if returncode != 0:
        raise UwpPackageError(f"MSBuild UWP package failed with exit code {returncode}")
    return _package_record(config)


def _package_record(config: UwpPackageConfig) -> UwpPackageRecord:
    if not config.package_output_path.is_dir():
        raise UwpPackageError(f"UWP package output directory is required: {config.package_output_path}")
    packages = [
        path
        for path in sorted(config.package_output_path.rglob("*"))
        if path.is_file()
        and path.suffix.lower() in PRIMARY_PACKAGE_SUFFIXES
        and "Dependencies" not in path.parts
    ]
    if not packages:
        raise UwpPackageError(f"primary UWP app package is required in: {config.package_output_path}")
    if len(packages) != 1:
        raise UwpPackageError(f"exactly one primary UWP app package is required in: {config.package_output_path}")
    return UwpPackageRecord(
        solution_path=config.solution_path,
        appx_manifest_path=config.appx_manifest_path,
        package_output_path=config.package_output_path,
        package_path=packages[0],
        log_path=config.log_path,
    )


def _validate_config(config: UwpPackageConfig) -> Path:
    msbuild = _resolve_msbuild(config.msbuild_path)
    if not config.solution_path.is_file():
        raise UwpPackageError(f"UWP solution file is required: {config.solution_path}")
    if config.solution_path.suffix.lower() != ".sln":
        raise UwpPackageError(f"UWP solution must be a .sln file: {config.solution_path}")
    if not config.appx_manifest_path.is_file():
        raise UwpPackageError(f"Package.appxmanifest file is required: {config.appx_manifest_path}")
    if config.appx_manifest_path.name != "Package.appxmanifest":
        raise UwpPackageError(f"Package.appxmanifest file is required: {config.appx_manifest_path}")
    if not config.package_output_path.parent.is_dir():
        raise UwpPackageError(f"UWP package output parent directory is required: {config.package_output_path.parent}")
    if not config.log_path.parent.is_dir():
        raise UwpPackageError(f"MSBuild package log parent directory is required: {config.log_path.parent}")
    _required_text(config.configuration, "configuration")
    _required_text(config.platform, "platform")
    return msbuild


def _resolve_msbuild(msbuild_path: Path) -> Path:
    raw = str(msbuild_path)
    if not raw:
        raise UwpPackageError("MSBuild executable is required")
    if msbuild_path.exists():
        return msbuild_path
    found = shutil.which(raw)
    if found is None:
        raise UwpPackageError(f"MSBuild executable is required: {msbuild_path}")
    return Path(found)


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise UwpPackageError(f"{label} is required")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Package a Unity-generated HoloLens UWP project with MSBuild.")
    parser.add_argument("--msbuild", required=True, help="Path to MSBuild.exe or an explicit MSBuild command on PATH.")
    parser.add_argument("--solution", required=True, help="Unity-generated UWP solution path.")
    parser.add_argument("--appx-manifest", required=True, help="Unity-generated Package.appxmanifest path.")
    parser.add_argument("--package-output", default=str(DEFAULT_PACKAGE_OUTPUT), help="Directory for MSBuild app packages.")
    parser.add_argument("--log-file", default=str(DEFAULT_LOG), help="MSBuild file log path.")
    parser.add_argument("--configuration", default="Release", help="MSBuild configuration.")
    parser.add_argument("--platform", default="ARM64", help="MSBuild platform.")
    args = parser.parse_args(argv)

    try:
        record = run_package(
            UwpPackageConfig(
                msbuild_path=Path(args.msbuild),
                solution_path=Path(args.solution),
                appx_manifest_path=Path(args.appx_manifest),
                package_output_path=Path(args.package_output),
                log_path=Path(args.log_file),
                configuration=args.configuration,
                platform=args.platform,
            )
        )
    except UwpPackageError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(record.to_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
