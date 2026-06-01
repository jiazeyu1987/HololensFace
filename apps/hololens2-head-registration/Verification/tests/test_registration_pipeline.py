from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


PIPELINE_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "registration_pipeline.py"
DETECTOR_TEST_PATH = Path(__file__).resolve().with_name("test_rgb_head_detector.py")
SOLVE_PNP_TEST_PATH = Path(__file__).resolve().with_name("test_solve_pnp.py")
OPEN3D_TEST_PATH = Path(__file__).resolve().with_name("test_open3d_icp.py")

SPEC = importlib.util.spec_from_file_location("registration_pipeline", PIPELINE_PATH)
registration_pipeline = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["registration_pipeline"] = registration_pipeline
SPEC.loader.exec_module(registration_pipeline)

DETECTOR_SPEC = importlib.util.spec_from_file_location("pipeline_detector_helpers", DETECTOR_TEST_PATH)
detector_helpers = importlib.util.module_from_spec(DETECTOR_SPEC)
assert DETECTOR_SPEC and DETECTOR_SPEC.loader
sys.modules["pipeline_detector_helpers"] = detector_helpers
DETECTOR_SPEC.loader.exec_module(detector_helpers)

SOLVE_PNP_SPEC = importlib.util.spec_from_file_location("pipeline_pnp_helpers", SOLVE_PNP_TEST_PATH)
pnp_helpers = importlib.util.module_from_spec(SOLVE_PNP_SPEC)
assert SOLVE_PNP_SPEC and SOLVE_PNP_SPEC.loader
sys.modules["pipeline_pnp_helpers"] = pnp_helpers
SOLVE_PNP_SPEC.loader.exec_module(pnp_helpers)

OPEN3D_SPEC = importlib.util.spec_from_file_location("pipeline_open3d_helpers", OPEN3D_TEST_PATH)
open3d_helpers = importlib.util.module_from_spec(OPEN3D_SPEC)
assert OPEN3D_SPEC and OPEN3D_SPEC.loader
sys.modules["pipeline_open3d_helpers"] = open3d_helpers
OPEN3D_SPEC.loader.exec_module(open3d_helpers)


def depth_grid() -> list[list[float]]:
    return [[1.0 for _ in range(80)] for _ in range(80)]


def detector_config() -> object:
    return registration_pipeline.observed_head_point_cloud.rgb_head_detector.DnnHeadRoiDetectorConfig(
        detector_name="opencv_dnn_face_head",
        input_width=300,
        input_height=300,
        scale_factor=1.0,
        mean_bgr=(104.0, 177.0, 123.0),
        head_margin_ratio=0.0,
    )


def intrinsics() -> object:
    return registration_pipeline.observed_head_point_cloud.point_cloud.CameraIntrinsics(
        width=80,
        height=80,
        fx=40.0,
        fy=40.0,
        cx=39.5,
        cy=39.5,
    )


def write_model_asset(root: Path, vertex_count: int = 1500) -> tuple[Path, Path]:
    asset = root / "head.obj"
    lines = [f"v {float(index) / 1000.0} 0.0 0.0" for index in range(vertex_count)]
    asset.write_text("\n".join(lines), encoding="utf-8")
    metadata = root / "head.metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "asset_path": str(asset),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    return asset, metadata


def valid_input(root: Path, **overrides: object) -> object:
    asset, metadata = write_model_asset(root)
    values = {
        "frame_bgr": np.zeros((80, 80, 3), dtype=np.uint8),
        "depth_m": depth_grid(),
        "depth_unit": "m",
        "depth_intrinsics": intrinsics(),
        "detector_net": detector_helpers.FakeDnnNet(
            detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75))
        ),
        "detector_config": detector_config(),
        "head_model_asset_path": asset,
        "head_model_metadata_path": metadata,
        "landmark_model_points_m": pnp_helpers.model_points(),
        "landmark_image_points_px": pnp_helpers.image_points(),
        "camera_matrix": pnp_helpers.camera_matrix(),
        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
        "rgb_camera_to_w_pc_matrix4x4": pnp_helpers.world_from_camera(),
        "timestamp_ms": 2400,
        "marker_points_used": False,
        "transform_age_ms": 120,
        "consecutive_pass_frames": 3,
        "min_depth_points": 1500,
        "min_model_vertices": 1500,
        "max_correspondence_distance_m": 0.05,
        "max_iteration": 40,
        "open3d_module": open3d_helpers.Open3dModuleDouble(),
    }
    values.update(overrides)
    return registration_pipeline.MarkerlessRegistrationPipelineInput(**values)


def manual_initial_pose(**overrides: object) -> object:
    values = {
        "mode": "ManualCoarseAlignment",
        "source_frame": "MODEL",
        "target_frame": "W_PC",
        "matrix4x4": [
            [1.0, 0.0, 0.0, 0.03],
            [0.0, 1.0, 0.0, 0.04],
            [0.0, 0.0, 1.0, 0.95],
            [0.0, 0.0, 0.0, 1.0],
        ],
        "timestamp_ms": 2400,
        "landmark_count": 0,
        "reprojection_error_px": 4.0,
        "marker_points_used": False,
        "operator_id": "operator-01",
        "manual_reason": "PnP landmarks not reliable in outdoor glare",
    }
    values.update(overrides)
    return registration_pipeline.solve_pnp.initial_pose.InitialPoseEvidence(**values)


class RegistrationPipelineTests(unittest.TestCase):
    def test_pipeline_runs_markerless_roi_model_pnp_and_icp_to_registered_result(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline_input = valid_input(Path(temp_dir))

            result = registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertEqual("RegistrationPipelineAccepted", result.status)
        self.assertEqual("Registered", result.registration_result.status)
        self.assertEqual("MODEL", result.registration_result.transform.source_frame)
        self.assertEqual("W_PC", result.registration_result.transform.target_frame)
        self.assertEqual("PnP", result.initial_pose.mode)
        self.assertEqual("W_PC", result.observed_head.point_cloud.coordinate_frame)
        self.assertEqual("MODEL", result.model_point_cloud.coordinate_frame)
        self.assertEqual(1600, result.metrics["observed_point_count"])
        self.assertEqual(1500, result.metrics["model_vertex_count"])
        self.assertEqual(40, result.metrics["icp_iteration_count"])

    def test_pipeline_uses_explicit_manual_initial_pose_without_pnp_landmarks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline_input = valid_input(
                Path(temp_dir),
                landmark_model_points_m=[],
                landmark_image_points_px=[],
                manual_initial_pose=manual_initial_pose(),
            )

            result = registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertEqual("Registered", result.registration_result.status)
        self.assertEqual("ManualCoarseAlignment", result.initial_pose.mode)
        self.assertEqual("operator-01", result.initial_pose.operator_id)
        self.assertEqual("PnP landmarks not reliable in outdoor glare", result.initial_pose.manual_reason)
        self.assertFalse(result.initial_pose.marker_points_used)
        self.assertEqual("ManualCoarseAlignment", result.icp_record.metrics["initial_pose_mode"])

    def test_pipeline_rejects_invalid_manual_initial_pose_before_icp(self) -> None:
        open3d_module = open3d_helpers.Open3dModuleDouble()
        cases = (
            (manual_initial_pose(marker_points_used=True), "marker points"),
            (manual_initial_pose(target_frame="W_HL"), "W_PC"),
            (manual_initial_pose(reprojection_error_px=None), "reprojection_error_px"),
            (manual_initial_pose(reprojection_error_px=float("nan")), "reprojection_error_px"),
        )
        for explicit_pose, message in cases:
            with self.subTest(message=message):
                with tempfile.TemporaryDirectory() as temp_dir:
                    with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, message):
                        registration_pipeline.run_markerless_registration_pipeline(
                            valid_input(
                                Path(temp_dir),
                                landmark_model_points_m=[],
                                landmark_image_points_px=[],
                                manual_initial_pose=explicit_pose,
                                open3d_module=open3d_module,
                            )
                        )
                self.assertIsNone(open3d_module.registration_call)

    def test_pipeline_does_not_use_manual_mode_when_pnp_fails_without_explicit_manual_pose(self) -> None:
        open3d_module = open3d_helpers.Open3dModuleDouble()
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline_input = valid_input(
                Path(temp_dir),
                landmark_model_points_m=[],
                landmark_image_points_px=[],
                open3d_module=open3d_module,
            )

            with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, "initial pose"):
                registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertIsNone(open3d_module.registration_call)

    def test_pipeline_blocks_low_quality_roi_before_icp(self) -> None:
        open3d_module = open3d_helpers.Open3dModuleDouble()
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline_input = valid_input(
                Path(temp_dir),
                detector_net=detector_helpers.FakeDnnNet(
                    detector_helpers.detection_rows((0.70, 0.25, 0.25, 0.75, 0.75))
                ),
                open3d_module=open3d_module,
            )

            with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, "observed head"):
                registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertIsNone(open3d_module.registration_call)

    def test_pipeline_blocks_marker_evidence_before_icp(self) -> None:
        open3d_module = open3d_helpers.Open3dModuleDouble()
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline_input = valid_input(
                Path(temp_dir),
                marker_points_used=True,
                open3d_module=open3d_module,
            )

            with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, "initial pose"):
                registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertIsNone(open3d_module.registration_call)

    def test_pipeline_surfaces_icp_boundary_and_quality_failures(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, "ICP"):
                registration_pipeline.run_markerless_registration_pipeline(
                    valid_input(Path(temp_dir), open3d_module=object())
                )

        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(registration_pipeline.RegistrationPipelineError, "ICP"):
                registration_pipeline.run_markerless_registration_pipeline(
                    valid_input(Path(temp_dir), open3d_module=open3d_helpers.Open3dModuleDouble(fitness=0.40))
                )


if __name__ == "__main__":
    unittest.main()
