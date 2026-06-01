from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UNITY_IMPORT = ROOT / "Verification" / "import_unity_head_model.py"
HEAD_MODEL = ROOT / "RegistrationService" / "head_model_asset.py"


class UnityHeadModelImportTests(unittest.TestCase):
    def test_imports_valid_meter_obj_and_rewrites_metadata_for_unity_asset(self) -> None:
        importer = load_importer()
        head_model_asset = load_head_model_asset()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")

            record = importer.import_unity_head_model(
                importer.UnityHeadModelImportConfig(
                    source_asset_path=source_model,
                    source_metadata_path=source_metadata,
                    unity_project_path=project,
                    unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                )
            )

            imported_model = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            imported_metadata = project / "Assets" / "HeadModels" / "SubjectHead.metadata.json"
            self.assertEqual("Assets/HeadModels/SubjectHead.obj", record.unity_asset_path)
            self.assertEqual(str(imported_model.resolve()), record.imported_asset_path)
            self.assertTrue(imported_model.exists())
            self.assertTrue(imported_metadata.exists())

            copied_metadata = json.loads(imported_metadata.read_text(encoding="utf-8"))
            self.assertEqual(str(imported_model.resolve()), copied_metadata["asset_path"])
            self.assertEqual(str(source_model.resolve()), copied_metadata["source_asset_path"])
            self.assertEqual(str(source_metadata.resolve()), copied_metadata["source_metadata_path"])
            self.assertEqual("m", copied_metadata["unit"])
            head_model_asset.validate_head_model_asset(
                asset_path=imported_model,
                metadata_path=imported_metadata,
            )

    def test_rejects_non_obj_source_for_unity_display_asset(self) -> None:
        importer = load_importer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_model = write_ply(root / "subject_head.ply")
            source_metadata = write_metadata(root / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")

            with self.assertRaisesRegex(importer.UnityHeadModelImportError, "Unity display head model"):
                importer.import_unity_head_model(
                    importer.UnityHeadModelImportConfig(
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                    )
                )

    def test_rejects_unity_asset_path_outside_assets_or_wrong_suffix(self) -> None:
        importer = load_importer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_model = write_obj(root / "subject_head.obj")
            source_metadata = write_metadata(root / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")

            cases = (
                ("../SubjectHead.obj", "inside Assets"),
                ("Assets/HeadModels/SubjectHead.ply", ".obj"),
                ("Assets\\HeadModels\\SubjectHead.obj", "inside Assets"),
                ("Assets/HeadModels/Head:Bad.obj", "unsafe"),
                ("Assets/HeadModels/Head.obj:stream.obj", "unsafe"),
            )
            for unity_path, message in cases:
                with self.subTest(unity_path=unity_path):
                    with self.assertRaisesRegex(importer.UnityHeadModelImportError, message):
                        importer.import_unity_head_model(
                            importer.UnityHeadModelImportConfig(
                                source_asset_path=source_model,
                                source_metadata_path=source_metadata,
                                unity_project_path=project,
                                unity_asset_path=unity_path,
                            )
                        )

    def test_rejects_unsafe_unity_asset_path_before_source_asset_lookup(self) -> None:
        importer = load_importer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = write_unity_project(root / "UnityClient")

            with self.assertRaisesRegex(importer.UnityHeadModelImportError, "unsafe"):
                importer.import_unity_head_model(
                    importer.UnityHeadModelImportConfig(
                        source_asset_path=root / "missing.obj",
                        source_metadata_path=root / "missing.metadata.json",
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/Head:Bad.obj",
                    )
                )

    def test_rejects_existing_imported_asset_or_metadata(self) -> None:
        importer = load_importer()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_model = write_obj(root / "source" / "subject_head.obj")
            source_metadata = write_metadata(root / "source" / "subject_head.metadata.json", source_model)
            project = write_unity_project(root / "UnityClient")
            target = project / "Assets" / "HeadModels" / "SubjectHead.obj"
            target.parent.mkdir(parents=True)
            target.write_text("existing", encoding="utf-8")

            with self.assertRaisesRegex(importer.UnityHeadModelImportError, "already exists"):
                importer.import_unity_head_model(
                    importer.UnityHeadModelImportConfig(
                        source_asset_path=source_model,
                        source_metadata_path=source_metadata,
                        unity_project_path=project,
                        unity_asset_path="Assets/HeadModels/SubjectHead.obj",
                    )
                )


def load_importer():
    if "import_unity_head_model" in sys.modules:
        return sys.modules["import_unity_head_model"]
    if not UNITY_IMPORT.exists():
        raise AssertionError(f"Missing Unity head model importer: {UNITY_IMPORT}")
    spec = importlib.util.spec_from_file_location("import_unity_head_model", UNITY_IMPORT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["import_unity_head_model"] = module
    spec.loader.exec_module(module)
    return module


def load_head_model_asset():
    if "head_model_asset_for_unity_import_test" in sys.modules:
        return sys.modules["head_model_asset_for_unity_import_test"]
    spec = importlib.util.spec_from_file_location("head_model_asset_for_unity_import_test", HEAD_MODEL)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["head_model_asset_for_unity_import_test"] = module
    spec.loader.exec_module(module)
    return module


def write_unity_project(project: Path) -> Path:
    (project / "ProjectSettings").mkdir(parents=True)
    (project / "Packages").mkdir()
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2020.3.46f1\n",
        encoding="utf-8",
    )
    (project / "Packages" / "manifest.json").write_text('{"dependencies": {}}\n', encoding="utf-8")
    return project


def write_obj(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
    return path


def write_ply(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("ply\n", encoding="utf-8")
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
