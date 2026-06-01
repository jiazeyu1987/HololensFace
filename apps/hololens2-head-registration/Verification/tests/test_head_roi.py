from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROI_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "head_roi.py"
SPEC = importlib.util.spec_from_file_location("head_roi", ROI_PATH)
head_roi = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["head_roi"] = head_roi
SPEC.loader.exec_module(head_roi)


class HeadRoiTests(unittest.TestCase):
    def test_markerless_head_roi_gate_returns_valid_head_roi(self) -> None:
        observation = head_roi.HeadRoiObservation(
            x=100,
            y=120,
            width=220,
            height=240,
            confidence=0.91,
            detector_name="markerless_head_detector",
            marker_points_used=False,
            frame_width=640,
            frame_height=480,
            category="head",
        )

        result = head_roi.validate_head_roi(observation)

        self.assertTrue(result.ok)
        self.assertEqual("HeadRoiAccepted", result.status)
        self.assertEqual(0.91, result.confidence)
        self.assertEqual(220 * 240, result.area_px)

    def test_roi_gate_rejects_low_confidence_marker_based_and_wrong_category_inputs(self) -> None:
        with self.assertRaisesRegex(head_roi.HeadRoiError, "confidence"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.74,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "confidence"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=True,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "confidence"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=1.01,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "marker points"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.91,
                    detector_name="marker_based_detector",
                    marker_points_used=True,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "head ROI"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.91,
                    detector_name="object_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="hand",
                )
            )

    def test_roi_gate_rejects_out_of_bounds_and_too_small_rois(self) -> None:
        with self.assertRaisesRegex(head_roi.HeadRoiError, "within frame bounds"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=500,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.91,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "ROI area"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=20,
                    height=20,
                    confidence=0.91,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

    def test_roi_gate_rejects_missing_frame_dimensions_and_empty_detector(self) -> None:
        with self.assertRaisesRegex(head_roi.HeadRoiError, "frame dimensions"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.91,
                    detector_name="markerless_head_detector",
                    marker_points_used=False,
                    frame_width=0,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaisesRegex(head_roi.HeadRoiError, "detector_name"):
            head_roi.validate_head_roi(
                head_roi.HeadRoiObservation(
                    x=100,
                    y=120,
                    width=220,
                    height=240,
                    confidence=0.91,
                    detector_name="",
                    marker_points_used=False,
                    frame_width=640,
                    frame_height=480,
                    category="head",
                )
            )

        with self.assertRaises(TypeError):
            head_roi.HeadRoiObservation(
                x=100,
                y=120,
                width=220,
                height=240,
                confidence=0.91,
                detector_name="markerless_head_detector",
                marker_points_used=False,
                frame_width=640,
                frame_height=480,
            )


if __name__ == "__main__":
    unittest.main()
