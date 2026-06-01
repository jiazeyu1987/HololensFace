from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np


MODULE_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "observed_head_point_cloud.py"
DETECTOR_TEST_PATH = Path(__file__).resolve().with_name("test_rgb_head_detector.py")
SPEC = importlib.util.spec_from_file_location("observed_head_point_cloud", MODULE_PATH)
observed_head_point_cloud = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["observed_head_point_cloud"] = observed_head_point_cloud
SPEC.loader.exec_module(observed_head_point_cloud)

DETECTOR_SPEC = importlib.util.spec_from_file_location("rgb_head_detector_test_helpers", DETECTOR_TEST_PATH)
detector_helpers = importlib.util.module_from_spec(DETECTOR_SPEC)
assert DETECTOR_SPEC and DETECTOR_SPEC.loader
sys.modules["rgb_head_detector_test_helpers"] = detector_helpers
DETECTOR_SPEC.loader.exec_module(detector_helpers)


def depth_grid() -> list[list[float]]:
    return [[1.0 for _ in range(80)] for _ in range(80)]


class ObservedHeadPointCloudTests(unittest.TestCase):
    def test_detector_roi_builds_observed_head_point_cloud_from_aligned_depth(self) -> None:
        frame = np.zeros((80, 80, 3), dtype=np.uint8)
        net = detector_helpers.FakeDnnNet(detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75)))
        detector_config = observed_head_point_cloud.rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        result = observed_head_point_cloud.build_observed_head_point_cloud(
            frame_bgr=frame,
            depth_m=depth_grid(),
            unit="m",
            intrinsics=observed_head_point_cloud.point_cloud.CameraIntrinsics(
                width=80,
                height=80,
                fx=40.0,
                fy=40.0,
                cx=39.5,
                cy=39.5,
            ),
            net=net,
            detector_config=detector_config,
            min_points=1500,
        )

        self.assertEqual("W_PC", result.point_cloud.coordinate_frame)
        self.assertEqual("HeadRoiAccepted", result.roi.status)
        self.assertEqual(1600, result.point_cloud.metrics["point_count"])
        self.assertEqual((20, 20, 40, 40), (result.roi.x, result.roi.y, result.roi.width, result.roi.height))
        self.assertAlmostEqual(0.91, result.metrics["roi_confidence"], places=6)
        self.assertEqual("opencv_dnn_face_head", result.metrics["detector_name"])

    def test_observed_head_point_cloud_rejects_unaligned_depth_dimensions(self) -> None:
        frame = np.zeros((80, 80, 3), dtype=np.uint8)
        net = detector_helpers.FakeDnnNet(detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75)))
        detector_config = observed_head_point_cloud.rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        with self.assertRaisesRegex(observed_head_point_cloud.ObservedHeadPointCloudError, "aligned"):
            observed_head_point_cloud.build_observed_head_point_cloud(
                frame_bgr=frame,
                depth_m=depth_grid(),
                unit="m",
                intrinsics=observed_head_point_cloud.point_cloud.CameraIntrinsics(
                    width=40,
                    height=40,
                    fx=40.0,
                    fy=40.0,
                    cx=39.5,
                    cy=39.5,
                ),
                net=net,
                detector_config=detector_config,
                min_points=4,
            )

    def test_alignment_gate_runs_before_detector_boundary(self) -> None:
        frame = np.zeros((80, 80, 3), dtype=np.uint8)
        detector_config = observed_head_point_cloud.rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        with self.assertRaisesRegex(observed_head_point_cloud.ObservedHeadPointCloudError, "aligned"):
            observed_head_point_cloud.build_observed_head_point_cloud(
                frame_bgr=frame,
                depth_m=depth_grid(),
                unit="m",
                intrinsics=observed_head_point_cloud.point_cloud.CameraIntrinsics(
                    width=40,
                    height=40,
                    fx=40.0,
                    fy=40.0,
                    cx=39.5,
                    cy=39.5,
                ),
                net=None,
                detector_config=detector_config,
                min_points=4,
            )

    def test_observed_head_point_cloud_surfaces_detector_and_depth_gate_failures(self) -> None:
        frame = np.zeros((80, 80, 3), dtype=np.uint8)
        detector_config = observed_head_point_cloud.rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )
        intrinsics = observed_head_point_cloud.point_cloud.CameraIntrinsics(
            width=80,
            height=80,
            fx=40.0,
            fy=40.0,
            cx=39.5,
            cy=39.5,
        )

        with self.assertRaisesRegex(observed_head_point_cloud.ObservedHeadPointCloudError, "detector"):
            observed_head_point_cloud.build_observed_head_point_cloud(
                frame_bgr=frame,
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics,
                net=detector_helpers.FakeDnnNet(detector_helpers.detection_rows()),
                detector_config=detector_config,
                min_points=1500,
            )

        with self.assertRaisesRegex(observed_head_point_cloud.ObservedHeadPointCloudError, "point cloud"):
            observed_head_point_cloud.build_observed_head_point_cloud(
                frame_bgr=frame,
                depth_m=depth_grid(),
                unit="mm",
                intrinsics=intrinsics,
                net=detector_helpers.FakeDnnNet(detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75))),
                detector_config=detector_config,
                min_points=1500,
            )


if __name__ == "__main__":
    unittest.main()
