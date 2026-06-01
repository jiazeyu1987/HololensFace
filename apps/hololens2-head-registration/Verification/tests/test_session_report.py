from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


REPORT_PATH = Path(__file__).resolve().parents[1] / "session_report.py"
SPEC = importlib.util.spec_from_file_location("session_report", REPORT_PATH)
session_report = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["session_report"] = session_report
SPEC.loader.exec_module(session_report)

PNG_1X1_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc`\x00\x00\x00\x02\x00\x01"
    b"\xe2!\xbc3"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)
MP4_FTYP_BYTES = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"


def quality_metrics() -> dict:
    return {
        "roi_confidence": 0.92,
        "valid_depth_points": 2400,
        "pnp_reprojection_error_px": 4.2,
        "icp_fitness": 0.61,
        "icp_inlier_rmse_m": 0.012,
        "transform_age_ms": 120,
        "consecutive_pass_frames": 4,
    }


def registered_result() -> dict:
    quality = quality_metrics()
    return {
        "status": "Registered",
        "transform": {
            "source_frame": "MODEL",
            "target_frame": "W_PC",
            "purpose": "CONTROL",
            "matrix4x4": [
                [1.0, 0.0, 0.0, 0.02],
                [0.0, 1.0, 0.0, 0.03],
                [0.0, 0.0, 1.0, 0.9],
                [0.0, 0.0, 0.0, 1.0],
            ],
            "timestamp_ms": 1000,
            "quality": quality,
        },
        "quality": quality,
        "failure": None,
    }


def initial_pose_record(mode: str = "PnP") -> dict:
    record = {
        "status": "InitialPoseAccepted",
        "mode": mode,
        "source_frame": "MODEL",
        "target_frame": "W_PC",
        "matrix4x4": [
            [1.0, 0.0, 0.0, 0.02],
            [0.0, 1.0, 0.0, 0.03],
            [0.0, 0.0, 1.0, 0.9],
            [0.0, 0.0, 0.0, 1.0],
        ],
        "timestamp_ms": 990,
        "landmark_count": 8 if mode == "PnP" else 0,
        "reprojection_error_px": 4.0 if mode == "PnP" else None,
        "operator_id": None,
        "manual_reason": None,
        "marker_points_used": False,
    }
    if mode == "ManualCoarseAlignment":
        record["operator_id"] = "operator-01"
        record["manual_reason"] = "PnP landmarks not reliable in outdoor glare"
    return record


def failure_event() -> dict:
    return {
        "code": "LOW_ROI_CONFIDENCE",
        "severity": "Warning",
        "message": "Head ROI confidence was below gate",
        "timestamp_ms": 1100,
        "details": {"roi_confidence": 0.41},
    }


def recording_manifest() -> dict:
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
            "location_type": "semi-outdoor",
            "distance_m": 1.1,
            "illumination": "open shade daylight",
            "occlusion": "fault injection with brief hand occlusion",
            "subject_posture": "standing",
        },
        "streams": {
            "rgb": {"path": "recording/rgb/index.json", "frame_count": 180},
            "depth": {"path": "recording/depth/index.json", "frame_count": 180, "unit": "m"},
            "pose": {"path": "recording/pose/index.json", "frame_count": 180},
        },
        "head_model": {
            "path": "models/subject_head.ply",
            "unit": "m",
            "orientation": "RAS",
        },
        "evidence": {
            "operator": "research-tech",
            "recorded_at": "2026-05-31T21:10:00+08:00",
        },
    }


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def write_recording_files(root: Path, manifest: dict) -> None:
    for stream in manifest["streams"].values():
        stream_path = root / stream["path"]
        stream_path.parent.mkdir(parents=True, exist_ok=True)
        stream_path.write_text("[]", encoding="utf-8")
    model_path = root / manifest["head_model"]["path"]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text("ply\n", encoding="utf-8")


def write_field_session(root: Path) -> Path:
    manifest = recording_manifest()
    write_recording_files(root, manifest)
    recording_path = root / "recording_manifest.json"
    recording_path.write_text(json.dumps(manifest), encoding="utf-8")
    write_jsonl(root / "logs" / "initial_pose.jsonl", [initial_pose_record()])
    write_jsonl(root / "logs" / "transforms.jsonl", [registered_result()])
    write_jsonl(root / "logs" / "latency.jsonl", [{"timestamp_ms": 1000, "capture_to_result_ms": 94.5}])
    write_jsonl(root / "logs" / "failures.jsonl", [failure_event()])
    screenshot = root / "media" / "overlay.png"
    recording = root / "media" / "session.mp4"
    screenshot.parent.mkdir(parents=True, exist_ok=True)
    screenshot.write_bytes(PNG_1X1_BYTES)
    recording.write_bytes(MP4_FTYP_BYTES)
    session = {
        "session_id": "outdoor-001",
        "started_at": "2026-05-31T21:10:00+08:00",
        "ended_at": "2026-05-31T21:15:00+08:00",
        "recording_manifest": "recording_manifest.json",
        "initial_pose_log": "logs/initial_pose.jsonl",
        "transform_log": "logs/transforms.jsonl",
        "latency_log": "logs/latency.jsonl",
        "failure_log": "logs/failures.jsonl",
        "media": {"screenshots": ["media/overlay.png"], "recordings": ["media/session.mp4"]},
    }
    session_path = root / "session.json"
    session_path.write_text(json.dumps(session), encoding="utf-8")
    return session_path


class SessionReportTests(unittest.TestCase):
    def test_session_report_exports_registered_quality_latency_failures_and_media(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            output_path = root / "report.json"

            report = session_report.write_session_report_file(session_path, output_path)

            self.assertEqual("outdoor-001", report["session_id"])
            self.assertEqual(1, report["registered_transform_count"])
            self.assertEqual(1, report["failure_event_count"])
            self.assertEqual(94.5, report["latency"]["capture_to_result_ms_max"])
            self.assertEqual(0.61, report["quality"]["min_icp_fitness"])
            self.assertEqual(120, report["quality"]["max_transform_age_ms"])
            self.assertEqual(4, report["quality"]["min_consecutive_pass_frames"])
            self.assertEqual(4.2, report["errors"]["max_pnp_reprojection_error_px"])
            self.assertEqual(0.012, report["errors"]["max_icp_inlier_rmse_m"])
            self.assertEqual(1, report["initial_pose"]["record_count"])
            self.assertEqual({"PnP": 1}, report["initial_pose"]["mode_counts"])
            self.assertEqual(["LOW_ROI_CONFIDENCE"], report["failure_codes"])
            self.assertEqual(["media/overlay.png"], report["media"]["screenshots"])
            self.assertEqual(["media/session.mp4"], report["media"]["recordings"])
            self.assertTrue(output_path.exists())

    def test_session_report_requires_recording_manifest_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = root / "session.json"
            session_path.write_text(
                json.dumps(
                    {
                        "session_id": "outdoor-001",
                        "started_at": "2026-05-31T21:10:00+08:00",
                        "ended_at": "2026-05-31T21:15:00+08:00",
                        "recording_manifest": "recording_manifest.json",
                        "initial_pose_log": "logs/initial_pose.jsonl",
                        "transform_log": "logs/transforms.jsonl",
                        "latency_log": "logs/latency.jsonl",
                        "failure_log": "logs/failures.jsonl",
                        "media": {"screenshots": ["media/overlay.png"], "recordings": []},
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(session_report.SessionReportError, "recording_manifest file is missing"):
                session_report.build_session_report_file(session_path)

    def test_session_report_requires_transform_latency_failure_and_media_files(self) -> None:
        cases = (
            ("initial_pose_log", "logs/initial_pose.jsonl", "initial_pose_log file is missing"),
            ("transform_log", "logs/transforms.jsonl", "transform_log file is missing"),
            ("latency_log", "logs/latency.jsonl", "latency_log file is missing"),
            ("failure_log", "logs/failures.jsonl", "failure_log file is missing"),
            ("screenshot", "media/overlay.png", r"media\.screenshots file is missing"),
        )
        for case_name, missing_path, expected_error in cases:
            with self.subTest(case_name=case_name):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    session_path = write_field_session(root)
                    (root / missing_path).unlink()

                    with self.assertRaisesRegex(session_report.SessionReportError, expected_error):
                        session_report.build_session_report_file(session_path)

    def test_session_report_rejects_invalid_media_file_signature(self) -> None:
        cases = (
            ("screenshot", "media/overlay.png", b"png", r"media\.screenshots.*signature"),
            ("recording", "media/session.mp4", b"mp4", r"media\.recordings.*signature"),
        )
        for case_name, media_path, content, expected_error in cases:
            with self.subTest(case_name=case_name):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    session_path = write_field_session(root)
                    (root / media_path).write_bytes(content)

                    with self.assertRaisesRegex(session_report.SessionReportError, expected_error):
                        session_report.build_session_report_file(session_path)

    def test_session_report_rejects_absent_registered_transform(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            warning_result = {
                "status": "Warning",
                "transform": None,
                "quality": quality_metrics(),
                "failure": failure_event(),
            }
            write_jsonl(root / "logs" / "transforms.jsonl", [warning_result])

            with self.assertRaisesRegex(session_report.SessionReportError, "registered transform evidence is required"):
                session_report.build_session_report_file(session_path)

    def test_session_report_rejects_absent_initial_pose_audit_event(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            write_jsonl(root / "logs" / "initial_pose.jsonl", [])

            with self.assertRaisesRegex(session_report.SessionReportError, "initial pose evidence is required"):
                session_report.build_session_report_file(session_path)

    def test_session_report_rejects_absent_failure_events(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            write_jsonl(root / "logs" / "failures.jsonl", [])

            with self.assertRaisesRegex(session_report.SessionReportError, "failure event evidence is required"):
                session_report.build_session_report_file(session_path)

    def test_session_report_rejects_invalid_latency(self) -> None:
        cases = (
            (
                {"timestamp_ms": 1000, "capture_to_result_ms": -1},
                "capture_to_result_ms must be non-negative",
            ),
            (
                {"timestamp_ms": True, "capture_to_result_ms": 94.5},
                "timestamp_ms must be non-negative",
            ),
            (
                {"timestamp_ms": 1000, "capture_to_result_ms": False},
                "capture_to_result_ms must be non-negative",
            ),
        )
        for row, expected_error in cases:
            with self.subTest(row=row):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    session_path = write_field_session(root)
                    write_jsonl(root / "logs" / "latency.jsonl", [row])

                    with self.assertRaisesRegex(session_report.SessionReportError, expected_error):
                        session_report.build_session_report_file(session_path)

    def test_session_report_exports_manual_initial_pose_audit_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            write_jsonl(root / "logs" / "initial_pose.jsonl", [initial_pose_record("ManualCoarseAlignment")])
            session = json.loads(session_path.read_text(encoding="utf-8"))
            session["initial_pose_log"] = "logs/initial_pose.jsonl"
            session_path.write_text(json.dumps(session), encoding="utf-8")

            report = session_report.build_session_report_file(session_path)

        self.assertEqual(1, report["initial_pose"]["manual_coarse_alignment_count"])
        self.assertEqual("operator-01", report["initial_pose"]["manual_records"][0]["operator_id"])
        self.assertIs(False, report["initial_pose"]["manual_records"][0]["marker_points_used"])

    def test_session_report_rejects_manual_initial_pose_without_explicit_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            session_path = write_field_session(root)
            invalid_manual = initial_pose_record("ManualCoarseAlignment")
            invalid_manual["operator_id"] = None
            invalid_manual["manual_reason"] = None
            write_jsonl(root / "logs" / "initial_pose.jsonl", [invalid_manual])

            with self.assertRaisesRegex(session_report.SessionReportError, "ManualCoarseAlignment"):
                session_report.build_session_report_file(session_path)


if __name__ == "__main__":
    unittest.main()
