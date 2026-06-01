from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path


POINT_CLOUD_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "point_cloud.py"
SPEC = importlib.util.spec_from_file_location("point_cloud", POINT_CLOUD_PATH)
point_cloud = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["point_cloud"] = point_cloud
SPEC.loader.exec_module(point_cloud)


def depth_grid() -> list[list[float]]:
    return [
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 1.1, 0.0],
        [0.0, 1.2, 1.3, 0.0],
        [0.0, 0.0, 0.0, 0.0],
    ]


def intrinsics() -> object:
    return point_cloud.CameraIntrinsics(width=4, height=4, fx=2.0, fy=2.0, cx=1.5, cy=1.5)


class PointCloudTests(unittest.TestCase):
    def test_depth_roi_converts_to_meter_scale_point_cloud_metrics(self) -> None:
        result = point_cloud.depth_roi_to_point_cloud(
            depth_m=depth_grid(),
            unit="m",
            intrinsics=intrinsics(),
            roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
            min_points=4,
        )

        self.assertEqual(4, result.metrics["point_count"])
        self.assertEqual(0.9, result.metrics["roi_confidence"])
        self.assertEqual([1.0, 1.1, 1.2, 1.3], result.metrics["depth_values_m"])
        self.assertEqual([-0.3, -0.275, 1.0], result.metrics["bounds_m"]["min"])
        self.assertEqual([0.325, 0.325, 1.3], result.metrics["bounds_m"]["max"])
        self.assertAlmostEqual(-0.25, result.points[0][0])
        self.assertAlmostEqual(-0.25, result.points[0][1])
        self.assertAlmostEqual(1.0, result.points[0][2])
        self.assertEqual("W_PC", result.coordinate_frame)

    def test_depth_roi_rejects_non_meter_unit_and_low_confidence(self) -> None:
        with self.assertRaisesRegex(point_cloud.PointCloudError, "unit must be m"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="mm",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=4,
            )

        with self.assertRaisesRegex(point_cloud.PointCloudError, "ROI confidence"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.74),
                min_points=4,
            )

        with self.assertRaisesRegex(point_cloud.PointCloudError, "ROI confidence"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=True),
                min_points=4,
            )

        with self.assertRaisesRegex(point_cloud.PointCloudError, "ROI confidence"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=1.01),
                min_points=4,
            )

    def test_depth_roi_rejects_invalid_roi_and_intrinsics(self) -> None:
        with self.assertRaisesRegex(point_cloud.PointCloudError, "ROI is outside"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=3, y=1, width=2, height=2, confidence=0.9),
                min_points=4,
            )

        with self.assertRaisesRegex(point_cloud.PointCloudError, "fx and fy"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=point_cloud.CameraIntrinsics(width=4, height=4, fx=0.0, fy=2.0, cx=1.5, cy=1.5),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=4,
            )

    def test_depth_roi_rejects_insufficient_points_and_nonfinite_depth(self) -> None:
        sparse = depth_grid()
        sparse[1][1] = 0.0
        with self.assertRaisesRegex(point_cloud.PointCloudError, "valid depth points"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=sparse,
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=4,
            )

        bad = depth_grid()
        bad[1][1] = math.inf
        with self.assertRaisesRegex(point_cloud.PointCloudError, "finite"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=bad,
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=4,
            )

    def test_depth_roi_rejects_negative_depth_even_when_point_count_is_sufficient(self) -> None:
        bad = depth_grid()
        bad[1][1] = -0.5

        with self.assertRaisesRegex(point_cloud.PointCloudError, "non-negative"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=bad,
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=3,
            )

        bool_depth = depth_grid()
        bool_depth[1][1] = True
        with self.assertRaisesRegex(point_cloud.PointCloudError, "depth values"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=bool_depth,
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=3,
            )

        with self.assertRaisesRegex(point_cloud.PointCloudError, "min_points"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=depth_grid(),
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=1, y=1, width=2, height=2, confidence=0.9),
                min_points=True,
            )

    def test_depth_roi_rejects_depth_dimensions_that_do_not_match_intrinsics(self) -> None:
        with self.assertRaisesRegex(point_cloud.PointCloudError, "depth dimensions"):
            point_cloud.depth_roi_to_point_cloud(
                depth_m=[[1.0]],
                unit="m",
                intrinsics=intrinsics(),
                roi=point_cloud.Roi(x=0, y=0, width=1, height=1, confidence=0.9),
                min_points=1,
            )


if __name__ == "__main__":
    unittest.main()
