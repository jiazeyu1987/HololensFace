from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ENTRY = ROOT / "Verification" / "package_unity_uwp.py"


def load_package_entry():
    if not PACKAGE_ENTRY.exists():
        raise AssertionError(f"Missing Unity UWP package entry: {PACKAGE_ENTRY}")
    spec = importlib.util.spec_from_file_location("package_unity_uwp", PACKAGE_ENTRY)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["package_unity_uwp"] = module
    spec.loader.exec_module(module)
    return module


class UnityPackageEntryTests(unittest.TestCase):
    def test_package_command_requires_msbuild_solution_manifest_and_output_parent(self) -> None:
        package_unity_uwp = load_package_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            build_output = root / "HoloLensUwp"
            build_output.mkdir()
            solution = build_output / "MarkerlessHeadRegistration.sln"
            solution.write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
            manifest = build_output / "Package.appxmanifest"
            manifest.write_text("<Package />\n", encoding="utf-8")
            config = package_unity_uwp.UwpPackageConfig(
                msbuild_path=msbuild,
                solution_path=solution,
                appx_manifest_path=manifest,
                package_output_path=root / "Packages" / "HoloLens",
                log_path=root / "Logs" / "msbuild-package.log",
            )

            with self.assertRaisesRegex(package_unity_uwp.UwpPackageError, "package output parent"):
                package_unity_uwp.package_command(config)

            config = package_unity_uwp.UwpPackageConfig(
                msbuild_path=root / "missing" / "MSBuild.exe",
                solution_path=solution,
                appx_manifest_path=manifest,
                package_output_path=root / "HoloLens",
                log_path=root / "Logs" / "msbuild-package.log",
            )
            (root / "HoloLens").parent.mkdir(exist_ok=True)
            (root / "Logs").mkdir(exist_ok=True)
            with self.assertRaisesRegex(package_unity_uwp.UwpPackageError, "MSBuild"):
                package_unity_uwp.package_command(config)

    def test_package_command_targets_release_arm64_app_bundle(self) -> None:
        package_unity_uwp = load_package_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            build_output = root / "HoloLensUwp"
            build_output.mkdir()
            solution = build_output / "MarkerlessHeadRegistration.sln"
            solution.write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
            manifest = build_output / "Package.appxmanifest"
            manifest.write_text("<Package />\n", encoding="utf-8")
            package_output = root / "AppPackages"
            logs = root / "Logs"
            logs.mkdir()
            config = package_unity_uwp.UwpPackageConfig(
                msbuild_path=msbuild,
                solution_path=solution,
                appx_manifest_path=manifest,
                package_output_path=package_output,
                log_path=logs / "msbuild-package.log",
            )

            command = package_unity_uwp.package_command(config)

        self.assertEqual(str(msbuild), command[0])
        self.assertIn(str(solution), command)
        self.assertIn("/restore", command)
        self.assertIn("/p:Configuration=Release", command)
        self.assertIn("/p:Platform=ARM64", command)
        self.assertIn("/p:AppxBundle=Always", command)
        self.assertIn("/p:UapAppxPackageBuildMode=SideloadOnly", command)
        self.assertIn(f"/p:AppxPackageDir={package_output}\\", command)

    def test_run_package_rejects_zero_exit_without_package_artifact(self) -> None:
        package_unity_uwp = load_package_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            config = write_package_inputs(Path(temp_dir))

            with self.assertRaisesRegex(package_unity_uwp.UwpPackageError, "primary UWP app package"):
                package_unity_uwp.run_package(config, process_runner=ReturningProcess())

    def test_run_package_returns_deployable_package_record(self) -> None:
        package_unity_uwp = load_package_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            config = write_package_inputs(Path(temp_dir))

            record = package_unity_uwp.run_package(config, process_runner=WritingPackage())

        payload = record.to_dict()
        self.assertEqual(config.solution_path.as_posix(), payload["solution_path"])
        self.assertEqual(config.appx_manifest_path.as_posix(), payload["appx_manifest_path"])
        self.assertEqual((config.package_output_path / "MarkerlessHeadRegistration.appxbundle").as_posix(), payload["package_path"])
        self.assertEqual(config.log_path.as_posix(), payload["log_path"])


def write_package_inputs(root: Path):
    package_unity_uwp = load_package_entry()
    msbuild = root / "MSBuild.exe"
    msbuild.write_text("msbuild", encoding="utf-8")
    build_output = root / "HoloLensUwp"
    build_output.mkdir()
    solution = build_output / "MarkerlessHeadRegistration.sln"
    solution.write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
    manifest = build_output / "Package.appxmanifest"
    manifest.write_text("<Package />\n", encoding="utf-8")
    package_output = root / "AppPackages"
    logs = root / "Logs"
    logs.mkdir()
    return package_unity_uwp.UwpPackageConfig(
        msbuild_path=msbuild,
        solution_path=solution,
        appx_manifest_path=manifest,
        package_output_path=package_output,
        log_path=logs / "msbuild-package.log",
    )


class ReturningProcess:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        return SimpleNamespace(returncode=0)


class WritingPackage:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        package_dir = next(item for item in command if item.startswith("/p:AppxPackageDir=")).split("=", 1)[1]
        output_path = Path(package_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        (output_path / "MarkerlessHeadRegistration.appxbundle").write_bytes(b"appx")
        return SimpleNamespace(returncode=0)


if __name__ == "__main__":
    unittest.main()
