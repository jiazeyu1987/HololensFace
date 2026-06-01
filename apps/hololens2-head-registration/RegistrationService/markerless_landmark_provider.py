"""Markerless face landmark provider for FieldSession PnP initialization."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import math
from numbers import Real
from pathlib import Path
import sys
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RGB_HEAD_DETECTOR_PATH = ROOT / "RegistrationService" / "rgb_head_detector.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rgb_head_detector = _load_module(
    "head_registration_rgb_head_detector_for_landmarks",
    RGB_HEAD_DETECTOR_PATH,
)


class MarkerlessLandmarkProviderError(ValueError):
    """Raised when markerless landmark evidence cannot enter FieldSession."""


@dataclass(frozen=True)
class LandmarkCorrespondence:
    index: int
    model_point_m: list[float]
    label: str | None = None


@dataclass(frozen=True)
class LandmarkCorrespondenceSet:
    source: str
    landmarks: tuple[LandmarkCorrespondence, ...]


@dataclass(frozen=True)
class OpenCvMarkerlessLandmarkProviderConfig:
    field_session_inputs_module: Any
    roi_detector: Any
    roi_detector_net: Any
    roi_detector_config: Any
    facemark: Any
    correspondence_path: str | Path

    def validate(self) -> LandmarkCorrespondenceSet:
        if not hasattr(self.field_session_inputs_module, "FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN"):
            raise MarkerlessLandmarkProviderError("field_session_inputs_module markerless token is required")
        if not hasattr(self.field_session_inputs_module, "MarkerlessLandmarkEvidence"):
            raise MarkerlessLandmarkProviderError("field_session_inputs_module MarkerlessLandmarkEvidence is required")
        if not callable(getattr(self.roi_detector, "detect_markerless_head_roi", None)):
            raise MarkerlessLandmarkProviderError("roi_detector.detect_markerless_head_roi is required")
        if self.roi_detector_net is None:
            raise MarkerlessLandmarkProviderError("roi_detector_net is required")
        if self.roi_detector_config is None:
            raise MarkerlessLandmarkProviderError("roi_detector_config is required")
        if not callable(getattr(self.facemark, "fit", None)):
            raise MarkerlessLandmarkProviderError("facemark.fit is required")
        return load_landmark_correspondence_file(self.correspondence_path)


class OpenCvMarkerlessLandmarkProvider:
    """Convert ROI + OpenCV facemark output into FieldSession landmark evidence."""

    def __init__(self, config: OpenCvMarkerlessLandmarkProviderConfig) -> None:
        self.config = config
        self.correspondence_set = config.validate()
        self._field_session_source_token = config.field_session_inputs_module.FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def detect_markerless_landmarks(self, frame_bgr: object, rgb_frame: object) -> object:
        frame = _require_bgr_frame(frame_bgr)
        try:
            roi = self.config.roi_detector.detect_markerless_head_roi(
                frame,
                self.config.roi_detector_net,
                self.config.roi_detector_config,
            )
        except Exception as exc:
            raise MarkerlessLandmarkProviderError(f"markerless head ROI failed: {exc}") from exc
        face_rect = _face_rect_from_roi(roi)
        try:
            retval, landmarks = self.config.facemark.fit(frame, [face_rect])
        except Exception as exc:
            raise MarkerlessLandmarkProviderError(f"facemark fit failed: {exc}") from exc
        if retval is not True:
            raise MarkerlessLandmarkProviderError("facemark fit did not return accepted landmark evidence")
        image_landmarks = _first_face_landmarks(landmarks)
        model_points: list[list[float]] = []
        image_points: list[list[float]] = []
        for correspondence in self.correspondence_set.landmarks:
            if correspondence.index >= len(image_landmarks):
                raise MarkerlessLandmarkProviderError("facemark landmark index is outside detected landmark output")
            x_px, y_px = image_landmarks[correspondence.index]
            image_points.append(_image_point_in_bounds(x_px, y_px, frame))
            model_points.append(list(correspondence.model_point_m))
        evidence = self.config.field_session_inputs_module.MarkerlessLandmarkEvidence(
            model_points_m=model_points,
            image_points_px=image_points,
            marker_points_used=False,
        )
        try:
            evidence.validate()
        except Exception as exc:
            raise MarkerlessLandmarkProviderError(f"markerless landmark evidence is invalid: {exc}") from exc
        return evidence


def load_landmark_correspondence_file(path: str | Path) -> LandmarkCorrespondenceSet:
    file_path = Path(path)
    if not file_path.exists():
        raise MarkerlessLandmarkProviderError(f"landmark correspondence file is missing: {file_path}")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MarkerlessLandmarkProviderError(f"landmark correspondence JSON is invalid: {exc}") from exc
    return _correspondence_set_from_json(data)


def validate_landmark_correspondence_file(path: str | Path) -> None:
    load_landmark_correspondence_file(path)


def load_opencv_lbf_facemark(*, model_path: str | Path, cv2_module: Any | None = None) -> Any:
    path = Path(model_path)
    if not path.exists():
        raise MarkerlessLandmarkProviderError(f"facemark model_path is missing: {path}")
    cv2 = cv2_module
    if cv2 is None:
        try:
            import cv2 as cv2_imported
        except ImportError as exc:
            raise MarkerlessLandmarkProviderError("OpenCV is required for facemark landmarks") from exc
        cv2 = cv2_imported
    face_module = getattr(cv2, "face", None)
    creator = getattr(face_module, "createFacemarkLBF", None)
    if not callable(creator):
        raise MarkerlessLandmarkProviderError("OpenCV face.createFacemarkLBF is required")
    facemark = creator()
    if not callable(getattr(facemark, "loadModel", None)):
        raise MarkerlessLandmarkProviderError("OpenCV facemark.loadModel is required")
    try:
        facemark.loadModel(str(path))
    except Exception as exc:
        raise MarkerlessLandmarkProviderError(f"OpenCV facemark model could not be loaded: {exc}") from exc
    if not callable(getattr(facemark, "fit", None)):
        raise MarkerlessLandmarkProviderError("OpenCV facemark.fit is required")
    return facemark


def open_cv_markerless_landmark_provider_from_prereq_config(
    *,
    config_path: str | Path,
    field_session_inputs_module: Any,
    roi_detector: Any,
    roi_detector_config: Any,
    cv2_module: Any | None = None,
) -> OpenCvMarkerlessLandmarkProvider:
    if not callable(getattr(roi_detector, "detect_markerless_head_roi", None)):
        raise MarkerlessLandmarkProviderError("roi_detector.detect_markerless_head_roi is required")
    data = _load_prereq_config(config_path)
    provider_name = _require_config_text(data, ("landmarks", "provider"), "landmarks.provider")
    if provider_name != "opencv_lbf_68":
        raise MarkerlessLandmarkProviderError("landmarks.provider must be opencv_lbf_68")
    detector_model_path = _require_config_text(
        data,
        ("detectors", "head_roi_model_path"),
        "detectors.head_roi_model_path",
    )
    detector_config_path = _require_config_text(
        data,
        ("detectors", "head_roi_config_path"),
        "detectors.head_roi_config_path",
    )
    facemark_model_path = _require_config_text(
        data,
        ("landmarks", "facemark_model_path"),
        "landmarks.facemark_model_path",
    )
    correspondence_path = _require_config_text(
        data,
        ("assets", "head_model_landmark_map_path"),
        "assets.head_model_landmark_map_path",
    )
    cv2 = _cv2_module(cv2_module)
    net = _load_dnn_face_net(
        model_path=detector_model_path,
        config_path=detector_config_path,
        cv2_module=cv2,
    )
    facemark = load_opencv_lbf_facemark(model_path=facemark_model_path, cv2_module=cv2)
    return OpenCvMarkerlessLandmarkProvider(
        OpenCvMarkerlessLandmarkProviderConfig(
            field_session_inputs_module=field_session_inputs_module,
            roi_detector=roi_detector,
            roi_detector_net=net,
            roi_detector_config=roi_detector_config,
            facemark=facemark,
            correspondence_path=correspondence_path,
        )
    )


def _correspondence_set_from_json(data: object) -> LandmarkCorrespondenceSet:
    if not isinstance(data, dict):
        raise MarkerlessLandmarkProviderError("landmark correspondence root must be an object")
    source = data.get("source")
    if source != "opencv_lbf_68":
        raise MarkerlessLandmarkProviderError("landmark correspondence source must be opencv_lbf_68")
    if data.get("unit") != "m":
        raise MarkerlessLandmarkProviderError("landmark correspondence unit must be m")
    if data.get("coordinate_frame") != "MODEL":
        raise MarkerlessLandmarkProviderError("landmark correspondence coordinate_frame must be MODEL")
    raw_landmarks = data.get("landmarks")
    if not isinstance(raw_landmarks, list) or len(raw_landmarks) < 6:
        raise MarkerlessLandmarkProviderError("at least six landmark correspondences are required")
    seen_indices: set[int] = set()
    landmarks: list[LandmarkCorrespondence] = []
    for item in raw_landmarks:
        if not isinstance(item, dict):
            raise MarkerlessLandmarkProviderError("landmark correspondence entries must be objects")
        index = item.get("index")
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise MarkerlessLandmarkProviderError("landmark correspondence index must be a non-negative integer")
        if index in seen_indices:
            raise MarkerlessLandmarkProviderError("landmark correspondence indices must be unique")
        seen_indices.add(index)
        model_point = _model_point(item.get("model_point_m"))
        label = item.get("label")
        if label is not None and not isinstance(label, str):
            raise MarkerlessLandmarkProviderError("landmark correspondence label must be text")
        landmarks.append(LandmarkCorrespondence(index=index, model_point_m=model_point, label=label))
    _validate_model_point_geometry(landmarks)
    return LandmarkCorrespondenceSet(source=source, landmarks=tuple(landmarks))


def _load_prereq_config(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        raise MarkerlessLandmarkProviderError(f"prerequisite config is missing: {file_path}")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MarkerlessLandmarkProviderError(f"prerequisite config JSON is invalid: {exc}") from exc
    if not isinstance(data, dict):
        raise MarkerlessLandmarkProviderError("prerequisite config root must be an object")
    return data


def _require_config_text(data: dict[str, Any], key_path: tuple[str, ...], label: str) -> str:
    current: Any = data
    for key in key_path:
        if not isinstance(current, dict) or key not in current:
            raise MarkerlessLandmarkProviderError(f"{label} is required")
        current = current[key]
    if not isinstance(current, str) or not current:
        raise MarkerlessLandmarkProviderError(f"{label} is required")
    return current


def _cv2_module(cv2_module: Any | None) -> Any:
    if cv2_module is not None:
        return cv2_module
    try:
        import cv2
    except ImportError as exc:
        raise MarkerlessLandmarkProviderError("OpenCV is required for markerless landmarks") from exc
    return cv2


def _load_dnn_face_net(*, model_path: str | Path, config_path: str | Path, cv2_module: Any) -> Any:
    model = Path(model_path)
    config = Path(config_path)
    if not model.exists():
        raise MarkerlessLandmarkProviderError(f"head ROI model_path is missing: {model}")
    if not config.exists():
        raise MarkerlessLandmarkProviderError(f"head ROI config_path is missing: {config}")
    dnn_module = getattr(cv2_module, "dnn", None)
    reader = getattr(dnn_module, "readNetFromCaffe", None)
    if not callable(reader):
        raise MarkerlessLandmarkProviderError("OpenCV dnn.readNetFromCaffe is required")
    try:
        return reader(str(config), str(model))
    except Exception as exc:
        raise MarkerlessLandmarkProviderError(f"OpenCV DNN model could not be loaded: {exc}") from exc


def _model_point(value: object) -> list[float]:
    if not isinstance(value, list) or len(value) != 3:
        raise MarkerlessLandmarkProviderError("model_point_m must contain three meter values")
    return [_finite_number(item, "model_point_m") for item in value]


def _validate_model_point_geometry(landmarks: list[LandmarkCorrespondence]) -> None:
    points = np.asarray([item.model_point_m for item in landmarks], dtype=np.float64)
    unique_points = {tuple(round(float(value), 9) for value in row) for row in points}
    if len(unique_points) != len(landmarks):
        raise MarkerlessLandmarkProviderError("landmark correspondence geometry must not contain duplicate model points")
    centered = points - points.mean(axis=0)
    if np.linalg.matrix_rank(centered) < 2:
        raise MarkerlessLandmarkProviderError("landmark correspondence geometry must not be collinear")


def _require_bgr_frame(frame: object) -> Any:
    value = np.asarray(frame)
    if value.ndim != 3 or value.shape[2] != 3:
        raise MarkerlessLandmarkProviderError("BGR frame must have shape height x width x 3")
    if value.shape[0] <= 0 or value.shape[1] <= 0:
        raise MarkerlessLandmarkProviderError("BGR frame dimensions must be positive")
    if value.dtype != np.uint8:
        raise MarkerlessLandmarkProviderError("BGR frame must use uint8 pixels")
    return value


def _face_rect_from_roi(roi: object) -> tuple[int, int, int, int]:
    if getattr(roi, "ok", None) is not True:
        raise MarkerlessLandmarkProviderError("ROI evidence must be accepted")
    if getattr(roi, "status", None) != "HeadRoiAccepted":
        raise MarkerlessLandmarkProviderError("ROI status must be HeadRoiAccepted")
    x = _non_negative_integer(getattr(roi, "x", None), "ROI x")
    y = _non_negative_integer(getattr(roi, "y", None), "ROI y")
    width = _positive_integer(getattr(roi, "width", None), "ROI width")
    height = _positive_integer(getattr(roi, "height", None), "ROI height")
    confidence = _finite_number(getattr(roi, "confidence", None), "ROI confidence")
    if confidence < rgb_head_detector.head_roi.MIN_ROI_CONFIDENCE or confidence > 1.0:
        raise MarkerlessLandmarkProviderError("ROI confidence must pass the head ROI gate")
    area_px = _positive_integer(getattr(roi, "area_px", None), "ROI area")
    if area_px != width * height:
        raise MarkerlessLandmarkProviderError("ROI area must match ROI dimensions")
    detector_name = getattr(roi, "detector_name", None)
    if not isinstance(detector_name, str) or not detector_name:
        raise MarkerlessLandmarkProviderError("ROI detector_name is required")
    return (x, y, width, height)


def _first_face_landmarks(landmarks: object) -> list[list[float]]:
    array = np.asarray(landmarks)
    if array.size == 0:
        raise MarkerlessLandmarkProviderError("facemark output is empty")
    if array.ndim == 3 and array.shape[0] >= 1 and array.shape[2] == 2:
        points = array[0]
    elif array.ndim == 3 and array.shape[1] >= 1 and array.shape[2] == 2:
        points = array[:, 0, :]
    elif array.ndim == 2 and array.shape[1] == 2:
        points = array
    else:
        raise MarkerlessLandmarkProviderError("facemark output must contain 2D landmark points")
    result: list[list[float]] = []
    for point in points:
        result.append([
            _finite_number(point[0], "facemark x"),
            _finite_number(point[1], "facemark y"),
        ])
    return result


def _image_point_in_bounds(x_value: object, y_value: object, frame: Any) -> list[float]:
    x_px = _finite_number(x_value, "image landmark x")
    y_px = _finite_number(y_value, "image landmark y")
    height = int(frame.shape[0])
    width = int(frame.shape[1])
    if x_px < 0.0 or y_px < 0.0 or x_px >= float(width) or y_px >= float(height):
        raise MarkerlessLandmarkProviderError("image landmark points must be inside PV image bounds")
    return [x_px, y_px]


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise MarkerlessLandmarkProviderError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise MarkerlessLandmarkProviderError(f"{label} must be finite")
    return number


def _non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MarkerlessLandmarkProviderError(f"{label} must be an integer")
    if value < 0:
        raise MarkerlessLandmarkProviderError(f"{label} must be non-negative")
    return value


def _positive_integer(value: object, label: str) -> int:
    number = _non_negative_integer(value, label)
    if number <= 0:
        raise MarkerlessLandmarkProviderError(f"{label} must be positive")
    return number
