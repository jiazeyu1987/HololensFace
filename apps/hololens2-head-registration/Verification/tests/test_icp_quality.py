from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path


ICP_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "icp_quality.py"
SPEC = importlib.util.spec_from_file_location("icp_quality", ICP_PATH)
icp_quality = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["icp_quality"] = icp_quality
SPEC.loader.exec_module(icp_quality)


def matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.015],
        [0.0, 1.0, 0.0, 0.025],
        [0.0, 0.0, 1.0, 0.85],
        [0.0, 0.0, 0.0, 1.0],
    ]


def valid_evidence(**overrides: object) -> object:
    values = {
        "source_frame": "MODEL",
        "target_frame": "W_PC",
        "matrix4x4": matrix(),
        "timestamp_ms": 1200,
        "roi_confidence": 0.9,
        "valid_depth_points": 1800,
        "pnp_reprojection_error_px": 4.0,
        "fitness": 0.62,
        "inlier_rmse_m": 0.014,
        "elapsed_ms": 12.5,
        "iteration_count": 18,
        "transform_age_ms": 120,
        "consecutive_pass_frames": 3,
        "initial_pose_mode": "PnP",
        "marker_points_used": False,
    }
    values.update(overrides)
    return icp_quality.IcpResultEvidence(**values)


class IcpQualityTests(unittest.TestCase):
    def test_valid_icp_evidence_returns_registered_control_transform(self) -> None:
        record = icp_quality.validate_icp_result(valid_evidence())

        self.assertEqual("IcpAccepted", record.status)
        self.assertEqual("MODEL", record.transform.source_frame)
        self.assertEqual("W_PC", record.transform.target_frame)
        self.assertEqual("CONTROL", record.transform.purpose)
        self.assertEqual("Registered", record.registration_result.status)
        self.assertEqual(0.62, record.metrics["fitness"])
        self.assertEqual(0.014, record.metrics["inlier_rmse_m"])
        self.assertEqual(12.5, record.metrics["elapsed_ms"])
        self.assertEqual(18, record.metrics["iteration_count"])

    def test_icp_evidence_rejects_low_quality_thresholds(self) -> None:
        cases = (
            ("roi_confidence", 0.74, "ROI confidence"),
            ("valid_depth_points", 1499, "depth points"),
            ("pnp_reprojection_error_px", 8.1, "PnP"),
            ("fitness", 0.44, "ICP fitness"),
            ("inlier_rmse_m", 0.021, "ICP RMSE"),
            ("transform_age_ms", 301, "quality gate"),
            ("consecutive_pass_frames", 2, "quality gate"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                with self.assertRaisesRegex(icp_quality.IcpQualityError, message):
                    icp_quality.validate_icp_result(valid_evidence(**{field: value}))

    def test_icp_evidence_rejects_invalid_runtime_metrics(self) -> None:
        cases = (
            ("elapsed_ms", 0.0, "elapsed_ms"),
            ("elapsed_ms", math.inf, "elapsed_ms"),
            ("iteration_count", 0, "iteration_count"),
            ("timestamp_ms", -1, "timestamp_ms"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                with self.assertRaisesRegex(icp_quality.IcpQualityError, message):
                    icp_quality.validate_icp_result(valid_evidence(**{field: value}))

    def test_icp_evidence_rejects_boolean_numeric_fields(self) -> None:
        cases = (
            ("roi_confidence", True, "ROI confidence"),
            ("valid_depth_points", True, "valid depth points"),
            ("pnp_reprojection_error_px", False, "PnP"),
            ("fitness", True, "ICP fitness"),
            ("inlier_rmse_m", False, "ICP RMSE"),
            ("elapsed_ms", True, "elapsed_ms"),
            ("iteration_count", True, "iteration_count"),
            ("transform_age_ms", False, "transform_age_ms"),
            ("consecutive_pass_frames", True, "consecutive_pass_frames"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                with self.assertRaisesRegex(icp_quality.IcpQualityError, message):
                    icp_quality.validate_icp_result(valid_evidence(**{field: value}))

    def test_icp_evidence_rejects_marker_points_and_unknown_initial_pose_mode(self) -> None:
        cases = (
            ("marker_points_used", True, "marker points"),
            ("marker_points_used", None, "marker_points_used"),
            ("initial_pose_mode", "Manual", "initial_pose_mode"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                with self.assertRaisesRegex(icp_quality.IcpQualityError, message):
                    icp_quality.validate_icp_result(valid_evidence(**{field: value}))

    def test_icp_evidence_rejects_bad_frames_and_nonfinite_transform(self) -> None:
        bad_matrix = matrix()
        bad_matrix[0][0] = math.nan
        cases = (
            ("source_frame", "OBSERVED_HEAD", "source_frame"),
            ("target_frame", "W_HL", "target_frame"),
            ("matrix4x4", bad_matrix, "matrix"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                with self.assertRaisesRegex(icp_quality.IcpQualityError, message):
                    icp_quality.validate_icp_result(valid_evidence(**{field: value}))


if __name__ == "__main__":
    unittest.main()
