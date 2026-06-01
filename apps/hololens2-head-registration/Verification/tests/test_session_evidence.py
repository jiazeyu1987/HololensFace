from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SESSION_EVIDENCE_PATH = ROOT / "RegistrationService" / "session_evidence.py"
REPORT_PATH = ROOT / "Verification" / "session_report.py"
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
INITIAL_POSE_PATH = ROOT / "RegistrationService" / "initial_pose.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


session_evidence = load_module("session_evidence", SESSION_EVIDENCE_PATH)
session_report = load_module("session_report_for_evidence_test", REPORT_PATH)
contracts = load_module("contracts_for_evidence_test", CONTRACTS_PATH)
initial_pose = load_module("initial_pose_for_evidence_test", INITIAL_POSE_PATH)

PNG_1X1_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc`\x00\x00\x00\x02\x00\x01"
    b"\xe2!\xbc3"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)
MP4_FTYP_BYTES = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"


def quality() -> object:
    return contracts.QualityMetrics(
        roi_confidence=0.91,
        valid_depth_points=2200,
        pnp_reprojection_error_px=4.0,
        icp_fitness=0.61,
        icp_inlier_rmse_m=0.012,
        transform_age_ms=120,
        consecutive_pass_frames=4,
    )


def registered_result() -> object:
    q = quality()
    transform = contracts.TransformRecord(
        source_frame="MODEL",
        target_frame="W_PC",
        purpose="CONTROL",
        matrix4x4=[
            [1.0, 0.0, 0.0, 0.02],
            [0.0, 1.0, 0.0, 0.03],
            [0.0, 0.0, 1.0, 0.9],
            [0.0, 0.0, 0.0, 1.0],
        ],
        timestamp_ms=1000,
        quality=q,
    )
    return contracts.RegistrationResult(
        status="Registered",
        transform=transform,
        quality=q,
        failure=None,
    )


def initial_pose_record(mode: str = "PnP") -> object:
    kwargs = {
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
        "marker_points_used": False,
        "operator_id": None,
        "manual_reason": None,
    }
    if mode == "ManualCoarseAlignment":
        kwargs["operator_id"] = "operator-01"
        kwargs["manual_reason"] = "PnP landmarks not reliable in outdoor glare"
    return initial_pose.validate_initial_pose(initial_pose.InitialPoseEvidence(**kwargs))


def failure_state() -> object:
    return contracts.FailureState(
        code="LOW_ROI_CONFIDENCE",
        severity="Warning",
        message="Head ROI confidence was below gate",
        timestamp_ms=1100,
        details={"roi_confidence": 0.41},
    )


def write_recording_manifest(root: Path) -> Path:
    manifest = {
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
            "occlusion": "brief hand occlusion",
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
    for stream in manifest["streams"].values():
        path = root / stream["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[]", encoding="utf-8")
    model_path = root / manifest["head_model"]["path"]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text("ply\n", encoding="utf-8")
    manifest_path = root / "recording_manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


class SessionEvidenceTests(unittest.TestCase):
    def test_session_evidence_writer_creates_reportable_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            recording_path = write_recording_manifest(root)
            screenshot = root / "media" / "overlay.png"
            recording = root / "media" / "session.mp4"
            screenshot.parent.mkdir(parents=True, exist_ok=True)
            screenshot.write_bytes(PNG_1X1_BYTES)
            recording.write_bytes(MP4_FTYP_BYTES)
            writer = session_evidence.SessionEvidenceWriter.start(
                session_dir=root,
                session_id="outdoor-001",
                started_at="2026-05-31T21:10:00+08:00",
                recording_manifest=recording_path,
            )

            writer.append_initial_pose(initial_pose_record())
            writer.append_registration_result(registered_result())
            writer.append_latency(timestamp_ms=1000, capture_to_result_ms=94.5)
            writer.append_failure(failure_state())
            writer.add_media_reference("screenshots", screenshot)
            writer.add_media_reference("recordings", recording)
            session_path = writer.finish("2026-05-31T21:15:00+08:00")

            report = session_report.build_session_report_file(session_path)

        self.assertEqual("outdoor-001", report["session_id"])
        self.assertEqual(1, report["registered_transform_count"])
        self.assertEqual(["LOW_ROI_CONFIDENCE"], report["failure_codes"])
        self.assertEqual(94.5, report["latency"]["capture_to_result_ms_max"])
        self.assertEqual(1, report["initial_pose"]["record_count"])
        self.assertEqual({"PnP": 1}, report["initial_pose"]["mode_counts"])
        self.assertEqual(["media/session.mp4"], report["media"]["recordings"])

    def test_session_evidence_writer_records_manual_coarse_alignment_audit_event(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            recording_path = write_recording_manifest(root)
            screenshot = root / "media" / "overlay.png"
            screenshot.parent.mkdir(parents=True, exist_ok=True)
            screenshot.write_bytes(PNG_1X1_BYTES)
            writer = session_evidence.SessionEvidenceWriter.start(
                session_dir=root,
                session_id="outdoor-001",
                started_at="2026-05-31T21:10:00+08:00",
                recording_manifest=recording_path,
            )

            writer.append_initial_pose(initial_pose_record("ManualCoarseAlignment"))
            writer.append_registration_result(registered_result())
            writer.append_latency(timestamp_ms=1000, capture_to_result_ms=94.5)
            writer.append_failure(failure_state())
            writer.add_media_reference("screenshots", screenshot)
            session_path = writer.finish("2026-05-31T21:15:00+08:00")

            report = session_report.build_session_report_file(session_path)

        self.assertEqual({"ManualCoarseAlignment": 1}, report["initial_pose"]["mode_counts"])
        self.assertEqual(1, report["initial_pose"]["manual_coarse_alignment_count"])
        self.assertEqual(
            [
                {
                    "timestamp_ms": 990,
                    "operator_id": "operator-01",
                    "manual_reason": "PnP landmarks not reliable in outdoor glare",
                    "marker_points_used": False,
                }
            ],
            report["initial_pose"]["manual_records"],
        )

    def test_session_evidence_writer_rejects_invalid_latency_and_media(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            recording_path = write_recording_manifest(root)
            writer = session_evidence.SessionEvidenceWriter.start(
                session_dir=root,
                session_id="outdoor-001",
                started_at="2026-05-31T21:10:00+08:00",
                recording_manifest=recording_path,
            )

            with self.assertRaisesRegex(session_evidence.SessionEvidenceError, "capture_to_result_ms"):
                writer.append_latency(timestamp_ms=1000, capture_to_result_ms=-1.0)

            with self.assertRaisesRegex(session_evidence.SessionEvidenceError, "media"):
                writer.add_media_reference("screenshots", root / "media" / "missing.png")

            invalid_screenshot = root / "media" / "overlay.png"
            invalid_screenshot.parent.mkdir(exist_ok=True)
            invalid_screenshot.write_bytes(b"png")
            with self.assertRaisesRegex(session_evidence.SessionEvidenceError, "signature"):
                writer.add_media_reference("screenshots", invalid_screenshot)

            invalid_recording = root / "media" / "session.mp4"
            invalid_recording.write_bytes(b"mp4")
            with self.assertRaisesRegex(session_evidence.SessionEvidenceError, "signature"):
                writer.add_media_reference("recordings", invalid_recording)

    def test_session_evidence_writer_rejects_unregistered_result_without_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            recording_path = write_recording_manifest(root)
            writer = session_evidence.SessionEvidenceWriter.start(
                session_dir=root,
                session_id="outdoor-001",
                started_at="2026-05-31T21:10:00+08:00",
                recording_manifest=recording_path,
            )

            with self.assertRaisesRegex(session_evidence.SessionEvidenceError, "registration"):
                writer.append_registration_result(
                    contracts.RegistrationResult(
                        status="Warning",
                        transform=None,
                        quality=quality(),
                        failure=None,
                    )
                )


if __name__ == "__main__":
    unittest.main()
