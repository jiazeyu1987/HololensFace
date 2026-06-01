from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


HEAD_MODEL_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "head_model_asset.py"
SPEC = importlib.util.spec_from_file_location("head_model_asset", HEAD_MODEL_PATH)
head_model_asset = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["head_model_asset"] = head_model_asset
SPEC.loader.exec_module(head_model_asset)


def write_asset(root: Path, name: str = "subject_head.ply") -> Path:
    path = root / name
    path.write_text("ply\n", encoding="utf-8")
    return path


def write_metadata(root: Path, asset_path: Path, **overrides: object) -> Path:
    metadata = {
        "asset_path": str(asset_path),
        "unit": "m",
        "orientation": "RAS",
        "coordinate_frame": "MODEL",
        "scale_to_m": 1.0,
        "source": "subject scan",
    }
    metadata.update(overrides)
    path = root / "subject_head.metadata.json"
    path.write_text(json.dumps(metadata), encoding="utf-8")
    return path


class HeadModelAssetTests(unittest.TestCase):
    def test_valid_head_model_asset_metadata_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset_path = write_asset(root)
            metadata_path = write_metadata(root, asset_path)

            record = head_model_asset.validate_head_model_asset(
                asset_path=asset_path,
                metadata_path=metadata_path,
            )

        self.assertEqual("HeadModelAssetAccepted", record.status)
        self.assertEqual("m", record.unit)
        self.assertEqual("RAS", record.orientation)
        self.assertEqual("MODEL", record.coordinate_frame)
        self.assertEqual(1.0, record.scale_to_m)

    def test_head_model_asset_rejects_missing_files_and_bad_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset_path = write_asset(root)
            metadata_path = write_metadata(root, asset_path)

            cases = (
                {"asset_path": root / "missing.ply", "metadata_path": metadata_path, "message": "asset"},
                {"asset_path": asset_path, "metadata_path": root / "missing.json", "message": "metadata"},
                {"asset_path": write_asset(root, "subject_head.txt"), "metadata_path": metadata_path, "message": "suffix"},
            )
            for case in cases:
                message = str(case.pop("message"))
                with self.subTest(message=message):
                    with self.assertRaisesRegex(head_model_asset.HeadModelAssetError, message):
                        head_model_asset.validate_head_model_asset(**case)

    def test_head_model_asset_rejects_missing_or_invalid_metadata_fields(self) -> None:
        invalid_cases = (
            {"unit": "mm", "message": "unit"},
            {"orientation": "UNKNOWN", "message": "orientation"},
            {"coordinate_frame": "W_PC", "message": "coordinate_frame"},
            {"scale_to_m": 0.001, "message": "scale_to_m"},
            {"scale_to_m": True, "message": "scale_to_m"},
            {"source": "", "message": "source"},
        )
        for overrides in invalid_cases:
            with tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                asset_path = write_asset(root)
                message = str(overrides.pop("message"))
                metadata_path = write_metadata(root, asset_path, **overrides)
                with self.subTest(message=message):
                    with self.assertRaisesRegex(head_model_asset.HeadModelAssetError, message):
                        head_model_asset.validate_head_model_asset(
                            asset_path=asset_path,
                            metadata_path=metadata_path,
                        )

    def test_head_model_asset_rejects_metadata_path_mismatch_and_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset_path = write_asset(root)
            metadata_path = write_metadata(root, root / "other_head.ply")

            with self.assertRaisesRegex(head_model_asset.HeadModelAssetError, "asset_path"):
                head_model_asset.validate_head_model_asset(
                    asset_path=asset_path,
                    metadata_path=metadata_path,
                )

            bad_metadata = root / "bad.metadata.json"
            bad_metadata.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(head_model_asset.HeadModelAssetError, "JSON"):
                head_model_asset.validate_head_model_asset(
                    asset_path=asset_path,
                    metadata_path=bad_metadata,
                )


if __name__ == "__main__":
    unittest.main()
