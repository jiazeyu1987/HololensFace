from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


MODEL_PC_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "model_point_cloud.py"
SPEC = importlib.util.spec_from_file_location("model_point_cloud", MODEL_PC_PATH)
model_point_cloud = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["model_point_cloud"] = model_point_cloud
SPEC.loader.exec_module(model_point_cloud)


def write_metadata(root: Path, asset_path: Path) -> Path:
    path = root / "head.metadata.json"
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


class ModelPointCloudTests(unittest.TestCase):
    def test_obj_vertices_load_as_model_point_cloud(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.obj"
            asset.write_text(
                "\n".join(
                    [
                        "v 0.0 0.0 0.0",
                        "v 0.1 0.0 0.0",
                        "v 0.0 0.2 0.0",
                        "f 1 2 3",
                    ]
                ),
                encoding="utf-8",
            )
            metadata = write_metadata(root, asset)

            result = model_point_cloud.load_model_point_cloud(
                asset_path=asset,
                metadata_path=metadata,
                min_vertices=3,
            )

        self.assertEqual("MODEL", result.coordinate_frame)
        self.assertEqual(3, result.metrics["vertex_count"])
        self.assertEqual([0.0, 0.0, 0.0], result.metrics["bounds_m"]["min"])
        self.assertEqual([0.1, 0.2, 0.0], result.metrics["bounds_m"]["max"])

    def test_ascii_ply_vertices_load_as_model_point_cloud(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.ply"
            asset.write_text(
                "\n".join(
                    [
                        "ply",
                        "format ascii 1.0",
                        "element vertex 3",
                        "property float x",
                        "property float y",
                        "property float z",
                        "end_header",
                        "0.0 0.0 0.0",
                        "0.1 0.0 0.0",
                        "0.0 0.2 0.0",
                    ]
                ),
                encoding="utf-8",
            )
            metadata = write_metadata(root, asset)

            result = model_point_cloud.load_model_point_cloud(
                asset_path=asset,
                metadata_path=metadata,
                min_vertices=3,
            )

        self.assertEqual(3, result.metrics["vertex_count"])
        self.assertEqual([0.0, 0.0, 0.0], result.points[0])

    def test_ascii_stl_vertices_load_as_model_point_cloud(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.stl"
            asset.write_text(
                "\n".join(
                    [
                        "solid head",
                        "facet normal 0 0 1",
                        "outer loop",
                        "vertex 0.0 0.0 0.0",
                        "vertex 0.1 0.0 0.0",
                        "vertex 0.0 0.2 0.0",
                        "endloop",
                        "endfacet",
                        "endsolid head",
                    ]
                ),
                encoding="utf-8",
            )
            metadata = write_metadata(root, asset)

            result = model_point_cloud.load_model_point_cloud(
                asset_path=asset,
                metadata_path=metadata,
                min_vertices=3,
            )

        self.assertEqual(3, result.metrics["vertex_count"])
        self.assertEqual("STL_ASCII", result.metrics["loader"])

    def test_model_point_cloud_rejects_invalid_metadata_and_low_vertex_count(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.obj"
            asset.write_text("v 0.0 0.0 0.0\n", encoding="utf-8")
            metadata = write_metadata(root, asset)

            with self.assertRaisesRegex(model_point_cloud.ModelPointCloudError, "vertex"):
                model_point_cloud.load_model_point_cloud(
                    asset_path=asset,
                    metadata_path=metadata,
                    min_vertices=3,
                )

            bad_metadata = root / "bad.metadata.json"
            bad_metadata.write_text(
                json.dumps(
                    {
                        "asset_path": str(asset),
                        "unit": "mm",
                        "orientation": "RAS",
                        "coordinate_frame": "MODEL",
                        "scale_to_m": 1.0,
                        "source": "subject scan",
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(model_point_cloud.ModelPointCloudError, "metadata"):
                model_point_cloud.load_model_point_cloud(
                    asset_path=asset,
                    metadata_path=bad_metadata,
                    min_vertices=1,
                )

            for value in (True, False):
                with self.subTest(min_vertices=value):
                    with self.assertRaisesRegex(model_point_cloud.ModelPointCloudError, "min_vertices"):
                        model_point_cloud.load_model_point_cloud(
                            asset_path=asset,
                            metadata_path=metadata,
                            min_vertices=value,
                        )

    def test_model_point_cloud_rejects_nonfinite_vertices(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.obj"
            asset.write_text(
                "\n".join(
                    [
                        "v 0.0 0.0 0.0",
                        "v nan 0.0 0.0",
                        "v 0.0 0.2 0.0",
                    ]
                ),
                encoding="utf-8",
            )
            metadata = write_metadata(root, asset)

            with self.assertRaisesRegex(model_point_cloud.ModelPointCloudError, "finite"):
                model_point_cloud.load_model_point_cloud(
                    asset_path=asset,
                    metadata_path=metadata,
                    min_vertices=3,
                )

    def test_model_point_cloud_rejects_non_ascii_ply_format(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            asset = root / "head.ply"
            asset.write_text(
                "\n".join(
                    [
                        "ply",
                        "format binary_little_endian 1.0",
                        "element vertex 3",
                        "property float x",
                        "property float y",
                        "property float z",
                        "end_header",
                        "0.0 0.0 0.0",
                        "0.1 0.0 0.0",
                        "0.0 0.2 0.0",
                    ]
                ),
                encoding="utf-8",
            )
            metadata = write_metadata(root, asset)

            with self.assertRaisesRegex(model_point_cloud.ModelPointCloudError, "ascii"):
                model_point_cloud.load_model_point_cloud(
                    asset_path=asset,
                    metadata_path=metadata,
                    min_vertices=3,
                )


if __name__ == "__main__":
    unittest.main()
