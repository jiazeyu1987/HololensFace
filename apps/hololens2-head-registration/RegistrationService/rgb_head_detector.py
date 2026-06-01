"""OpenCV DNN markerless head ROI detector boundary."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from numbers import Real
from pathlib import Path
import sys
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
HEAD_ROI_PATH = ROOT / "RegistrationService" / "head_roi.py"


def _load_head_roi_module():
    spec = importlib.util.spec_from_file_location("head_registration_head_roi_for_detector", HEAD_ROI_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load head ROI gate from {HEAD_ROI_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_head_roi_for_detector"] = module
    spec.loader.exec_module(module)
    return module


head_roi = _load_head_roi_module()


class RgbHeadDetectorError(ValueError):
    """Raised when RGB evidence cannot produce markerless head ROI evidence."""


@dataclass(frozen=True)
class DnnHeadRoiDetectorConfig:
    detector_name: str
    input_width: int
    input_height: int
    scale_factor: float
    mean_bgr: tuple[float, float, float]
    head_margin_ratio: float

    def validate(self) -> None:
        if not self.detector_name:
            raise RgbHeadDetectorError("detector_name is required")
        _require_positive_integer(self.input_width, "input_width")
        _require_positive_integer(self.input_height, "input_height")
        _require_positive_real(self.scale_factor, "scale_factor")
        if len(self.mean_bgr) != 3:
            raise RgbHeadDetectorError("mean_bgr must contain three values")
        for value in self.mean_bgr:
            _require_finite_real(value, "mean_bgr")
        if not isinstance(self.head_margin_ratio, Real) or isinstance(self.head_margin_ratio, bool):
            raise RgbHeadDetectorError("head_margin_ratio must be numeric")
        if not math.isfinite(float(self.head_margin_ratio)) or self.head_margin_ratio < 0.0:
            raise RgbHeadDetectorError("head_margin_ratio must be finite and non-negative")


def load_opencv_dnn_face_net(*, model_path: str | Path, config_path: str | Path) -> Any:
    model = Path(model_path)
    config = Path(config_path)
    if not model.exists():
        raise RgbHeadDetectorError(f"model_path is missing: {model}")
    if not config.exists():
        raise RgbHeadDetectorError(f"config_path is missing: {config}")
    try:
        import cv2
    except ImportError as exc:
        raise RgbHeadDetectorError("OpenCV is required for RGB head ROI detection") from exc
    try:
        return cv2.dnn.readNetFromCaffe(str(config), str(model))
    except Exception as exc:
        raise RgbHeadDetectorError(f"OpenCV DNN model could not be loaded: {exc}") from exc


def detect_markerless_head_roi(frame_bgr: Any, net: Any, config: DnnHeadRoiDetectorConfig) -> Any:
    config.validate()
    frame = _require_bgr_frame(frame_bgr)
    dnn_net = _require_dnn_net(net)
    try:
        import cv2
    except ImportError as exc:
        raise RgbHeadDetectorError("OpenCV is required for RGB head ROI detection") from exc
    blob = cv2.dnn.blobFromImage(
        frame,
        scalefactor=float(config.scale_factor),
        size=(config.input_width, config.input_height),
        mean=tuple(float(value) for value in config.mean_bgr),
    )
    dnn_net.setInput(blob)
    detections = _detections_array(dnn_net.forward())
    best = _highest_confidence_detection(detections)
    observation = _head_observation_from_detection(best, frame.shape[1], frame.shape[0], config)
    try:
        return head_roi.validate_head_roi(observation)
    except Exception as exc:
        raise RgbHeadDetectorError(f"head ROI detection failed quality gate: {exc}") from exc


def _require_dnn_net(net: Any) -> Any:
    if net is None:
        raise RgbHeadDetectorError("DNN net is required")
    if not callable(getattr(net, "setInput", None)) or not callable(getattr(net, "forward", None)):
        raise RgbHeadDetectorError("DNN net must provide setInput() and forward()")
    return net


def _require_bgr_frame(frame: Any) -> np.ndarray:
    value = np.asarray(frame)
    if value.ndim != 3 or value.shape[2] != 3:
        raise RgbHeadDetectorError("BGR frame must have shape height x width x 3")
    if value.shape[0] <= 0 or value.shape[1] <= 0:
        raise RgbHeadDetectorError("BGR frame dimensions must be positive")
    if value.dtype != np.uint8:
        raise RgbHeadDetectorError("BGR frame must use uint8 pixels")
    return value


def _detections_array(detections: Any) -> np.ndarray:
    value = np.asarray(detections, dtype=np.float64)
    if value.size == 0:
        raise RgbHeadDetectorError("head ROI was not detected")
    if value.ndim < 2 or value.shape[-1] < 7:
        raise RgbHeadDetectorError("DNN detection output must contain seven columns")
    return value.reshape(-1, value.shape[-1])


def _highest_confidence_detection(detections: np.ndarray) -> np.ndarray:
    confidences = detections[:, 2]
    if len(confidences) == 0:
        raise RgbHeadDetectorError("head ROI was not detected")
    for confidence in confidences:
        _require_normalized_confidence(float(confidence))
    best_index = int(np.argmax(confidences))
    return detections[best_index]


def _head_observation_from_detection(
    detection: np.ndarray,
    frame_width: int,
    frame_height: int,
    config: DnnHeadRoiDetectorConfig,
) -> Any:
    confidence = float(detection[2])
    _require_normalized_confidence(confidence)
    x_min, y_min, x_max, y_max = [float(value) for value in detection[3:7]]
    _require_normalized_box(x_min, y_min, x_max, y_max)

    face_x = int(round(x_min * frame_width))
    face_y = int(round(y_min * frame_height))
    face_width = int(round((x_max - x_min) * frame_width))
    face_height = int(round((y_max - y_min) * frame_height))
    margin_x = int(round(face_width * float(config.head_margin_ratio)))
    margin_y = int(round(face_height * float(config.head_margin_ratio)))
    x = face_x - margin_x
    y = face_y - margin_y
    width = face_width + margin_x * 2
    height = face_height + margin_y * 2

    return head_roi.HeadRoiObservation(
        x=x,
        y=y,
        width=width,
        height=height,
        confidence=confidence,
        detector_name=config.detector_name,
        marker_points_used=False,
        frame_width=frame_width,
        frame_height=frame_height,
        category="head",
    )


def _require_normalized_box(x_min: float, y_min: float, x_max: float, y_max: float) -> None:
    for value in (x_min, y_min, x_max, y_max):
        _require_finite_real(value, "detection coordinates")
    if not (0.0 <= x_min < x_max <= 1.0 and 0.0 <= y_min < y_max <= 1.0):
        raise RgbHeadDetectorError("detection coordinates must be normalized and ordered")


def _require_normalized_confidence(value: float) -> None:
    _require_finite_real(value, "confidence")
    if value < 0.0 or value > 1.0:
        raise RgbHeadDetectorError("confidence must be normalized between 0 and 1")


def _require_positive_integer(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RgbHeadDetectorError(f"{label} must be an integer")
    if value <= 0:
        raise RgbHeadDetectorError(f"{label} must be positive")


def _require_positive_real(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise RgbHeadDetectorError(f"{label} must be numeric")
    if not math.isfinite(float(value)) or value <= 0.0:
        raise RgbHeadDetectorError(f"{label} must be finite and positive")


def _require_finite_real(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise RgbHeadDetectorError(f"{label} values must be numeric")
    if not math.isfinite(float(value)):
        raise RgbHeadDetectorError(f"{label} values must be finite")
