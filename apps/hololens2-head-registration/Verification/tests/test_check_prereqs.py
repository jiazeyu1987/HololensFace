from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "check_prereqs.py"
SPEC = importlib.util.spec_from_file_location("check_prereqs", SCRIPT_PATH)
check_prereqs = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["check_prereqs"] = check_prereqs
SPEC.loader.exec_module(check_prereqs)


def real_recording_manifest() -> dict:
    return {
        "session_id": "outdoor-001",
        "capture_type": "real_hololens2",
        "markerless": True,
        "uses_marker_points": False,
        "device": {
            "model": "HoloLens 2",
            "research_mode": True,
            "developer_mode": True,
            "depth_modes": ["AHAT"],
        },
        "environment": {
            "location_type": "outdoor",
            "distance_m": 1.0,
            "illumination": "overcast daylight",
            "occlusion": "none",
            "subject_posture": "standing",
        },
        "streams": {
            "rgb": {"path": "rgb/index.json", "frame_count": 120},
            "depth": {"path": "depth/index.json", "frame_count": 120, "unit": "m"},
            "pose": {"path": "pose/index.json", "frame_count": 120},
        },
        "head_model": {"path": "models/subject_head.ply", "unit": "m", "orientation": "RAS"},
        "evidence": {"operator": "research-tech", "recorded_at": "2026-05-31T20:00:00+08:00"},
    }


def write_recording_files(root: Path, manifest: dict) -> None:
    for stream in manifest["streams"].values():
        stream_path = root / stream["path"]
        stream_path.parent.mkdir(parents=True, exist_ok=True)
        stream_path.write_text("[]", encoding="utf-8")
    model_path = root / manifest["head_model"]["path"]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text("ply\n", encoding="utf-8")


def write_head_model_metadata(root: Path, model: Path) -> Path:
    metadata = root / "subject_head.metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "asset_path": str(model),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    return metadata


def write_depth_calibration_files(root: Path, depth_mode: str = "AHAT") -> Path:
    directory_name = "rm_depth_ahat" if depth_mode == "AHAT" else "rm_depth_longthrow"
    directory = root / "calibration" / directory_name
    directory.mkdir(parents=True, exist_ok=True)
    required = ["uv2xy.bin", "extrinsics.bin", "scale.bin", "undistort_map.bin", "intrinsics.bin"]
    if depth_mode == "AHAT":
        required.append("alias.bin")
    for name in required:
        (directory / name).write_bytes(b"calibration")
    return root / "calibration"


def write_landmark_map(root: Path) -> Path:
    path = root / "subject_landmark_map.json"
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


class FakeProbe:
    def __init__(
        self,
        *,
        tools_ok: bool = True,
        conda_ok: bool = True,
        active_conda: bool = True,
        python_version: tuple[int, int, int] = (3, 9, 16),
        python_modules: dict[str, bool] | None = None,
        existing_paths: set[str] | None = None,
        directory_paths: set[str] | None = None,
        git_heads: dict[str, str] | None = None,
        unloadable_facemark_paths: set[str] | None = None,
        environment_variables: set[str] | None = None,
    ) -> None:
        self.tools_ok = tools_ok
        self.conda_ok = conda_ok
        self.active_conda = active_conda
        self.python_version = python_version
        self.python_modules = python_modules or {"cv2": True, "numpy": True, "open3d": True}
        self.existing_paths = existing_paths or set()
        self.directory_paths = directory_paths or self.existing_paths
        self.git_heads = git_heads or {}
        self.unloadable_facemark_paths = unloadable_facemark_paths or set()
        self.environment_variables = environment_variables or set()

    def unity_editor_exists(self) -> bool:
        return self.tools_ok

    def visual_studio_uwp_exists(self) -> bool:
        return self.tools_ok

    def command_exists(self, command: str) -> bool:
        return self.tools_ok and command == "cmake"

    def conda_exists(self) -> bool:
        return self.conda_ok

    def active_conda_environment(self) -> bool:
        return self.active_conda

    def current_python_version(self) -> tuple[int, int, int]:
        return self.python_version

    def path_exists(self, path: str | Path) -> bool:
        return str(path) in self.existing_paths

    def directory_exists(self, path: str | Path) -> bool:
        return str(path) in self.directory_paths

    def git_head(self, path: str | Path) -> str | None:
        return self.git_heads.get(str(path))

    def python_module_exists(self, module_name: str) -> bool:
        return self.python_modules.get(module_name, False)

    def facemark_model_loads(self, path: str | Path) -> bool:
        path_text = str(path)
        return path_text in self.existing_paths and path_text not in self.unloadable_facemark_paths

    def environment_variable_exists(self, name: str) -> bool:
        return name in self.environment_variables


class CheckPrereqsTests(unittest.TestCase):
    def test_missing_config_fails_fast_with_exact_reasons(self) -> None:
        report = check_prereqs.run_checks(Path("does-not-exist.json"), FakeProbe(tools_ok=False))

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("tool.unity", missing_keys)
        self.assertIn("tool.visual_studio_uwp", missing_keys)
        self.assertIn("tool.cmake", missing_keys)
        self.assertIn("config.file", missing_keys)

    def test_complete_config_and_existing_paths_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            detector_model = root / "face.caffemodel"
            detector_config = root / "deploy.prototxt"
            facemark_model = root / "lbfmodel.yaml"
            session_dir = root / "field-session"
            upstream.mkdir()
            session_dir.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            detector_model.write_text("model-bytes", encoding="utf-8")
            detector_config.write_text("net {}", encoding="utf-8")
            facemark_model.write_text("facemark-model", encoding="utf-8")
            calibration_root = write_depth_calibration_files(root, "AHAT")
            landmark_map = write_landmark_map(root)
            model_metadata = write_head_model_metadata(root, model)
            manifest_data = real_recording_manifest()
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "device_portal": {
                            "url": "https://192.168.1.100",
                            "username": "operator",
                            "password_env": "HL2_DEVICE_PORTAL_PASSWORD",
                            "package_family_name": "DrMa.MarkerlessHeadRegistration_abc",
                            "app_id": "App",
                            "process_image_name": "MarkerlessHeadRegistration.exe",
                            "install_poll_count": 20,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "calibration": {"depth_root": str(calibration_root)},
                        "streams": {
                            "depth_mode": "AHAT",
                            "rgb_source": "PV",
                            "buffer_elements": 60,
                            "pv": {
                                "width": 1280,
                                "height": 720,
                                "framerate": 30,
                                "bitrate": 5000000,
                                "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
                            },
                            "ahat_bitrate": 8000000,
                            "decoded_format": "bgr24",
                        },
                        "payloads": {"pv_payload_mode": "DECODED", "depth_payload_mode": "DECODED"},
                        "detectors": {
                            "head_roi_model_path": str(detector_model),
                            "head_roi_config_path": str(detector_config),
                            "head_roi_detector_name": "opencv_dnn_face_head",
                            "input_width": 300,
                            "input_height": 300,
                            "scale_factor": 1.0,
                            "mean_bgr": [104.0, 177.0, 123.0],
                            "head_margin_ratio": 0.15,
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(facemark_model),
                        },
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(model_metadata),
                            "head_model_landmark_map_path": str(landmark_map),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "registration": {
                            "transform_age_ms": 120,
                            "consecutive_pass_frames": 3,
                            "min_depth_points": 1500,
                            "min_model_vertices": 1500,
                            "max_correspondence_distance_m": 0.05,
                            "max_iteration": 40,
                        },
                        "unity": {"host": "127.0.0.1", "port": 9001, "connect_timeout_s": 0.25},
                        "display": {
                            "w_pc_to_w_hl_matrix4x4": [
                                [1.0, 0.0, 0.0, 0.0],
                                [0.0, 1.0, 0.0, 0.0],
                                [0.0, 0.0, 1.0, 0.0],
                                [0.0, 0.0, 0.0, 1.0],
                            ]
                        },
                        "session": {
                            "session_id": "outdoor-001",
                            "output_dir": str(session_dir),
                            "started_at": "2026-06-01T08:00:00+08:00",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={
                        str(upstream),
                        str(model),
                        str(model_metadata),
                        str(manifest),
                        str(detector_model),
                        str(detector_config),
                        str(facemark_model),
                        str(landmark_map),
                        str(session_dir),
                        str(calibration_root),
                        str(calibration_root / "rm_depth_ahat" / "uv2xy.bin"),
                        str(calibration_root / "rm_depth_ahat" / "extrinsics.bin"),
                        str(calibration_root / "rm_depth_ahat" / "scale.bin"),
                        str(calibration_root / "rm_depth_ahat" / "undistort_map.bin"),
                        str(calibration_root / "rm_depth_ahat" / "intrinsics.bin"),
                        str(calibration_root / "rm_depth_ahat" / "alias.bin"),
                    },
                    environment_variables={"HL2_DEVICE_PORTAL_PASSWORD"},
                ),
                lock_path=None,
            )

        self.assertTrue(report["ok"], report)
        self.assertEqual([], report["missing"])

    def test_success_requires_real_transform_inputs_not_empty_success_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "bad.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "",
                            "developer_mode": False,
                            "research_mode": True,
                            "certificate_trusted": False,
                        },
                        "upstream": {"hl2ss_depth_registration_path": ""},
                        "assets": {
                            "head_model_path": "head.txt",
                            "head_model_unit": "mm",
                            "head_model_orientation": "UNKNOWN",
                        },
                        "test_data": {"outdoor_recording_manifest": ""},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True))

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("config.hololens.ip", missing_keys)
        self.assertIn("config.hololens.developer_mode.true", missing_keys)
        self.assertIn("config.hololens.certificate_trusted.true", missing_keys)
        self.assertIn("config.streams.depth_mode", missing_keys)
        self.assertIn("config.assets.head_model_unit.allowed", missing_keys)
        self.assertIn("config.assets.head_model_orientation.allowed", missing_keys)
        self.assertIn("config.assets.head_model_path.suffix", missing_keys)

    def test_field_session_runtime_config_is_required_and_validated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "bad-field-runtime.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "calibration": {"depth_root": str(root / "calibration")},
                        "streams": {
                            "depth_mode": "AHAT",
                            "rgb_source": "PV",
                            "buffer_elements": 60,
                            "pv": {
                                "width": 1280,
                                "height": 720,
                                "framerate": 30,
                                "bitrate": 5000000,
                                "distortion_coefficients": [0.0],
                            },
                            "ahat_bitrate": 8000000,
                            "decoded_format": "bgr24",
                        },
                        "payloads": {"pv_payload_mode": "JPEG", "depth_payload_mode": "RAW_LONG_THROW"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.caffemodel"),
                            "head_roi_config_path": str(root / "deploy.prototxt"),
                            "head_roi_detector_name": "",
                            "input_width": 0,
                            "input_height": 300,
                            "scale_factor": 0.0,
                            "mean_bgr": [104.0, "bad", 123.0],
                            "head_margin_ratio": -0.1,
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(root / "lbfmodel.yaml"),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_landmark_map_path": str(root / "subject_landmark_map.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "registration": {
                            "transform_age_ms": -1,
                            "consecutive_pass_frames": 0,
                            "min_depth_points": 0,
                            "min_model_vertices": 0,
                            "max_correspondence_distance_m": 0.0,
                            "max_iteration": 0,
                        },
                        "unity": {"host": "", "port": 70000, "connect_timeout_s": 0.0},
                        "display": {"w_pc_to_w_hl_matrix4x4": [[1.0, 0.0, 0.0, 0.0]]},
                        "session": {"session_id": "", "output_dir": "", "started_at": ""},
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True), lock_path=None)

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("config.payloads.pv_payload_mode.allowed", missing_keys)
        self.assertIn("config.payloads.depth_payload_mode.compatible", missing_keys)
        self.assertIn("config.streams.pv.distortion_coefficients.valid", missing_keys)
        self.assertIn("config.detectors.input_width.positive", missing_keys)
        self.assertIn("config.detectors.scale_factor.positive", missing_keys)
        self.assertIn("config.detectors.mean_bgr.valid", missing_keys)
        self.assertIn("config.detectors.head_margin_ratio.non_negative", missing_keys)
        self.assertIn("config.registration.transform_age_ms.non_negative", missing_keys)
        self.assertIn("config.registration.consecutive_pass_frames.positive", missing_keys)
        self.assertIn("config.unity.port.range", missing_keys)
        self.assertIn("config.display.w_pc_to_w_hl_matrix4x4.valid", missing_keys)
        self.assertIn("config.session.session_id.text", missing_keys)

    def test_invalid_depth_mode_is_rejected_by_prereq_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "bad-depth-mode.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "streams": {"depth_mode": "SHORT_THROW"},
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True), lock_path=None)

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("config.streams.depth_mode.allowed", missing_keys)

    def test_depth_calibration_files_are_required_for_selected_depth_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            calibration_root = root / "calibration"
            config_path = root / "missing-calibration.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "calibration": {"depth_root": str(calibration_root)},
                        "streams": {"depth_mode": "AHAT"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.caffemodel"),
                            "head_roi_config_path": str(root / "deploy.prototxt"),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(tools_ok=True, existing_paths={str(calibration_root)}),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("path.calibration.depth.uv2xy", missing_keys)
        self.assertIn("path.calibration.depth.alias", missing_keys)

    def test_detector_model_files_are_required_for_rgb_head_roi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "missing-detector.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "streams": {"depth_mode": "AHAT"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.caffemodel"),
                            "head_roi_config_path": str(root / "deploy.prototxt"),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True), lock_path=None)

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("path.detectors.head_roi_model", missing_keys)
        self.assertIn("path.detectors.head_roi_config", missing_keys)

    def test_landmark_provider_files_are_required_and_validated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            bad_map = root / "bad_landmark_map.json"
            bad_map.write_text(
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
            config_path = root / "missing-landmarks.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "streams": {"depth_mode": "AHAT"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.caffemodel"),
                            "head_roi_config_path": str(root / "deploy.prototxt"),
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(root / "missing_lbf.yaml"),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_landmark_map_path": str(bad_map),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(tools_ok=True, existing_paths={str(bad_map)}),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("path.landmarks.facemark_model", missing_keys)
        self.assertIn("landmarks.correspondence.valid", missing_keys)

    def test_facemark_model_must_be_loadable_by_opencv_lbf(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            facemark_model = root / "lbfmodel.yaml"
            facemark_model.write_text("not-a-valid-lbf-model", encoding="utf-8")
            landmark_map = write_landmark_map(root)
            config_path = root / "bad-facemark.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "calibration": {"depth_root": str(root / "calibration")},
                        "streams": {"depth_mode": "AHAT"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.caffemodel"),
                            "head_roi_config_path": str(root / "deploy.prototxt"),
                        },
                        "landmarks": {
                            "provider": "opencv_lbf_68",
                            "facemark_model_path": str(facemark_model),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_landmark_map_path": str(landmark_map),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={str(facemark_model), str(landmark_map)},
                    unloadable_facemark_paths={str(facemark_model)},
                ),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("landmarks.facemark_model.loadable", missing_keys)

    def test_detector_model_and_config_suffixes_are_required_for_rgb_head_roi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "bad-detector-suffix.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "streams": {"depth_mode": "AHAT"},
                        "detectors": {
                            "head_roi_model_path": str(root / "face.bin"),
                            "head_roi_config_path": str(root / "deploy.txt"),
                        },
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True), lock_path=None)

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("config.detectors.head_roi_model_path.suffix", missing_keys)
        self.assertIn("config.detectors.head_roi_config_path.suffix", missing_keys)

    def test_upstream_lock_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            upstream.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            model_metadata = write_head_model_metadata(root, model)
            manifest_data = real_recording_manifest()
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(model_metadata),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            lock_path = root / "upstream.lock.json"
            lock_path.write_text(
                json.dumps(
                    {
                        "repositories": [
                            {
                                "name": "HL2SS-Depth-Registration",
                                "config_key": "upstream.hl2ss_depth_registration_path",
                                "expected_head": "expected",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={str(upstream), str(model), str(model_metadata), str(manifest)},
                    git_heads={str(upstream): "actual"},
                ),
                lock_path=lock_path,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("upstream.HL2SS-Depth-Registration.commit", missing_keys)

    def test_manifest_without_backing_files_fails_prereq_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            upstream.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            model_metadata = write_head_model_metadata(root, model)
            manifest.write_text(json.dumps(real_recording_manifest()), encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(model_metadata),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={str(upstream), str(model), str(model_metadata), str(manifest)},
                ),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("test_data.outdoor_recording_manifest.valid", missing_keys)

    def test_recording_manifest_session_id_must_match_config_session_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            manifest = root / "outdoor_manifest.json"
            manifest_data = real_recording_manifest()
            manifest_data["session_id"] = "old-recording-session"
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            session_dir = root / "field-session"
            session_dir.mkdir()
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "session": {
                            "session_id": "outdoor-001",
                            "output_dir": str(session_dir),
                            "started_at": "2026-06-01T08:00:00+08:00",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )

            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(tools_ok=True, existing_paths={str(manifest), str(session_dir)}),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("test_data.outdoor_recording_manifest.session_id", missing_keys)

    def test_recording_manifest_depth_mode_must_match_config_depth_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            manifest = root / "outdoor_manifest.json"
            manifest_data = real_recording_manifest()
            manifest_data["device"]["depth_modes"] = ["LONG_THROW"]
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            session_dir = root / "field-session"
            session_dir.mkdir()
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "streams": {"depth_mode": "AHAT"},
                        "session": {
                            "session_id": "outdoor-001",
                            "output_dir": str(session_dir),
                            "started_at": "2026-06-01T08:00:00+08:00",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )

            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(tools_ok=True, existing_paths={str(manifest), str(session_dir)}),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("test_data.outdoor_recording_manifest.depth_mode", missing_keys)

    def test_python_runtime_modules_are_required_for_registration_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            upstream.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            model_metadata = write_head_model_metadata(root, model)
            manifest_data = real_recording_manifest()
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(model_metadata),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    python_modules={"cv2": True, "numpy": True, "open3d": False},
                    existing_paths={str(upstream), str(model), str(model_metadata), str(manifest)},
                ),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("python.open3d", missing_keys)

    def test_head_model_metadata_is_required_and_validated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            upstream.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            manifest_data = real_recording_manifest()
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            bad_metadata = root / "subject_head.metadata.json"
            bad_metadata.write_text(
                json.dumps(
                    {
                        "asset_path": str(model),
                        "unit": "mm",
                        "orientation": "RAS",
                        "coordinate_frame": "MODEL",
                        "scale_to_m": 1.0,
                        "source": "subject scan",
                    }
                ),
                encoding="utf-8",
            )
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(bad_metadata),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={str(upstream), str(model), str(bad_metadata), str(manifest)},
                ),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("head_model.metadata.valid", missing_keys)

    def test_missing_head_model_metadata_reports_semantic_metadata_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            upstream = root / "HL2SS-Depth-Registration"
            model = root / "subject_head.ply"
            manifest = root / "outdoor_manifest.json"
            missing_metadata = root / "missing.metadata.json"
            upstream.mkdir()
            model.write_text("ply\n", encoding="utf-8")
            manifest_data = real_recording_manifest()
            write_recording_files(root, manifest_data)
            manifest.write_text(json.dumps(manifest_data), encoding="utf-8")
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                        "assets": {
                            "head_model_path": str(model),
                            "head_model_metadata_path": str(missing_metadata),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )
            report = check_prereqs.run_checks(
                config_path,
                FakeProbe(
                    tools_ok=True,
                    existing_paths={str(upstream), str(model), str(manifest)},
                ),
                lock_path=None,
            )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("path.assets.head_model_metadata", missing_keys)
        self.assertIn("head_model.metadata.valid", missing_keys)

    def test_registration_service_requires_python_3916_conda_environment(self) -> None:
        report = check_prereqs.run_checks(
            Path("does-not-exist.json"),
            FakeProbe(tools_ok=True, conda_ok=False, active_conda=False, python_version=(3, 12, 10)),
            lock_path=None,
        )

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("tool.conda", missing_keys)
        self.assertIn("python.version", missing_keys)
        self.assertIn("python.conda_environment", missing_keys)

    def test_device_portal_config_and_password_environment_are_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "bad-device-portal.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {
                            "ip": "192.168.1.100",
                            "developer_mode": True,
                            "research_mode": True,
                            "certificate_trusted": True,
                        },
                        "device_portal": {
                            "url": "192.168.1.100",
                            "username": "",
                            "password_env": "HL2_DEVICE_PORTAL_PASSWORD",
                            "package_family_name": "",
                            "app_id": "",
                            "process_image_name": "",
                            "install_poll_count": 0,
                        },
                        "upstream": {"hl2ss_depth_registration_path": str(root / "HL2SS-Depth-Registration")},
                        "streams": {"depth_mode": "AHAT"},
                        "assets": {
                            "head_model_path": str(root / "subject_head.ply"),
                            "head_model_metadata_path": str(root / "subject_head.metadata.json"),
                            "head_model_unit": "m",
                            "head_model_orientation": "RAS",
                        },
                        "test_data": {"outdoor_recording_manifest": str(root / "outdoor_manifest.json")},
                    }
                ),
                encoding="utf-8",
            )

            report = check_prereqs.run_checks(config_path, FakeProbe(tools_ok=True), lock_path=None)

        self.assertFalse(report["ok"])
        missing_keys = {item["key"] for item in report["missing"]}
        self.assertIn("config.device_portal.url.valid", missing_keys)
        self.assertIn("config.device_portal.username.text", missing_keys)
        self.assertIn("device_portal.password_env.present", missing_keys)
        self.assertIn("config.device_portal.package_family_name.text", missing_keys)
        self.assertIn("config.device_portal.app_id.text", missing_keys)
        self.assertIn("config.device_portal.process_image_name.text", missing_keys)
        self.assertIn("config.device_portal.install_poll_count.positive", missing_keys)

    def test_initial_pose_source_must_be_known_when_present(self) -> None:
        results = check_prereqs.validate_config({"registration": {"initial_pose_source": "auto"}})

        missing_keys = {item.key for item in results if not item.ok}
        self.assertIn("config.registration.initial_pose_source.allowed", missing_keys)

    def test_manual_tcp_initial_pose_source_requires_receiver_transport_fields(self) -> None:
        results = check_prereqs.validate_config(
            {
                "registration": {"initial_pose_source": "manual_tcp"},
                "manual_initial_pose_transport": {
                    "listen_host": "",
                    "pc_host": "",
                    "pc_port": 70000,
                    "connect_timeout_s": 0.0,
                    "receive_timeout_s": 0.0,
                    "max_payload_bytes": 0,
                },
            }
        )

        missing_keys = {item.key for item in results if not item.ok}
        self.assertIn("config.manual_initial_pose_transport.listen_host.text", missing_keys)
        self.assertIn("config.manual_initial_pose_transport.pc_host.text", missing_keys)
        self.assertIn("config.manual_initial_pose_transport.pc_port.range", missing_keys)
        self.assertIn("config.manual_initial_pose_transport.connect_timeout_s.positive", missing_keys)
        self.assertIn("config.manual_initial_pose_transport.receive_timeout_s.positive", missing_keys)
        self.assertIn("config.manual_initial_pose_transport.max_payload_bytes.positive", missing_keys)

    def test_manual_initial_pose_transport_sender_fields_do_not_require_receiver_without_manual_tcp(self) -> None:
        results = check_prereqs.validate_config(
            {
                "manual_initial_pose_transport": {
                    "pc_host": "192.168.1.10",
                    "pc_port": 38110,
                    "connect_timeout_s": 0.5,
                }
            }
        )

        missing_keys = {item.key for item in results if not item.ok}
        self.assertNotIn("config.manual_initial_pose_transport.listen_host.text", missing_keys)
        self.assertNotIn("config.manual_initial_pose_transport.receive_timeout_s.positive", missing_keys)
        self.assertNotIn("config.manual_initial_pose_transport.max_payload_bytes.positive", missing_keys)


if __name__ == "__main__":
    unittest.main()
