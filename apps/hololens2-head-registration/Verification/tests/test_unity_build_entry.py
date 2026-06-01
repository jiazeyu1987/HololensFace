from __future__ import annotations

import importlib.util
import re
from types import SimpleNamespace
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = ROOT / "UnityClient" / "Assets" / "Editor" / "HoloLensUwpBuild.cs"
SCENE_VALIDATOR = ROOT / "UnityClient" / "Assets" / "Editor" / "HoloLensSceneValidator.cs"
BUILD_ENTRY = ROOT / "Verification" / "build_unity_client.py"

SPEC = importlib.util.spec_from_file_location("build_unity_client", BUILD_ENTRY)
build_unity_client = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["build_unity_client"] = build_unity_client
SPEC.loader.exec_module(build_unity_client)


class UnityBuildEntryTests(unittest.TestCase):
    def test_editor_build_script_targets_arm64_uwp_hololens(self) -> None:
        self.assertTrue(BUILD_SCRIPT.exists(), BUILD_SCRIPT)
        text = BUILD_SCRIPT.read_text(encoding="utf-8")

        for required in (
            "public static class HoloLensUwpBuild",
            "public static void Build()",
            "BuildTarget.WSAPlayer",
            "BuildTargetGroup.WSA",
            "WSASDK.UWP",
            "WSAUWPBuildType.D3D",
            'wsaArchitecture = "ARM64"',
            "WSASubtarget.HoloLens",
            "EditorBuildSettings.scenes",
            "BuildPipeline.BuildPlayer",
            "BuildResult.Succeeded",
            "--build-output",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_editor_build_script_runs_scene_validator_before_build_player(self) -> None:
        text = BUILD_SCRIPT.read_text(encoding="utf-8")
        validator_index = text.find("HoloLensSceneValidator.ValidateEnabledScenes(scenes)")
        build_index = text.find("BuildPipeline.BuildPlayer")

        self.assertGreater(validator_index, -1)
        self.assertGreater(build_index, -1)
        self.assertLess(validator_index, build_index)

    def test_scene_validator_requires_hololens_registration_scene_bindings(self) -> None:
        self.assertTrue(SCENE_VALIDATOR.exists(), SCENE_VALIDATOR)
        text = SCENE_VALIDATOR.read_text(encoding="utf-8")

        for required in (
            "public static class HoloLensSceneValidator",
            "public static void ValidateEnabledScenes(string[] scenes)",
            "EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single)",
            "RequireSceneComponent<RegistrationTcpListener>",
            "RequireSceneComponent<RegistrationMessageReceiver>",
            "RequireSceneComponent<RegistrationStatusHud>",
            "RequireSceneComponent<RegistrationHeadModelLoader>",
            "RequireSceneComponent<ManualCoarseAlignmentController>",
            "RequireSceneComponent<ManualInitialPoseTcpSender>",
            "RequireSceneComponent<ManualCoarseAlignmentOperatorPanel>",
            "RequireSerializedObjectReference(listener, \"receiver\", scenePath)",
            "RequireSerializedObjectReference(listener, \"statusHud\", scenePath)",
            "RequireSerializedObjectReference(loader, \"headModelPrefab\", scenePath)",
            "RequireSerializedObjectReference(loader, \"modelRoot\", scenePath)",
            "RequireSerializedObjectReference(loader, \"receiver\", scenePath)",
            "RequireSerializedObjectReference(loader, \"manualAlignmentController\", scenePath)",
            "RequireSerializedStringValue(manualInitialPoseSender, \"pcHost\", scenePath)",
            "RequireSerializedIntegerRange(manualInitialPoseSender, \"pcPort\", scenePath, 1, 65535)",
            "RequireSerializedPositiveFloat(manualInitialPoseSender, \"connectTimeoutSeconds\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"manualAlignmentController\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"manualInitialPoseSender\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"operatorIdInput\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"manualReasonInput\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"reprojectionErrorInput\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"beginButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"captureButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeLeftButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeRightButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeUpButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeDownButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeForwardButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"nudgeBackButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"yawLeftButton\", scenePath)",
            "RequireSerializedObjectReference(operatorPanel, \"yawRightButton\", scenePath)",
            "RequireSerializedObjectReference(hud, \"statusText\", scenePath)",
            "RequireSerializedObjectReference(hud, \"qualityText\", scenePath)",
            "RequireSerializedObjectReference(hud, \"failureText\", scenePath)",
            "InvalidOperationException",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"return\s+true\s*;",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)

    def test_build_entry_requires_real_unity_editor_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = write_minimal_project(root / "UnityClient")
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=root / "missing" / "Unity.exe",
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )

            with self.assertRaisesRegex(build_unity_client.UnityBuildError, "Unity Editor"):
                build_unity_client.build_command(config)

    def test_build_entry_requires_project_scaffold_and_editor_build_script(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = root / "UnityClient"
            project.mkdir()
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=unity,
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )

            with self.assertRaisesRegex(build_unity_client.UnityBuildError, "ProjectVersion"):
                build_unity_client.build_command(config)

            write_minimal_project(project)
            (project / "Assets" / "Editor" / "HoloLensUwpBuild.cs").unlink()
            with self.assertRaisesRegex(build_unity_client.UnityBuildError, "HoloLensUwpBuild"):
                build_unity_client.build_command(config)

    def test_build_entry_emits_batchmode_execute_method_command(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_project(root / "UnityClient")
            (root / "Build").mkdir()
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=unity,
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )

            command = build_unity_client.build_command(config)

        self.assertEqual(str(unity), command[0])
        self.assertIn("-batchmode", command)
        self.assertIn("-quit", command)
        self.assertIn("-projectPath", command)
        self.assertIn(str(project), command)
        self.assertIn("-executeMethod", command)
        self.assertIn("HoloLensUwpBuild.Build", command)
        self.assertIn("--build-output", command)
        self.assertIn(str(root / "Build" / "HoloLensUwp"), command)

    def test_run_build_requires_generated_uwp_project_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_project(root / "UnityClient")
            (root / "Build").mkdir()
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=unity,
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )
            config.build_output_path.mkdir()

            with self.assertRaisesRegex(build_unity_client.UnityBuildError, "UWP solution"):
                build_unity_client.run_build(config, process_runner=ReturningProcess())

    def test_run_build_requires_generated_appx_manifest_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_project(root / "UnityClient")
            (root / "Build").mkdir()
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=unity,
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )

            with self.assertRaisesRegex(build_unity_client.UnityBuildError, "Package.appxmanifest"):
                build_unity_client.run_build(config, process_runner=WritingOnlySolution())

    def test_run_build_returns_generated_uwp_artifact_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_project(root / "UnityClient")
            (root / "Build").mkdir()
            config = build_unity_client.UnityBuildConfig(
                unity_editor_path=unity,
                project_path=project,
                build_output_path=root / "Build" / "HoloLensUwp",
                log_path=root / "Build" / "unity-build.log",
            )

            record = build_unity_client.run_build(config, process_runner=WritingUwpArtifacts())

        payload = record.to_dict()
        self.assertEqual((root / "Build" / "HoloLensUwp").as_posix(), payload["build_output_path"])
        self.assertEqual((root / "Build" / "HoloLensUwp" / "MarkerlessHeadRegistration.sln").as_posix(), payload["solution_path"])
        self.assertEqual((root / "Build" / "HoloLensUwp" / "Package.appxmanifest").as_posix(), payload["appx_manifest_path"])
        self.assertEqual((root / "Build" / "unity-build.log").as_posix(), payload["log_path"])


def write_minimal_project(project: Path) -> Path:
    (project / "ProjectSettings").mkdir(parents=True, exist_ok=True)
    (project / "Packages").mkdir(parents=True, exist_ok=True)
    (project / "Assets" / "Editor").mkdir(parents=True, exist_ok=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2020.3.46f1\n",
        encoding="utf-8",
    )
    (project / "Packages" / "manifest.json").write_text('{"dependencies": {}}\n', encoding="utf-8")
    (project / "Assets" / "Editor" / "HoloLensUwpBuild.cs").write_text(
        "public static class HoloLensUwpBuild {}\n",
        encoding="utf-8",
    )
    return project


class ReturningProcess:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        return SimpleNamespace(returncode=0)


class WritingUwpArtifacts:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        output_path = Path(command[command.index("--build-output") + 1])
        output_path.mkdir(parents=True)
        (output_path / "MarkerlessHeadRegistration.sln").write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
        (output_path / "Package.appxmanifest").write_text("<Package />\n", encoding="utf-8")
        return SimpleNamespace(returncode=0)


class WritingOnlySolution:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        output_path = Path(command[command.index("--build-output") + 1])
        output_path.mkdir(parents=True)
        (output_path / "MarkerlessHeadRegistration.sln").write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
        return SimpleNamespace(returncode=0)


if __name__ == "__main__":
    unittest.main()
