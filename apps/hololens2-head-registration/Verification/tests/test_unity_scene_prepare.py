from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
UNITY_CLIENT = ROOT / "UnityClient"
SCENE_BUILDER = UNITY_CLIENT / "Assets" / "Editor" / "HoloLensSceneBuilder.cs"
SCENE_PREPARE = ROOT / "Verification" / "prepare_unity_scene.py"


class UnityScenePrepareTests(unittest.TestCase):
    def test_editor_scene_builder_creates_registration_scene_and_build_settings(self) -> None:
        self.assertTrue(SCENE_BUILDER.exists(), SCENE_BUILDER)
        text = SCENE_BUILDER.read_text(encoding="utf-8")

        for required in (
            "public static class HoloLensSceneBuilder",
            "public static void CreateRegistrationScene()",
            "EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single)",
            'new GameObject("MarkerlessHeadRegistration")',
            "AddComponent<RegistrationMessageReceiver>()",
            "AddComponent<RegistrationTcpListener>()",
            "AddComponent<RegistrationStatusHud>()",
            "AddComponent<RegistrationHeadModelLoader>()",
            "AddComponent<ManualCoarseAlignmentController>()",
            "AddComponent<ManualInitialPoseTcpSender>()",
            "AddComponent<ManualCoarseAlignmentOperatorPanel>()",
            'CreateHudText("RegistrationStatusText"',
            'CreateHudText("RegistrationQualityText"',
            'CreateHudText("RegistrationFailureText"',
            'CreateManualAlignmentPanel("ManualAlignmentPanel"',
            'CreateInputField("ManualOperatorIdInput"',
            'CreateInputField("ManualReasonInput"',
            'CreateInputField("ManualReprojectionErrorInput"',
            'CreateButton("ManualBeginButton"',
            'CreateButton("ManualCaptureButton"',
            'RequireUnityAsset<GameObject>(headModelAssetPath)',
            'AssignObjectReference(listener, "receiver", receiver)',
            'AssignObjectReference(listener, "statusHud", hud)',
            'AssignObjectReference(loader, "headModelPrefab", headModelAsset)',
            'AssignObjectReference(loader, "modelRoot", modelRoot.transform)',
            'AssignObjectReference(loader, "receiver", receiver)',
            'AssignObjectReference(loader, "manualAlignmentController", manualAlignmentController)',
            'AssignStringValue(manualInitialPoseSender, "pcHost"',
            'AssignIntegerValue(manualInitialPoseSender, "pcPort"',
            'AssignFloatValue(manualInitialPoseSender, "connectTimeoutSeconds"',
            'AssignObjectReference(operatorPanel, "manualAlignmentController", manualAlignmentController)',
            'AssignObjectReference(operatorPanel, "manualInitialPoseSender", manualInitialPoseSender)',
            'AssignObjectReference(operatorPanel, "operatorIdInput", operatorIdInput)',
            'AssignObjectReference(operatorPanel, "manualReasonInput", manualReasonInput)',
            'AssignObjectReference(operatorPanel, "reprojectionErrorInput", reprojectionErrorInput)',
            'AssignObjectReference(operatorPanel, "beginButton", beginButton)',
            'AssignObjectReference(operatorPanel, "captureButton", captureButton)',
            'AssignObjectReference(hud, "statusText", statusText)',
            'AssignObjectReference(hud, "qualityText", qualityText)',
            'AssignObjectReference(hud, "failureText", failureText)',
            "EditorSceneManager.SaveScene(scene, scenePath)",
            "EditorBuildSettings.scenes",
            "HoloLensSceneValidator.ValidateEnabledScenes(new[] { scenePath })",
            'value.Contains(":")',
            'value.Split(\'/\')',
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"return\s+true\s*;",
            r"GameObject\.CreatePrimitive",
            r"Matrix4x4\.identity",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)

    def test_scene_prepare_requires_real_unity_editor_path(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = write_minimal_scene_project(root / "UnityClient")
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=root / "missing" / "Unity.exe",
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=root / "Logs" / "scene.log",
            )

            with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, "Unity Editor"):
                prepare_unity_scene.prepare_scene_command(config)

    def test_scene_prepare_requires_head_model_asset_inside_project(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient", include_head_asset=False)
            (root / "Logs").mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=root / "Logs" / "scene.log",
            )

            with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, "head model"):
                prepare_unity_scene.prepare_scene_command(config)

    def test_scene_prepare_rejects_unsafe_unity_asset_paths(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            (root / "Logs").mkdir()

            cases = (
                {"scene": "Assets/Scenes/Head:Bad.unity", "head": "Assets/HeadModels/SubjectHead.obj", "message": "unsafe"},
                {"scene": "Assets/Scenes/../Bad.unity", "head": "Assets/HeadModels/SubjectHead.obj", "message": "inside Assets"},
                {"scene": "Assets/Scenes/MarkerlessHeadRegistration.unity", "head": "Assets/HeadModels/Head:Bad.obj", "message": "unsafe"},
                {"scene": "Assets/Scenes/MarkerlessHeadRegistration.unity", "head": "Assets/HeadModels/../SubjectHead.obj", "message": "inside Assets"},
            )
            for case in cases:
                with self.subTest(case=case):
                    config = prepare_unity_scene.UnityScenePrepareConfig(
                        unity_editor_path=unity,
                        project_path=project,
                        scene_asset_path=case["scene"],
                        head_model_asset_path=case["head"],
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        log_path=root / "Logs" / "scene.log",
                    )
                    with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, case["message"]):
                        prepare_unity_scene.prepare_scene_command(config)

    def test_scene_prepare_rejects_missing_manual_pose_pc_endpoint(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            (root / "Logs").mkdir()

            cases = (
                {"host": "", "port": 38110, "timeout": 0.5, "message": "manual pose PC host"},
                {"host": "192.168.1.10", "port": 0, "timeout": 0.5, "message": "manual pose PC port"},
                {"host": "192.168.1.10", "port": 38110, "timeout": 0.0, "message": "manual pose timeout"},
            )
            for case in cases:
                with self.subTest(case=case):
                    config = prepare_unity_scene.UnityScenePrepareConfig(
                        unity_editor_path=unity,
                        project_path=project,
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                        manual_pose_host=case["host"],
                        manual_pose_port=case["port"],
                        manual_pose_timeout_s=case["timeout"],
                        log_path=root / "Logs" / "scene.log",
                    )
                    with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, case["message"]):
                        prepare_unity_scene.prepare_scene_command(config)

    def test_scene_prepare_emits_batchmode_scene_builder_command(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            (root / "Logs").mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=root / "Logs" / "scene.log",
            )

            command = prepare_unity_scene.prepare_scene_command(config)

        self.assertEqual(str(unity), command[0])
        self.assertIn("-batchmode", command)
        self.assertIn("-quit", command)
        self.assertIn("-projectPath", command)
        self.assertIn(str(project), command)
        self.assertIn("-executeMethod", command)
        self.assertIn("HoloLensSceneBuilder.CreateRegistrationScene", command)
        self.assertIn("--scene-path", command)
        self.assertIn("Assets/Scenes/MarkerlessHeadRegistration.unity", command)
        self.assertIn("--head-model-asset", command)
        self.assertIn("Assets/HeadModels/SubjectHead.obj", command)
        self.assertIn("--manual-pose-host", command)
        self.assertIn("192.168.1.10", command)
        self.assertIn("--manual-pose-port", command)
        self.assertIn("38110", command)
        self.assertIn("--manual-pose-timeout-s", command)
        self.assertIn("0.5", command)

    def test_run_prepare_scene_requires_generated_scene_and_log_artifacts(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            logs = root / "Logs"
            logs.mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=logs / "scene.log",
            )

            with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, "generated Unity scene asset"):
                prepare_unity_scene.run_prepare_scene(config, process_runner=ReturningProcess())

    def test_run_prepare_scene_requires_generated_scene_log_when_scene_exists(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            logs = root / "Logs"
            logs.mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=logs / "scene.log",
            )

            with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, "generated Unity scene log"):
                prepare_unity_scene.run_prepare_scene(config, process_runner=WritingOnlySceneArtifact())

    def test_run_prepare_scene_rejects_empty_generated_scene_log(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            logs = root / "Logs"
            logs.mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=logs / "scene.log",
            )

            with self.assertRaisesRegex(prepare_unity_scene.UnityScenePrepareError, "non-empty"):
                prepare_unity_scene.run_prepare_scene(config, process_runner=WritingSceneWithEmptyLog())

    def test_run_prepare_scene_returns_only_after_scene_and_log_exist(self) -> None:
        prepare_unity_scene = load_scene_preparer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_minimal_scene_project(root / "UnityClient")
            logs = root / "Logs"
            logs.mkdir()
            config = prepare_unity_scene.UnityScenePrepareConfig(
                unity_editor_path=unity,
                project_path=project,
                scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                head_model_asset_path="Assets/HeadModels/SubjectHead.obj",
                manual_pose_host="192.168.1.10",
                manual_pose_port=38110,
                manual_pose_timeout_s=0.5,
                log_path=logs / "scene.log",
            )

            completed = prepare_unity_scene.run_prepare_scene(config, process_runner=WritingSceneArtifacts())

        self.assertEqual(0, completed.returncode)


def load_scene_preparer():
    if "prepare_unity_scene" in sys.modules:
        return sys.modules["prepare_unity_scene"]

    if not SCENE_PREPARE.exists():
        raise AssertionError(f"Missing scene prepare wrapper: {SCENE_PREPARE}")
    spec = importlib.util.spec_from_file_location("prepare_unity_scene", SCENE_PREPARE)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["prepare_unity_scene"] = module
    spec.loader.exec_module(module)
    return module


def write_minimal_scene_project(project: Path, include_head_asset: bool = True) -> Path:
    (project / "ProjectSettings").mkdir(parents=True, exist_ok=True)
    (project / "Packages").mkdir(parents=True, exist_ok=True)
    (project / "Assets" / "Editor").mkdir(parents=True, exist_ok=True)
    (project / "Assets" / "HeadModels").mkdir(parents=True, exist_ok=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2020.3.46f1\n",
        encoding="utf-8",
    )
    (project / "Packages" / "manifest.json").write_text('{"dependencies": {}}\n', encoding="utf-8")
    (project / "Assets" / "Editor" / "HoloLensSceneBuilder.cs").write_text(
        "public static class HoloLensSceneBuilder {}\n",
        encoding="utf-8",
    )
    if include_head_asset:
        (project / "Assets" / "HeadModels" / "SubjectHead.obj").write_text(
            "o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n",
            encoding="utf-8",
        )
    return project


class ReturningProcess:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        return SimpleNamespace(returncode=0)


class WritingOnlySceneArtifact:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        project = Path(command[command.index("-projectPath") + 1])
        scene_path = project / Path(command[command.index("--scene-path") + 1])
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        return SimpleNamespace(returncode=0)


class WritingSceneWithEmptyLog:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        project = Path(command[command.index("-projectPath") + 1])
        scene_path = project / Path(command[command.index("--scene-path") + 1])
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        log_path = Path(command[command.index("-logFile") + 1])
        log_path.write_text("", encoding="utf-8")
        return SimpleNamespace(returncode=0)


class WritingSceneArtifacts:
    def __call__(self, command: list[str], **kwargs: object) -> object:
        project = Path(command[command.index("-projectPath") + 1])
        scene_path = project / Path(command[command.index("--scene-path") + 1])
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        log_path = Path(command[command.index("-logFile") + 1])
        log_path.write_text("scene generated\n", encoding="utf-8")
        return SimpleNamespace(returncode=0)


if __name__ == "__main__":
    unittest.main()
