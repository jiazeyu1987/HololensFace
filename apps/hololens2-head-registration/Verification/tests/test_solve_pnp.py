from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np


SOLVE_PNP_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "solve_pnp.py"
SPEC = importlib.util.spec_from_file_location("solve_pnp", SOLVE_PNP_PATH)
solve_pnp = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["solve_pnp"] = solve_pnp
SPEC.loader.exec_module(solve_pnp)


def model_points() -> list[list[float]]:
    return [
        [0.0, 0.0, 0.0],
        [-0.06, 0.035, 0.02],
        [0.06, 0.035, 0.02],
        [-0.045, -0.04, 0.01],
        [0.045, -0.04, 0.01],
        [0.0, -0.085, -0.015],
        [0.0, 0.075, -0.01],
    ]


def camera_matrix() -> list[list[float]]:
    return [
        [520.0, 0.0, 320.0],
        [0.0, 520.0, 240.0],
        [0.0, 0.0, 1.0],
    ]


def world_from_camera() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.1],
        [0.0, 1.0, 0.0, 0.2],
        [0.0, 0.0, 1.0, 0.3],
        [0.0, 0.0, 0.0, 1.0],
    ]


def image_points() -> list[list[float]]:
    rvec = np.array([[0.02], [-0.01], [0.03]], dtype=np.float64)
    tvec = np.array([[0.01], [0.02], [0.85]], dtype=np.float64)
    projected, _ = cv2.projectPoints(
        np.array(model_points(), dtype=np.float64),
        rvec,
        tvec,
        np.array(camera_matrix(), dtype=np.float64),
        np.zeros((5, 1), dtype=np.float64),
    )
    return projected.reshape((-1, 2)).tolist()


def valid_input(**overrides: object) -> object:
    values = {
        "model_points_m": model_points(),
        "image_points_px": image_points(),
        "camera_matrix": camera_matrix(),
        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
        "camera_to_world_matrix4x4": world_from_camera(),
        "timestamp_ms": 2000,
        "marker_points_used": False,
    }
    values.update(overrides)
    return solve_pnp.PnpInput(**values)


class SolvePnpTests(unittest.TestCase):
    def test_solve_pnp_outputs_model_to_wpc_initial_pose(self) -> None:
        record = solve_pnp.solve_pnp_initial_pose(valid_input())

        self.assertEqual("InitialPoseAccepted", record.status)
        self.assertEqual("PnP", record.mode)
        self.assertEqual("MODEL", record.source_frame)
        self.assertEqual("W_PC", record.target_frame)
        self.assertEqual(len(model_points()), record.landmark_count)
        self.assertLess(record.reprojection_error_px, 0.5)
        self.assertAlmostEqual(0.11, record.matrix4x4[0][3], places=2)
        self.assertAlmostEqual(0.22, record.matrix4x4[1][3], places=2)
        self.assertAlmostEqual(1.15, record.matrix4x4[2][3], places=2)

    def test_solve_pnp_rejects_marker_points_and_omitted_markerless_evidence(self) -> None:
        for value in (True, None):
            with self.subTest(value=value):
                with self.assertRaisesRegex(solve_pnp.PnpSolveError, "marker"):
                    solve_pnp.solve_pnp_initial_pose(valid_input(marker_points_used=value))

    def test_solve_pnp_rejects_bad_landmark_shapes_and_counts(self) -> None:
        cases = (
            {"model_points_m": model_points()[:5], "image_points_px": image_points()[:5]},
            {"image_points_px": image_points()[:-1]},
            {"model_points_m": [[0.0, 0.0, 0.0], [1.0, 2.0]] + model_points()[2:]},
            {"image_points_px": [[math.nan, 240.0]] + image_points()[1:]},
        )
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(solve_pnp.PnpSolveError):
                    solve_pnp.solve_pnp_initial_pose(valid_input(**kwargs))

    def test_solve_pnp_rejects_invalid_camera_and_world_matrices(self) -> None:
        bad_camera = camera_matrix()
        bad_camera[0][0] = 0.0
        bad_camera_bottom_row = camera_matrix()
        bad_camera_bottom_row[2] = [0.25, 0.5, 1.0]
        bad_world = world_from_camera()
        bad_world[0][0] = math.inf
        bad_world_bottom_row = world_from_camera()
        bad_world_bottom_row[3] = [0.1, 0.0, 0.0, 1.0]
        cases = (
            {"camera_matrix": bad_camera, "message": "camera_matrix"},
            {"camera_matrix": bad_camera_bottom_row, "message": "camera_matrix"},
            {"distortion_coefficients": [0.0, True, 0.0, 0.0], "message": "distortion"},
            {"camera_to_world_matrix4x4": bad_world, "message": "camera_to_world"},
            {"camera_to_world_matrix4x4": bad_world_bottom_row, "message": "camera_to_world"},
        )
        for case in cases:
            message = str(case.pop("message"))
            with self.subTest(message=message):
                with self.assertRaisesRegex(solve_pnp.PnpSolveError, message):
                    solve_pnp.solve_pnp_initial_pose(valid_input(**case))

    def test_solve_pnp_rejects_high_reprojection_error(self) -> None:
        outlier_points = image_points()
        outlier_points[0][0] += 800.0
        outlier_points[0][1] -= 600.0

        with self.assertRaisesRegex(solve_pnp.PnpSolveError, "reprojection"):
            solve_pnp.solve_pnp_initial_pose(valid_input(image_points_px=outlier_points))


if __name__ == "__main__":
    unittest.main()
