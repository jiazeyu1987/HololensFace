from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREPARE_CLIENT = ROOT / "Verification" / "prepare_unity_client.py"


class PrepareUnityClientTests(unittest.TestCase):
    def test_missing_unity_fails_before_importing_head_model(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            target = project / "Assets" / "HeadModels" / "SubjectHead.obj"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "Unity Editor"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=root / "missing" / "Unity.exe",
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=root / "Logs" / "scene.log",
                    ),
                    scene_runner=RecordingSceneRunner(),
                )

            self.assertFalse(target.exists())

    def test_missing_scene_log_parent_fails_before_importing_head_model(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            target = project / "Assets" / "HeadModels" / "SubjectHead.obj"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "log parent"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=root / "MissingLogs" / "scene.log",
                    ),
                    scene_runner=RecordingSceneRunner(),
                )

            self.assertFalse(target.exists())

    def test_unsafe_scene_path_fails_before_importing_head_model(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            target = project / "Assets" / "HeadModels" / "SubjectHead.obj"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "unsafe"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/Bad:Scene.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=RecordingSceneRunner(),
                )

            self.assertFalse(target.exists())

    def test_missing_manual_pose_endpoint_fails_before_importing_head_model(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            target = project / "Assets" / "HeadModels" / "SubjectHead.obj"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "manual pose PC host"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=RecordingSceneRunner(),
                )

            self.assertFalse(target.exists())

    def test_imports_valid_head_model_then_runs_scene_generation_with_imported_asset(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            runner = RecordingSceneRunner()

            record = prepare_unity_client.prepare_unity_client(
                prepare_unity_client.UnityClientPrepareConfig(
                    unity_editor_path=unity,
                    source_asset_path=source_model,
                    source_metadata_path=source_metadata,
                    unity_project_path=project,
                    unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                    scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                    manual_pose_host="192.168.1.10",
                    manual_pose_port=38110,
                    manual_pose_timeout_s=0.5,
                    scene_log_path=logs / "scene.log",
                ),
                scene_runner=runner,
            )

            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"
            self.assertTrue(imported_model.exists())
            self.assertTrue(imported_metadata.exists())
            self.assertEqual("Assets/HeadModels/SubjectHead.obj", record.unity_asset_path)
            self.assertEqual("Assets/Scenes/MarkerlessHeadRegistration.unity", record.scene_asset_path)
            self.assertEqual("Assets/HeadModels/SubjectHead.obj", runner.config.head_model_asset_path)
            self.assertEqual("Assets/Scenes/MarkerlessHeadRegistration.unity", runner.config.scene_asset_path)
            self.assertEqual("192.168.1.10", runner.config.manual_pose_host)
            self.assertEqual(38110, runner.config.manual_pose_port)
            self.assertEqual(0.5, runner.config.manual_pose_timeout_s)

    def test_scene_generation_failure_removes_imported_head_model_files(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "scene generation"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=FailingSceneRunner(),
                )

            self.assertFalse(imported_model.exists())
            self.assertFalse(imported_metadata.exists())

    def test_scene_generation_without_artifacts_removes_imported_head_model_files(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "generated Unity scene asset"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=MissingSceneArtifactRunner(),
                )

            self.assertFalse(imported_model.exists())
            self.assertFalse(imported_metadata.exists())

    def test_scene_generation_without_log_removes_imported_head_model_files(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "generated Unity scene log"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=SceneOnlyRunner(),
                )

            self.assertFalse(imported_model.exists())
            self.assertFalse(imported_metadata.exists())

    def test_scene_generation_with_empty_log_removes_imported_head_model_files(self) -> None:
        prepare_unity_client = load_prepare_client()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            logs = root / "Logs"
            logs.mkdir()
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"

            with self.assertRaisesRegex(prepare_unity_client.UnityClientPrepareError, "non-empty"):
                prepare_unity_client.prepare_unity_client(
                    prepare_unity_client.UnityClientPrepareConfig(
                        unity_editor_path=unity,
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                        scene_asset_path="Assets/Scenes/MarkerlessHeadRegistration.unity",
                        manual_pose_host="192.168.1.10",
                        manual_pose_port=38110,
                        manual_pose_timeout_s=0.5,
                        scene_log_path=logs / "scene.log",
                    ),
                    scene_runner=SceneWithEmptyLogRunner(),
                )

            self.assertFalse(imported_model.exists())
            self.assertFalse(imported_metadata.exists())


class RecordingSceneRunner:
    def __init__(self) -> None:
        self.config = None

    def __call__(self, config):
        self.config = config
        scene_path = config.project_path / Path(config.scene_asset_path)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        config.log_path.write_text("scene generated\n", encoding="utf-8")
        return object()


class FailingSceneRunner:
    def __call__(self, config):
        raise RuntimeError("scene generation failed")


class MissingSceneArtifactRunner:
    def __call__(self, config):
        return object()


class SceneOnlyRunner:
    def __call__(self, config):
        scene_path = config.project_path / Path(config.scene_asset_path)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        return object()


class SceneWithEmptyLogRunner:
    def __call__(self, config):
        scene_path = config.project_path / Path(config.scene_asset_path)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        config.log_path.write_text("", encoding="utf-8")
        return object()


def load_prepare_client():
    if "prepare_unity_client" in sys.modules:
        return sys.modules["prepare_unity_client"]
    if not PREPARE_CLIENT.exists():
        raise AssertionError(f"Missing Unity client prepare orchestrator: {PREPARE_CLIENT}")
    spec = importlib.util.spec_from_file_location("prepare_unity_client", PREPARE_CLIENT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["prepare_unity_client"] = module
    spec.loader.exec_module(module)
    return module


def write_unity_project(project: Path) -> Path:
    (project / "ProjectSettings").mkdir(parents=True)
    (project / "Packages").mkdir()
    (project / "Assets" / "Editor").mkdir(parents=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2020.3.46f1\n",
        encoding="utf-8",
    )
    (project / "Packages" / "manifest.json").write_text('{"dependencies": {}}\n', encoding="utf-8")
    (project / "Assets" / "Editor" / "HoloLensSceneBuilder.cs").write_text(
        "public static class HoloLensSceneBuilder {}\n",
        encoding="utf-8",
    )
    return project


def write_obj(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
    return path


def write_metadata(path: Path, asset_path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "asset_path": str(asset_path),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    return path


if __name__ == "__main__":
    unittest.main()
