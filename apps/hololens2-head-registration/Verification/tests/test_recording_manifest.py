from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


MANIFEST_PATH = Path(__file__).resolve().parents[1] / "recording_manifest.py"
SPEC = importlib.util.spec_from_file_location("recording_manifest", MANIFEST_PATH)
recording_manifest = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["recording_manifest"] = recording_manifest
SPEC.loader.exec_module(recording_manifest)


def valid_manifest() -> dict:
    return {
        "session_id": "outdoor-001",
        "capture_type": "real_hololens2",
        "markerless": True,
        "uses_marker_points": False,
        "device": {
            "model": "HoloLens 2",
            "research_mode": True,
            "developer_mode": True,
            "depth_modes": ["AHAT"],
        },
        "environment": {
            "location_type": "outdoor",
            "distance_m": 1.0,
            "illumination": "overcast daylight",
            "occlusion": "none",
            "subject_posture": "standing",
        },
        "streams": {
            "rgb": {"path": "rgb/index.json", "frame_count": 120},
            "depth": {"path": "depth/index.json", "frame_count": 120, "unit": "m"},
            "pose": {"path": "pose/index.json", "frame_count": 120},
        },
        "head_model": {
            "path": "models/subject_head.ply",
            "unit": "m",
            "orientation": "RAS",
        },
        "evidence": {
            "operator": "research-tech",
            "recorded_at": "2026-05-31T20:00:00+08:00",
        },
    }


def write_manifest_files(root: Path, manifest: dict) -> None:
    for stream in manifest["streams"].values():
        stream_path = root / stream["path"]
        stream_path.parent.mkdir(parents=True, exist_ok=True)
        stream_path.write_text("[]", encoding="utf-8")
    model_path = root / manifest["head_model"]["path"]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text("ply\n", encoding="utf-8")


class RecordingManifestTests(unittest.TestCase):
    def test_valid_real_markerless_manifest_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            manifest = valid_manifest()
            write_manifest_files(root, manifest)
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")

            report = recording_manifest.validate_manifest_file(path)

        self.assertTrue(report["ok"], report)
        self.assertEqual([], report["errors"])

    def test_manifest_file_requires_backing_streams_and_head_model(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            path = root / "manifest.json"
            path.write_text(json.dumps(valid_manifest()), encoding="utf-8")

            report = recording_manifest.validate_manifest_file(path)

        self.assertFalse(report["ok"])
        self.assertIn("streams.rgb.path file is missing: rgb/index.json", report["errors"])
        self.assertIn("streams.depth.path file is missing: depth/index.json", report["errors"])
        self.assertIn("streams.pose.path file is missing: pose/index.json", report["errors"])
        self.assertIn("head_model.path file is missing: models/subject_head.ply", report["errors"])

    def test_synthetic_or_marker_based_manifest_fails(self) -> None:
        manifest = valid_manifest()
        manifest["capture_type"] = "synthetic"
        manifest["uses_marker_points"] = True
        manifest["markerless"] = False

        report = recording_manifest.validate_manifest(manifest)

        self.assertFalse(report["ok"])
        self.assertIn("capture_type must be real_hololens2", report["errors"])
        self.assertIn("markerless must be true", report["errors"])
        self.assertIn("uses_marker_points must be false", report["errors"])

    def test_manifest_requires_rgb_depth_pose_and_meter_units(self) -> None:
        manifest = valid_manifest()
        del manifest["streams"]["pose"]
        manifest["streams"]["depth"]["unit"] = "mm"

        report = recording_manifest.validate_manifest(manifest)

        self.assertFalse(report["ok"])
        self.assertIn("streams.pose is required", report["errors"])
        self.assertIn("streams.depth.unit must be m", report["errors"])

    def test_manifest_rejects_static_media_as_real_session(self) -> None:
        manifest = valid_manifest()
        manifest["streams"]["rgb"]["path"] = "single_photo.jpg"
        manifest["streams"]["depth"]["frame_count"] = 0

        report = recording_manifest.validate_manifest(manifest)

        self.assertFalse(report["ok"])
        self.assertIn("streams.rgb.path must reference an index or frame sequence", report["errors"])
        self.assertIn("streams.depth.frame_count must be positive", report["errors"])

    def test_manifest_stream_counts_must_cover_expected_frame_count(self) -> None:
        manifest = valid_manifest()
        manifest["streams"]["rgb"]["frame_count"] = 2
        manifest["streams"]["depth"]["frame_count"] = 1

        report = recording_manifest.validate_manifest(
            manifest,
            expected_min_frame_count=3,
        )

        self.assertFalse(report["ok"])
        self.assertIn("streams.rgb.frame_count must be at least expected frame count 3", report["errors"])
        self.assertIn("streams.depth.frame_count must be at least expected frame count 3", report["errors"])

    def test_manifest_depth_mode_must_match_expected_depth_mode(self) -> None:
        manifest = valid_manifest()
        manifest["device"]["depth_modes"] = ["LONG_THROW"]

        report = recording_manifest.validate_manifest(
            manifest,
            expected_depth_mode="AHAT",
        )

        self.assertFalse(report["ok"])
        self.assertIn("device.depth_modes must include expected depth mode AHAT", report["errors"])


if __name__ == "__main__":
    unittest.main()
