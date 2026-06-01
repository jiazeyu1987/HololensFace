from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np


ICP_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "open3d_icp.py"
SPEC = importlib.util.spec_from_file_location("open3d_icp", ICP_PATH)
open3d_icp = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["open3d_icp"] = open3d_icp
SPEC.loader.exec_module(open3d_icp)


def points(count: int) -> list[list[float]]:
    return [[float(index) / 1000.0, 0.0, 1.0] for index in range(count)]


def matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.01],
        [0.0, 1.0, 0.0, 0.02],
        [0.0, 0.0, 1.0, 0.8],
        [0.0, 0.0, 0.0, 1.0],
    ]


def valid_input(**overrides: object) -> object:
    values = {
        "model_points_model": points(1500),
        "observed_points_w_pc": points(1800),
        "initial_transform_model_to_w_pc": matrix(),
        "timestamp_ms": 2400,
        "roi_confidence": 0.9,
        "pnp_reprojection_error_px": 4.0,
        "initial_pose_mode": "PnP",
        "marker_points_used": False,
        "transform_age_ms": 120,
        "consecutive_pass_frames": 3,
        "max_correspondence_distance_m": 0.05,
        "max_iteration": 40,
    }
    values.update(overrides)
    return open3d_icp.PointToPlaneIcpInput(**values)


class Open3dModuleDouble:
    def __init__(self, *, fitness: float = 0.62, rmse: float = 0.014) -> None:
        self.registration_call = None
        self.created_clouds = []
        self.fitness = fitness
        self.rmse = rmse
        self.utility = self.Utility()
        self.geometry = self.Geometry(self)
        self.pipelines = self.Pipelines(self)

    class Utility:
        @staticmethod
        def Vector3dVector(values):
            return values

    class Geometry:
        def __init__(self, owner) -> None:
            self.owner = owner

        class KDTreeSearchParamHybrid:
            def __init__(self, *, radius, max_nn) -> None:
                self.radius = radius
                self.max_nn = max_nn

        class PointCloud:
            def __init__(self) -> None:
                self.points = None
                self.normals_estimated = False

            def estimate_normals(self, search_param) -> None:
                self.normals_estimated = True
                self.search_param = search_param

    class Pipelines:
        def __init__(self, owner) -> None:
            self.registration = self.Registration(owner)

        class Registration:
            def __init__(self, owner) -> None:
                self.owner = owner

            class TransformationEstimationPointToPlane:
                pass

            class ICPConvergenceCriteria:
                def __init__(self, *, max_iteration) -> None:
                    self.max_iteration = max_iteration

            def registration_icp(self, source, target, max_correspondence_distance, init, estimation, criteria):
                self.owner.registration_call = {
                    "source": source,
                    "target": target,
                    "max_correspondence_distance": max_correspondence_distance,
                    "init": init,
                    "estimation": estimation,
                    "criteria": criteria,
                }
                return type(
                    "RegistrationResult",
                    (),
                    {
                        "transformation": np.asarray(matrix(), dtype=np.float64),
                        "fitness": self.owner.fitness,
                        "inlier_rmse": self.owner.rmse,
                    },
                )()


class Open3dIcpTests(unittest.TestCase):
    def test_point_to_plane_icp_runs_open3d_and_returns_registered_record(self) -> None:
        module = Open3dModuleDouble()

        record = open3d_icp.run_point_to_plane_icp(valid_input(), open3d_module=module)

        self.assertEqual("IcpAccepted", record.status)
        self.assertEqual("Registered", record.registration_result.status)
        self.assertEqual("MODEL", record.transform.source_frame)
        self.assertEqual("W_PC", record.transform.target_frame)
        self.assertEqual(0.62, record.metrics["fitness"])
        self.assertEqual(0.014, record.metrics["inlier_rmse_m"])
        self.assertEqual(40, module.registration_call["criteria"].max_iteration)
        self.assertEqual(0.05, module.registration_call["max_correspondence_distance"])
        self.assertIsInstance(
            module.registration_call["estimation"],
            module.pipelines.registration.TransformationEstimationPointToPlane,
        )
        self.assertTrue(module.registration_call["target"].normals_estimated)

    def test_point_to_plane_icp_rejects_missing_open3d_and_bad_module_boundary(self) -> None:
        def missing_importer(name: str):
            raise ImportError(name)

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "Open3D"):
            open3d_icp.load_open3d_module(importer=missing_importer)

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "Open3D module"):
            open3d_icp.run_point_to_plane_icp(valid_input(), open3d_module=object())

        class FalseyIncompleteOpen3dModule:
            def __bool__(self) -> bool:
                return False

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "Open3D module"):
            open3d_icp.run_point_to_plane_icp(valid_input(), open3d_module=FalseyIncompleteOpen3dModule())

    def test_point_to_plane_icp_rejects_invalid_input_before_registration(self) -> None:
        module = Open3dModuleDouble()

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "marker points"):
            open3d_icp.run_point_to_plane_icp(valid_input(marker_points_used=True), open3d_module=module)

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "max_iteration"):
            open3d_icp.run_point_to_plane_icp(valid_input(max_iteration=True), open3d_module=module)

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "matrix"):
            open3d_icp.run_point_to_plane_icp(
                valid_input(initial_transform_model_to_w_pc=[[1.0]]),
                open3d_module=module,
            )

    def test_point_to_plane_icp_surfaces_quality_gate_failure(self) -> None:
        module = Open3dModuleDouble(fitness=0.40, rmse=0.014)

        with self.assertRaisesRegex(open3d_icp.Open3dIcpError, "quality"):
            open3d_icp.run_point_to_plane_icp(valid_input(), open3d_module=module)


if __name__ == "__main__":
    unittest.main()
