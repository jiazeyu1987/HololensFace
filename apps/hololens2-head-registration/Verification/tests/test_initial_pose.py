from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


POSE_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "initial_pose.py"
SPEC = importlib.util.spec_from_file_location("initial_pose", POSE_PATH)
initial_pose = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["initial_pose"] = initial_pose
SPEC.loader.exec_module(initial_pose)


def matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.01],
        [0.0, 1.0, 0.0, 0.02],
        [0.0, 0.0, 1.0, 0.9],
        [0.0, 0.0, 0.0, 1.0],
    ]


class InitialPoseTests(unittest.TestCase):
    def test_pnp_pose_evidence_requires_keypoints_error_and_markerless_input(self) -> None:
        pose = initial_pose.InitialPoseEvidence(
            mode="PnP",
            source_frame="MODEL",
            target_frame="W_PC",
            matrix4x4=matrix(),
            timestamp_ms=1000,
            landmark_count=8,
            reprojection_error_px=4.5,
            marker_points_used=False,
        )

        record = initial_pose.validate_initial_pose(pose)

        self.assertEqual("InitialPoseAccepted", record.status)
        self.assertEqual("PnP", record.mode)
        self.assertEqual(4.5, record.reprojection_error_px)

    def test_pnp_pose_rejects_high_error_few_keypoints_and_marker_points(self) -> None:
        for field, value, message in (
            ("reprojection_error_px", 8.1, "reprojection"),
            ("reprojection_error_px", False, "reprojection_error_px"),
            ("landmark_count", 5, "landmark_count"),
            ("landmark_count", True, "landmark_count"),
            ("marker_points_used", True, "marker points"),
            ("marker_points_used", None, "marker_points_used"),
        ):
            kwargs = {
                "mode": "PnP",
                "source_frame": "MODEL",
                "target_frame": "W_PC",
                "matrix4x4": matrix(),
                "timestamp_ms": 1000,
                "landmark_count": 8,
                "reprojection_error_px": 4.5,
                "marker_points_used": False,
            }
            kwargs[field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(initial_pose.InitialPoseError, message):
                    initial_pose.validate_initial_pose(initial_pose.InitialPoseEvidence(**kwargs))

    def test_initial_pose_rejects_boolean_numeric_evidence(self) -> None:
        bad_matrix = matrix()
        bad_matrix[0][0] = True
        cases = (
            {"timestamp_ms": True, "message": "timestamp_ms"},
            {"matrix4x4": bad_matrix, "message": "matrix4x4"},
        )
        for case in cases:
            message = str(case.pop("message"))
            kwargs = {
                "mode": "PnP",
                "source_frame": "MODEL",
                "target_frame": "W_PC",
                "matrix4x4": matrix(),
                "timestamp_ms": 1000,
                "landmark_count": 8,
                "reprojection_error_px": 4.5,
                "marker_points_used": False,
            }
            kwargs.update(case)
            with self.subTest(message=message):
                with self.assertRaisesRegex(initial_pose.InitialPoseError, message):
                    initial_pose.validate_initial_pose(initial_pose.InitialPoseEvidence(**kwargs))

    def test_manual_coarse_alignment_requires_explicit_operator_reason_and_mode(self) -> None:
        pose = initial_pose.InitialPoseEvidence(
            mode="ManualCoarseAlignment",
            source_frame="MODEL",
            target_frame="W_PC",
            matrix4x4=matrix(),
            timestamp_ms=1000,
            landmark_count=0,
            reprojection_error_px=None,
            marker_points_used=False,
            operator_id="operator-01",
            manual_reason="PnP landmarks not reliable in outdoor glare",
        )

        record = initial_pose.validate_initial_pose(pose)

        self.assertEqual("InitialPoseAccepted", record.status)
        self.assertEqual("ManualCoarseAlignment", record.mode)
        self.assertTrue(record.manual_reason)

        audit_row = record.to_dict()
        self.assertFalse(audit_row["marker_points_used"])
        self.assertEqual("operator-01", audit_row["operator_id"])
        self.assertEqual("PnP landmarks not reliable in outdoor glare", audit_row["manual_reason"])

    def test_manual_coarse_alignment_normalizes_operator_and_reason_metadata(self) -> None:
        pose = initial_pose.InitialPoseEvidence(
            mode="ManualCoarseAlignment",
            source_frame="MODEL",
            target_frame="W_PC",
            matrix4x4=matrix(),
            timestamp_ms=1000,
            landmark_count=0,
            reprojection_error_px=None,
            marker_points_used=False,
            operator_id="  operator-01  ",
            manual_reason="  PnP landmarks not reliable  ",
        )

        record = initial_pose.validate_initial_pose(pose)

        self.assertEqual("operator-01", record.operator_id)
        self.assertEqual("PnP landmarks not reliable", record.manual_reason)

    def test_manual_coarse_alignment_rejects_missing_explicit_metadata(self) -> None:
        for field, value, message in (
            ("operator_id", "", "operator_id"),
            ("operator_id", "   ", "operator_id"),
            ("manual_reason", "", "manual_reason"),
            ("manual_reason", "   ", "manual_reason"),
            ("marker_points_used", True, "marker points"),
            ("marker_points_used", None, "marker_points_used"),
        ):
            kwargs = {
                "mode": "ManualCoarseAlignment",
                "source_frame": "MODEL",
                "target_frame": "W_PC",
                "matrix4x4": matrix(),
                "timestamp_ms": 1000,
                "landmark_count": 0,
                "reprojection_error_px": None,
                "marker_points_used": False,
                "operator_id": "operator-01",
                "manual_reason": "Operator selected coarse alignment",
            }
            kwargs[field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(initial_pose.InitialPoseError, message):
                    initial_pose.validate_initial_pose(initial_pose.InitialPoseEvidence(**kwargs))

    def test_initial_pose_rejects_unknown_mode_bad_frames_and_nonfinite_matrix(self) -> None:
        bad_matrix = matrix()
        bad_matrix[0][0] = float("nan")
        with self.assertRaisesRegex(initial_pose.InitialPoseError, "matrix"):
            initial_pose.validate_initial_pose(
                initial_pose.InitialPoseEvidence(
                    mode="PnP",
                    source_frame="MODEL",
                    target_frame="W_PC",
                    matrix4x4=bad_matrix,
                    timestamp_ms=1000,
                    landmark_count=8,
                    reprojection_error_px=4.5,
                    marker_points_used=False,
                )
            )

        non_homogeneous = matrix()
        non_homogeneous[3] = [0.1, 0.0, 0.0, 1.0]
        with self.assertRaisesRegex(initial_pose.InitialPoseError, "matrix4x4"):
            initial_pose.validate_initial_pose(
                initial_pose.InitialPoseEvidence(
                    mode="ManualCoarseAlignment",
                    source_frame="MODEL",
                    target_frame="W_PC",
                    matrix4x4=non_homogeneous,
                    timestamp_ms=1000,
                    landmark_count=0,
                    reprojection_error_px=None,
                    marker_points_used=False,
                    operator_id="operator-01",
                    manual_reason="Operator selected coarse alignment",
                )
            )

        with self.assertRaisesRegex(initial_pose.InitialPoseError, "mode"):
            initial_pose.validate_initial_pose(
                initial_pose.InitialPoseEvidence(
                    mode="Fallback",
                    source_frame="MODEL",
                    target_frame="W_PC",
                    matrix4x4=matrix(),
                    timestamp_ms=1000,
                    landmark_count=8,
                    reprojection_error_px=4.5,
                    marker_points_used=False,
                )
            )

        with self.assertRaisesRegex(initial_pose.InitialPoseError, "W_PC"):
            initial_pose.validate_initial_pose(
                initial_pose.InitialPoseEvidence(
                    mode="PnP",
                    source_frame="MODEL",
                    target_frame="W_HL",
                    matrix4x4=matrix(),
                    timestamp_ms=1000,
                    landmark_count=8,
                    reprojection_error_px=4.5,
                    marker_points_used=False,
                )
            )


if __name__ == "__main__":
    unittest.main()
