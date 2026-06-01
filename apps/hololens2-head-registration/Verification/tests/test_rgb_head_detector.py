from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


DETECTOR_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "rgb_head_detector.py"
SPEC = importlib.util.spec_from_file_location("rgb_head_detector", DETECTOR_PATH)
rgb_head_detector = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["rgb_head_detector"] = rgb_head_detector
SPEC.loader.exec_module(rgb_head_detector)


class FakeDnnNet:
    def __init__(self, detections: np.ndarray) -> None:
        self.detections = detections
        self.input_blob = None

    def setInput(self, blob) -> None:
        self.input_blob = blob

    def forward(self):
        return self.detections


def detection_rows(*rows: tuple[float, float, float, float, float]) -> np.ndarray:
    detections = []
    for confidence, x_min, y_min, x_max, y_max in rows:
        detections.append([0.0, 1.0, confidence, x_min, y_min, x_max, y_max])
    return np.asarray([[detections]], dtype=np.float32)


class RgbHeadDetectorTests(unittest.TestCase):
    def test_dnn_detection_outputs_markerless_head_roi(self) -> None:
        frame = np.zeros((200, 300, 3), dtype=np.uint8)
        net = FakeDnnNet(detection_rows((0.91, 0.30, 0.25, 0.60, 0.65)))
        config = rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        result = rgb_head_detector.detect_markerless_head_roi(frame, net, config)

        self.assertTrue(result.ok)
        self.assertEqual("HeadRoiAccepted", result.status)
        self.assertEqual("opencv_dnn_face_head", result.detector_name)
        self.assertAlmostEqual(0.91, result.confidence, places=6)
        self.assertEqual((90, 50, 90, 80), (result.x, result.y, result.width, result.height))
        self.assertIsNotNone(net.input_blob)

    def test_dnn_detection_rejects_missing_low_confidence_and_invalid_detection_evidence(self) -> None:
        frame = np.zeros((200, 300, 3), dtype=np.uint8)
        config = rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "detected"):
            rgb_head_detector.detect_markerless_head_roi(frame, FakeDnnNet(detection_rows()), config)

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "confidence"):
            rgb_head_detector.detect_markerless_head_roi(
                frame,
                FakeDnnNet(detection_rows((0.70, 0.30, 0.25, 0.60, 0.65))),
                config,
            )

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "normalized"):
            rgb_head_detector.detect_markerless_head_roi(
                frame,
                FakeDnnNet(detection_rows((1.20, 0.30, 0.25, 0.60, 0.65))),
                config,
            )

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "coordinates"):
            rgb_head_detector.detect_markerless_head_roi(
                frame,
                FakeDnnNet(detection_rows((0.91, -0.10, 0.25, 0.60, 0.65))),
                config,
            )

    def test_dnn_detection_requires_real_bgr_frame_and_model_files(self) -> None:
        config = rgb_head_detector.DnnHeadRoiDetectorConfig(
            detector_name="opencv_dnn_face_head",
            input_width=300,
            input_height=300,
            scale_factor=1.0,
            mean_bgr=(104.0, 177.0, 123.0),
            head_margin_ratio=0.0,
        )

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "BGR"):
            rgb_head_detector.detect_markerless_head_roi(
                np.zeros((200, 300), dtype=np.uint8),
                FakeDnnNet(detection_rows((0.91, 0.30, 0.25, 0.60, 0.65))),
                config,
            )

        with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "DNN net"):
            rgb_head_detector.detect_markerless_head_roi(
                np.zeros((200, 300, 3), dtype=np.uint8),
                None,
                config,
            )

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "model_path"):
                rgb_head_detector.load_opencv_dnn_face_net(
                    model_path=root / "face.caffemodel",
                    config_path=root / "deploy.prototxt",
                )
            model_path = root / "face.caffemodel"
            model_path.write_text("model-bytes", encoding="utf-8")
            with self.assertRaisesRegex(rgb_head_detector.RgbHeadDetectorError, "config_path"):
                rgb_head_detector.load_opencv_dnn_face_net(
                    model_path=model_path,
                    config_path=root / "deploy.prototxt",
                )


if __name__ == "__main__":
    unittest.main()
