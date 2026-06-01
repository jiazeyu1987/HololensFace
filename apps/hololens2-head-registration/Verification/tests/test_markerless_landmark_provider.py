from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROVIDER_PATH = ROOT / "RegistrationService" / "markerless_landmark_provider.py"
FIELD_INPUTS_PATH = ROOT / "RegistrationService" / "field_session_inputs.py"
RGB_HEAD_DETECTOR_PATH = ROOT / "RegistrationService" / "rgb_head_detector.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


markerless_landmark_provider = load_module("markerless_landmark_provider", PROVIDER_PATH)
field_session_inputs = load_module("markerless_landmark_inputs", FIELD_INPUTS_PATH)
rgb_head_detector = load_module("markerless_landmark_rgb_head_detector", RGB_HEAD_DETECTOR_PATH)


class FakeRoiDetector:
    def __init__(self, result: object) -> None:
        self.result = result
        self.calls: list[tuple[object, object, object]] = []

    def detect_markerless_head_roi(self, frame_bgr: object, net: object, config: object) -> object:
        self.calls.append((frame_bgr, net, config))
        return self.result


class BBoxOnlyRoi:
    x = 24
    y = 32
    width = 120
    height = 140


class FakeFacemark:
    def __init__(self, retval: bool, landmarks: object) -> None:
        self.retval = retval
        self.landmarks = landmarks
        self.calls: list[tuple[object, object]] = []

    def fit(self, frame_bgr: object, faces: object) -> tuple[bool, object]:
        self.calls.append((frame_bgr, faces))
        return self.retval, self.landmarks


class LoadedDnnNet:
    pass


class LoadedFacemark(FakeFacemark):
    def __init__(self) -> None:
        super().__init__(True, facemark_landmarks())
        self.loaded_path: str | None = None

    def loadModel(self, path: str) -> None:
        self.loaded_path = path


class Cv2FaceModule:
    def __init__(self, facemark: LoadedFacemark) -> None:
        self.facemark = facemark

    def createFacemarkLBF(self) -> LoadedFacemark:
        return self.facemark


class Cv2DnnModule:
    def __init__(self, net: LoadedDnnNet) -> None:
        self.net = net
        self.read_calls: list[tuple[str, str]] = []

    def readNetFromCaffe(self, config: str, model: str) -> LoadedDnnNet:
        self.read_calls.append((config, model))
        return self.net


class Cv2Module:
    def __init__(self) -> None:
        self.net = LoadedDnnNet()
        self.facemark = LoadedFacemark()
        self.dnn = Cv2DnnModule(self.net)
        self.face = Cv2FaceModule(self.facemark)


def correspondence_file(root: Path) -> Path:
    path = root / "landmark_correspondence.json"
    path.write_text(
        json.dumps(
            {
                "source": "opencv_lbf_68",
                "unit": "m",
                "coordinate_frame": "MODEL",
                "landmarks": [
                    {"index": 0, "label": "a", "model_point_m": [0.0, 0.0, 0.0]},
                    {"index": 1, "label": "b", "model_point_m": [0.01, 0.0, 0.0]},
                    {"index": 2, "label": "c", "model_point_m": [0.0, 0.01, 0.0]},
                    {"index": 3, "label": "d", "model_point_m": [0.0, 0.0, 0.01]},
                    {"index": 4, "label": "e", "model_point_m": [0.01, 0.01, 0.0]},
                    {"index": 5, "label": "f", "model_point_m": [0.01, 0.0, 0.01]},
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def detector_config() -> object:
    return rgb_head_detector.DnnHeadRoiDetectorConfig(
        detector_name="opencv_dnn_face_head",
        input_width=300,
        input_height=300,
        scale_factor=1.0,
        mean_bgr=(104.0, 177.0, 123.0),
        head_margin_ratio=0.0,
    )


def roi_result() -> object:
    return rgb_head_detector.head_roi.HeadRoiResult(
        ok=True,
        status="HeadRoiAccepted",
        x=24,
        y=32,
        width=120,
        height=140,
        confidence=0.92,
        area_px=16800,
        detector_name="opencv_dnn_face_head",
    )


def facemark_landmarks() -> np.ndarray:
    landmarks = np.zeros((1, 68, 2), dtype=np.float32)
    for index in range(6):
        landmarks[0, index, 0] = 10.0 + index
        landmarks[0, index, 1] = 20.0 + index * 2.0
    return landmarks


class MarkerlessLandmarkProviderTests(unittest.TestCase):
    def test_provider_emits_markerless_landmark_evidence_from_roi_and_facemark(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            correspondence_path = correspondence_file(root)
            roi_detector = FakeRoiDetector(roi_result())
            facemark = FakeFacemark(True, facemark_landmarks())
            provider = markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                    field_session_inputs_module=field_session_inputs,
                    roi_detector=roi_detector,
                    roi_detector_net=object(),
                    roi_detector_config=detector_config(),
                    facemark=facemark,
                    correspondence_path=correspondence_path,
                )
            )
            frame_bgr = np.zeros((240, 320, 3), dtype=np.uint8)

            evidence = provider.detect_markerless_landmarks(frame_bgr, rgb_frame=object())

        self.assertIs(provider.field_session_source_token, field_session_inputs.FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN)
        self.assertEqual(1, len(roi_detector.calls))
        self.assertEqual(frame_bgr.shape, roi_detector.calls[0][0].shape)
        self.assertEqual(1, len(facemark.calls))
        self.assertEqual([(24, 32, 120, 140)], facemark.calls[0][1])
        self.assertFalse(evidence.marker_points_used)
        self.assertEqual(6, len(evidence.model_points_m))
        self.assertEqual([[0.0, 0.0, 0.0], [0.01, 0.0, 0.0]], evidence.model_points_m[:2])
        self.assertEqual([[10.0, 20.0], [11.0, 22.0]], evidence.image_points_px[:2])

    def test_provider_rejects_missing_correspondence_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            provider_config = markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                field_session_inputs_module=field_session_inputs,
                roi_detector=FakeRoiDetector(roi_result()),
                roi_detector_net=object(),
                roi_detector_config=detector_config(),
                facemark=FakeFacemark(True, facemark_landmarks()),
                correspondence_path=root / "missing.json",
            )

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "correspondence"):
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(provider_config)

    def test_provider_rejects_failed_facemark_fit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            provider = markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                    field_session_inputs_module=field_session_inputs,
                    roi_detector=FakeRoiDetector(roi_result()),
                    roi_detector_net=object(),
                    roi_detector_config=detector_config(),
                    facemark=FakeFacemark(False, None),
                    correspondence_path=correspondence_file(root),
                )
            )

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "facemark"):
                provider.detect_markerless_landmarks(np.zeros((240, 320, 3), dtype=np.uint8), rgb_frame=object())

    def test_provider_rejects_landmarks_outside_pv_image_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            landmarks = facemark_landmarks()
            landmarks[0, 2, 0] = 321.0
            provider = markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                    field_session_inputs_module=field_session_inputs,
                    roi_detector=FakeRoiDetector(roi_result()),
                    roi_detector_net=object(),
                    roi_detector_config=detector_config(),
                    facemark=FakeFacemark(True, landmarks),
                    correspondence_path=correspondence_file(root),
                )
            )

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "image bounds"):
                provider.detect_markerless_landmarks(np.zeros((240, 320, 3), dtype=np.uint8), rgb_frame=object())

    def test_provider_rejects_invalid_correspondence_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            path = root / "bad.json"
            path.write_text(
                json.dumps(
                    {
                        "source": "opencv_lbf_68",
                        "unit": "mm",
                        "coordinate_frame": "MODEL",
                        "landmarks": [],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "unit"):
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(
                    markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                        field_session_inputs_module=field_session_inputs,
                        roi_detector=FakeRoiDetector(roi_result()),
                        roi_detector_net=object(),
                        roi_detector_config=detector_config(),
                        facemark=FakeFacemark(True, facemark_landmarks()),
                        correspondence_path=path,
                    )
                )

    def test_provider_rejects_mismatched_source_and_degenerate_model_points(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            bad_source_path = root / "bad_source.json"
            bad_source_path.write_text(
                json.dumps(
                    {
                        "source": "unrelated_landmark_model",
                        "unit": "m",
                        "coordinate_frame": "MODEL",
                        "landmarks": [
                            {"index": 0, "model_point_m": [0.0, 0.0, 0.0]},
                            {"index": 1, "model_point_m": [0.01, 0.0, 0.0]},
                            {"index": 2, "model_point_m": [0.0, 0.01, 0.0]},
                            {"index": 3, "model_point_m": [0.0, 0.0, 0.01]},
                            {"index": 4, "model_point_m": [0.01, 0.01, 0.0]},
                            {"index": 5, "model_point_m": [0.01, 0.0, 0.01]},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "source"):
                markerless_landmark_provider.load_landmark_correspondence_file(bad_source_path)

            degenerate_path = root / "degenerate.json"
            degenerate_path.write_text(
                json.dumps(
                    {
                        "source": "opencv_lbf_68",
                        "unit": "m",
                        "coordinate_frame": "MODEL",
                        "landmarks": [
                            {"index": 0, "model_point_m": [0.0, 0.0, 0.0]},
                            {"index": 1, "model_point_m": [0.01, 0.0, 0.0]},
                            {"index": 2, "model_point_m": [0.02, 0.0, 0.0]},
                            {"index": 3, "model_point_m": [0.03, 0.0, 0.0]},
                            {"index": 4, "model_point_m": [0.04, 0.0, 0.0]},
                            {"index": 5, "model_point_m": [0.05, 0.0, 0.0]},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "geometry"):
                markerless_landmark_provider.load_landmark_correspondence_file(degenerate_path)

    def test_provider_rejects_bbox_only_roi_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            provider = markerless_landmark_provider.OpenCvMarkerlessLandmarkProvider(
                markerless_landmark_provider.OpenCvMarkerlessLandmarkProviderConfig(
                    field_session_inputs_module=field_session_inputs,
                    roi_detector=FakeRoiDetector(BBoxOnlyRoi()),
                    roi_detector_net=object(),
                    roi_detector_config=detector_config(),
                    facemark=FakeFacemark(True, facemark_landmarks()),
                    correspondence_path=correspondence_file(root),
                )
            )

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "ROI"):
                provider.detect_markerless_landmarks(np.zeros((240, 320, 3), dtype=np.uint8), rgb_frame=object())

    def test_provider_can_be_built_from_prerequisite_config_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dnn_model = root / "face.caffemodel"
            dnn_config = root / "deploy.prototxt"
            facemark_model = root / "lbfmodel.yaml"
            landmark_map = correspondence_file(root)
            dnn_model.write_text("model", encoding="utf-8")
            dnn_config.write_text("config", encoding="utf-8")
            facemark_model.write_text("facemark", encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "detectors": {
                            "head_roi_model_path": str(dnn_model),
                            "head_roi_config_path": str(dnn_config),
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(facemark_model),
                        },
                        "assets": {"head_model_landmark_map_path": str(landmark_map)},
                    }
                ),
                encoding="utf-8",
            )
            cv2_module = Cv2Module()

            provider = markerless_landmark_provider.open_cv_markerless_landmark_provider_from_prereq_config(
                config_path=config_path,
                field_session_inputs_module=field_session_inputs,
                cv2_module=cv2_module,
                roi_detector=rgb_head_detector,
                roi_detector_config=detector_config(),
            )

        self.assertIs(provider.field_session_source_token, field_session_inputs.FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN)
        self.assertEqual([(str(dnn_config), str(dnn_model))], cv2_module.dnn.read_calls)
        self.assertEqual(str(facemark_model), cv2_module.facemark.loaded_path)

    def test_provider_config_builder_rejects_missing_required_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "missing-prereqs.json"
            config_path.write_text(json.dumps({"landmarks": {"provider": "opencv_lbf_68"}}), encoding="utf-8")

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "detectors"):
                markerless_landmark_provider.open_cv_markerless_landmark_provider_from_prereq_config(
                    config_path=config_path,
                    field_session_inputs_module=field_session_inputs,
                    cv2_module=Cv2Module(),
                    roi_detector=rgb_head_detector,
                    roi_detector_config=detector_config(),
                )

    def test_provider_config_builder_requires_explicit_roi_detector(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dnn_model = root / "face.caffemodel"
            dnn_config = root / "deploy.prototxt"
            facemark_model = root / "lbfmodel.yaml"
            landmark_map = correspondence_file(root)
            dnn_model.write_text("model", encoding="utf-8")
            dnn_config.write_text("config", encoding="utf-8")
            facemark_model.write_text("facemark", encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "detectors": {
                            "head_roi_model_path": str(dnn_model),
                            "head_roi_config_path": str(dnn_config),
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(facemark_model),
                        },
                        "assets": {"head_model_landmark_map_path": str(landmark_map)},
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(markerless_landmark_provider.MarkerlessLandmarkProviderError, "roi_detector"):
                markerless_landmark_provider.open_cv_markerless_landmark_provider_from_prereq_config(
                    config_path=config_path,
                    field_session_inputs_module=field_session_inputs,
                    cv2_module=Cv2Module(),
                    roi_detector=None,
                    roi_detector_config=detector_config(),
                )


if __name__ == "__main__":
    unittest.main()
