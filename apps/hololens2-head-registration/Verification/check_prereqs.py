#!/usr/bin/env python
"""Fail-fast prerequisite checker for the HoloLens 2 head registration prototype."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse


REQUIRED_CONFIG_KEYS = (
    ("hololens", "ip"),
    ("hololens", "developer_mode"),
    ("hololens", "research_mode"),
    ("hololens", "certificate_trusted"),
    ("device_portal", "url"),
    ("device_portal", "username"),
    ("device_portal", "password_env"),
    ("device_portal", "package_family_name"),
    ("device_portal", "app_id"),
    ("device_portal", "process_image_name"),
    ("device_portal", "install_poll_count"),
    ("upstream", "hl2ss_depth_registration_path"),
    ("calibration", "depth_root"),
    ("streams", "depth_mode"),
    ("streams", "rgb_source"),
    ("streams", "buffer_elements"),
    ("streams", "pv", "width"),
    ("streams", "pv", "height"),
    ("streams", "pv", "framerate"),
    ("streams", "pv", "bitrate"),
    ("streams", "pv", "distortion_coefficients"),
    ("streams", "ahat_bitrate"),
    ("streams", "decoded_format"),
    ("payloads", "pv_payload_mode"),
    ("payloads", "depth_payload_mode"),
    ("detectors", "head_roi_model_path"),
    ("detectors", "head_roi_config_path"),
    ("detectors", "head_roi_detector_name"),
    ("detectors", "input_width"),
    ("detectors", "input_height"),
    ("detectors", "scale_factor"),
    ("detectors", "mean_bgr"),
    ("detectors", "head_margin_ratio"),
    ("landmarks", "provider"),
    ("landmarks", "facemark_model_path"),
    ("assets", "head_model_path"),
    ("assets", "head_model_metadata_path"),
    ("assets", "head_model_landmark_map_path"),
    ("assets", "head_model_unit"),
    ("assets", "head_model_orientation"),
    ("registration", "transform_age_ms"),
    ("registration", "consecutive_pass_frames"),
    ("registration", "min_depth_points"),
    ("registration", "min_model_vertices"),
    ("registration", "max_correspondence_distance_m"),
    ("registration", "max_iteration"),
    ("unity", "host"),
    ("unity", "port"),
    ("unity", "connect_timeout_s"),
    ("display", "w_pc_to_w_hl_matrix4x4"),
    ("session", "session_id"),
    ("session", "output_dir"),
    ("session", "started_at"),
    ("test_data", "outdoor_recording_manifest"),
)

ALLOWED_HEAD_MODEL_UNITS = {"m"}
ALLOWED_HEAD_MODEL_ORIENTATIONS = {"RAS", "LPS"}
ALLOWED_HEAD_MODEL_SUFFIXES = {".obj", ".ply", ".stl"}
ALLOWED_DEPTH_MODES = {"AHAT", "LONG_THROW"}
ALLOWED_RGB_SOURCES = {"PV"}
ALLOWED_DECODED_FORMATS = {"bgr24"}
ALLOWED_PV_PAYLOAD_MODES = {"DECODED", "RAW_PACKED"}
ALLOWED_DEPTH_PAYLOAD_MODES = {"DECODED", "RAW_LONG_THROW", "RAW_AHAT"}
ALLOWED_HEAD_ROI_MODEL_SUFFIXES = {".caffemodel"}
ALLOWED_HEAD_ROI_CONFIG_SUFFIXES = {".prototxt"}
ALLOWED_LANDMARK_PROVIDERS = {"opencv_lbf_68"}
ALLOWED_INITIAL_POSE_SOURCES = {"config", "manual_tcp"}
ALLOWED_FACEMARK_MODEL_SUFFIXES = {".yaml", ".xml"}
ALLOWED_LANDMARK_MAP_SUFFIXES = {".json"}
DEPTH_CALIBRATION_SUBDIRS = {
    "AHAT": "rm_depth_ahat",
    "LONG_THROW": "rm_depth_longthrow",
}
DEPTH_CALIBRATION_FILES = {
    "AHAT": ("uv2xy.bin", "extrinsics.bin", "scale.bin", "alias.bin", "undistort_map.bin", "intrinsics.bin"),
    "LONG_THROW": ("uv2xy.bin", "extrinsics.bin", "scale.bin", "undistort_map.bin", "intrinsics.bin"),
}
REQUIRED_PYTHON_VERSION = (3, 9, 16)
REQUIRED_PYTHON_MODULES = {
    "cv2": "OpenCV is required for markerless solvePnP initialization",
    "numpy": "NumPy is required for registration math",
    "open3d": "Open3D is required for point-to-plane ICP",
}
RECORDING_MANIFEST_PATH = Path(__file__).resolve().with_name("recording_manifest.py")
HEAD_MODEL_ASSET_PATH = Path(__file__).resolve().parents[1] / "RegistrationService" / "head_model_asset.py"
MARKERLESS_LANDMARK_PROVIDER_PATH = (
    Path(__file__).resolve().parents[1] / "RegistrationService" / "markerless_landmark_provider.py"
)


def _load_recording_manifest_module():
    spec = importlib.util.spec_from_file_location("head_registration_recording_manifest", RECORDING_MANIFEST_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load recording manifest validator from {RECORDING_MANIFEST_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_head_model_asset_module():
    spec = importlib.util.spec_from_file_location("head_registration_head_model_asset", HEAD_MODEL_ASSET_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load head model asset validator from {HEAD_MODEL_ASSET_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_head_model_asset"] = module
    spec.loader.exec_module(module)
    return module


def _load_markerless_landmark_provider_module():
    spec = importlib.util.spec_from_file_location(
        "head_registration_markerless_landmark_provider",
        MARKERLESS_LANDMARK_PROVIDER_PATH,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load markerless landmark provider from {MARKERLESS_LANDMARK_PROVIDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_markerless_landmark_provider"] = module
    spec.loader.exec_module(module)
    return module


@dataclass(frozen=True)
class CheckResult:
    key: str
    ok: bool
    message: str


class EnvironmentProbe:
    def current_python_version(self) -> tuple[int, int, int]:
        return (sys.version_info.major, sys.version_info.minor, sys.version_info.micro)

    def conda_exists(self) -> bool:
        return shutil.which("conda") is not None

    def active_conda_environment(self) -> bool:
        return bool(os.environ.get("CONDA_PREFIX"))

    def python_module_exists(self, module_name: str) -> bool:
        return importlib.util.find_spec(module_name) is not None

    def facemark_model_loads(self, path: str | Path) -> bool:
        try:
            _load_markerless_landmark_provider_module().load_opencv_lbf_facemark(model_path=Path(path))
        except Exception:
            return False
        loaded = True
        return loaded

    def command_exists(self, command: str) -> bool:
        return shutil.which(command) is not None

    def path_exists(self, path: str | Path) -> bool:
        return Path(path).exists()

    def environment_variable_exists(self, name: str) -> bool:
        return bool(os.environ.get(name))

    def directory_exists(self, path: str | Path) -> bool:
        return Path(path).is_dir()

    def git_head(self, path: str | Path) -> str | None:
        try:
            completed = subprocess.run(
                ["git", "-C", str(path), "rev-parse", "HEAD"],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0:
            return None
        return completed.stdout.strip()

    def unity_editor_exists(self) -> bool:
        explicit = shutil.which("Unity")
        if explicit:
            return explicit is not None
        hub_root = Path("C:/Program Files/Unity/Hub/Editor")
        if not hub_root.exists():
            return False
        return any(candidate.name == "Unity.exe" for candidate in hub_root.glob("*/Editor/Unity.exe"))

    def visual_studio_uwp_exists(self) -> bool:
        if shutil.which("msbuild"):
            return shutil.which("msbuild") is not None
        vswhere = Path("C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe")
        if not vswhere.exists():
            return False
        try:
            completed = subprocess.run(
                [
                    str(vswhere),
                    "-latest",
                    "-products",
                    "*",
                    "-requires",
                    "Microsoft.VisualStudio.Workload.Universal",
                    "-property",
                    "installationPath",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return completed.returncode == 0 and bool(completed.stdout.strip())


def load_config(path: Path) -> tuple[dict[str, Any] | None, list[CheckResult]]:
    if not path.exists():
        return None, [CheckResult("config.file", False, f"Missing prerequisite config: {path}")]
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except json.JSONDecodeError as exc:
        return None, [CheckResult("config.json", False, f"Invalid JSON in prerequisite config: {exc}")]


def nested_get(config: dict[str, Any], key_path: Iterable[str]) -> Any:
    current: Any = config
    for key in key_path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def dotted_get(config: dict[str, Any], dotted_key: str) -> Any:
    return nested_get(config, dotted_key.split("."))


def validate_config(config: dict[str, Any]) -> list[CheckResult]:
    results: list[CheckResult] = []
    for key_path in REQUIRED_CONFIG_KEYS:
        dotted = ".".join(key_path)
        value = nested_get(config, key_path)
        results.append(CheckResult(f"config.{dotted}", value not in (None, ""), f"{dotted} is required"))

    for boolean_key in (
        ("hololens", "developer_mode"),
        ("hololens", "research_mode"),
        ("hololens", "certificate_trusted"),
    ):
        value = nested_get(config, boolean_key)
        dotted = ".".join(boolean_key)
        results.append(CheckResult(f"config.{dotted}.true", value is True, f"{dotted} must be true"))

    unit = nested_get(config, ("assets", "head_model_unit"))
    results.append(
        CheckResult(
            "config.assets.head_model_unit.allowed",
            unit in ALLOWED_HEAD_MODEL_UNITS,
            "head_model_unit must be m",
        )
    )

    orientation = nested_get(config, ("assets", "head_model_orientation"))
    results.append(
        CheckResult(
            "config.assets.head_model_orientation.allowed",
            orientation in ALLOWED_HEAD_MODEL_ORIENTATIONS,
            "head_model_orientation must be RAS or LPS",
        )
    )
    results.extend(
        [
            _device_portal_url_result(config),
            _non_empty_text_result(config, ("device_portal", "username"), "config.device_portal.username.text"),
            _non_empty_text_result(config, ("device_portal", "password_env"), "config.device_portal.password_env.text"),
            _non_empty_text_result(
                config,
                ("device_portal", "package_family_name"),
                "config.device_portal.package_family_name.text",
            ),
            _non_empty_text_result(config, ("device_portal", "app_id"), "config.device_portal.app_id.text"),
            _non_empty_text_result(
                config,
                ("device_portal", "process_image_name"),
                "config.device_portal.process_image_name.text",
            ),
            _positive_integer_result(
                config,
                ("device_portal", "install_poll_count"),
                "config.device_portal.install_poll_count.positive",
            ),
        ]
    )

    depth_mode = nested_get(config, ("streams", "depth_mode"))
    results.append(
        CheckResult(
            "config.streams.depth_mode.allowed",
            depth_mode in ALLOWED_DEPTH_MODES,
            "streams.depth_mode must be AHAT or LONG_THROW",
        )
    )
    rgb_source = nested_get(config, ("streams", "rgb_source"))
    results.append(
        CheckResult(
            "config.streams.rgb_source.allowed",
            rgb_source in ALLOWED_RGB_SOURCES,
            "streams.rgb_source must be PV",
        )
    )
    decoded_format = nested_get(config, ("streams", "decoded_format"))
    results.append(
        CheckResult(
            "config.streams.decoded_format.allowed",
            decoded_format in ALLOWED_DECODED_FORMATS,
            "streams.decoded_format must be bgr24",
        )
    )
    results.extend(
        [
            _positive_integer_result(config, ("streams", "buffer_elements"), "config.streams.buffer_elements.positive"),
            _positive_integer_result(config, ("streams", "pv", "width"), "config.streams.pv.width.positive"),
            _positive_integer_result(config, ("streams", "pv", "height"), "config.streams.pv.height.positive"),
            _positive_integer_result(config, ("streams", "pv", "framerate"), "config.streams.pv.framerate.positive"),
            _positive_integer_result(config, ("streams", "pv", "bitrate"), "config.streams.pv.bitrate.positive"),
            _positive_integer_result(config, ("streams", "ahat_bitrate"), "config.streams.ahat_bitrate.positive"),
            _distortion_result(config),
        ]
    )
    pv_payload_mode = nested_get(config, ("payloads", "pv_payload_mode"))
    results.append(
        CheckResult(
            "config.payloads.pv_payload_mode.allowed",
            pv_payload_mode in ALLOWED_PV_PAYLOAD_MODES,
            "payloads.pv_payload_mode must be DECODED or RAW_PACKED",
        )
    )
    depth_payload_mode = nested_get(config, ("payloads", "depth_payload_mode"))
    results.append(
        CheckResult(
            "config.payloads.depth_payload_mode.allowed",
            depth_payload_mode in ALLOWED_DEPTH_PAYLOAD_MODES,
            "payloads.depth_payload_mode must be DECODED, RAW_LONG_THROW, or RAW_AHAT",
        )
    )
    results.append(
        CheckResult(
            "config.payloads.depth_payload_mode.compatible",
            _depth_payload_mode_matches_stream(depth_payload_mode, depth_mode),
            "raw depth payload mode must match streams.depth_mode",
        )
    )

    model_path = nested_get(config, ("assets", "head_model_path"))
    suffix_ok = isinstance(model_path, str) and Path(model_path).suffix.lower() in ALLOWED_HEAD_MODEL_SUFFIXES
    results.append(
        CheckResult(
            "config.assets.head_model_path.suffix",
            suffix_ok,
            "head_model_path must end with .obj, .ply, or .stl",
        )
    )
    results.extend(
        [
            _non_empty_text_result(
                config,
                ("detectors", "head_roi_detector_name"),
                "config.detectors.head_roi_detector_name.text",
            ),
            _positive_integer_result(config, ("detectors", "input_width"), "config.detectors.input_width.positive"),
            _positive_integer_result(config, ("detectors", "input_height"), "config.detectors.input_height.positive"),
            _positive_number_result(config, ("detectors", "scale_factor"), "config.detectors.scale_factor.positive"),
            _number_list_result(
                config,
                ("detectors", "mean_bgr"),
                "config.detectors.mean_bgr.valid",
                allowed_lengths={3},
            ),
            _non_negative_number_result(
                config,
                ("detectors", "head_margin_ratio"),
                "config.detectors.head_margin_ratio.non_negative",
            ),
            _non_negative_integer_result(
                config,
                ("registration", "transform_age_ms"),
                "config.registration.transform_age_ms.non_negative",
            ),
            _positive_integer_result(
                config,
                ("registration", "consecutive_pass_frames"),
                "config.registration.consecutive_pass_frames.positive",
            ),
            _positive_integer_result(
                config,
                ("registration", "min_depth_points"),
                "config.registration.min_depth_points.positive",
            ),
            _positive_integer_result(
                config,
                ("registration", "min_model_vertices"),
                "config.registration.min_model_vertices.positive",
            ),
            _positive_number_result(
                config,
                ("registration", "max_correspondence_distance_m"),
                "config.registration.max_correspondence_distance_m.positive",
            ),
            _positive_integer_result(
                config,
                ("registration", "max_iteration"),
                "config.registration.max_iteration.positive",
            ),
            *_initial_pose_source_results(config),
            _non_empty_text_result(config, ("unity", "host"), "config.unity.host.text"),
            _tcp_port_result(config),
            _positive_number_result(config, ("unity", "connect_timeout_s"), "config.unity.connect_timeout_s.positive"),
            _matrix4x4_result(config),
            _non_empty_text_result(config, ("session", "session_id"), "config.session.session_id.text"),
            _non_empty_text_result(config, ("session", "started_at"), "config.session.started_at.text"),
        ]
    )

    detector_model_path = nested_get(config, ("detectors", "head_roi_model_path"))
    detector_model_suffix_ok = (
        isinstance(detector_model_path, str)
        and Path(detector_model_path).suffix.lower() in ALLOWED_HEAD_ROI_MODEL_SUFFIXES
    )
    results.append(
        CheckResult(
            "config.detectors.head_roi_model_path.suffix",
            detector_model_suffix_ok,
            "head_roi_model_path must end with .caffemodel",
        )
    )

    detector_config_path = nested_get(config, ("detectors", "head_roi_config_path"))
    detector_config_suffix_ok = (
        isinstance(detector_config_path, str)
        and Path(detector_config_path).suffix.lower() in ALLOWED_HEAD_ROI_CONFIG_SUFFIXES
    )
    results.append(
        CheckResult(
            "config.detectors.head_roi_config_path.suffix",
            detector_config_suffix_ok,
            "head_roi_config_path must end with .prototxt",
        )
    )

    landmark_provider = nested_get(config, ("landmarks", "provider"))
    results.append(
        CheckResult(
            "config.landmarks.provider.allowed",
            landmark_provider in ALLOWED_LANDMARK_PROVIDERS,
            "landmarks.provider must be opencv_lbf_68",
        )
    )

    facemark_model_path = nested_get(config, ("landmarks", "facemark_model_path"))
    facemark_model_suffix_ok = (
        isinstance(facemark_model_path, str)
        and Path(facemark_model_path).suffix.lower() in ALLOWED_FACEMARK_MODEL_SUFFIXES
    )
    results.append(
        CheckResult(
            "config.landmarks.facemark_model_path.suffix",
            facemark_model_suffix_ok,
            "facemark_model_path must end with .yaml or .xml",
        )
    )

    landmark_map_path = nested_get(config, ("assets", "head_model_landmark_map_path"))
    landmark_map_suffix_ok = (
        isinstance(landmark_map_path, str)
        and Path(landmark_map_path).suffix.lower() in ALLOWED_LANDMARK_MAP_SUFFIXES
    )
    results.append(
        CheckResult(
            "config.assets.head_model_landmark_map_path.suffix",
            landmark_map_suffix_ok,
            "head_model_landmark_map_path must end with .json",
        )
    )

    return results


def _non_empty_text_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    return CheckResult(result_key, isinstance(value, str) and value != "", f"{dotted} must be non-empty text")


def _device_portal_url_result(config: dict[str, Any]) -> CheckResult:
    value = nested_get(config, ("device_portal", "url"))
    parsed = urlparse(value) if isinstance(value, str) else None
    ok = parsed is not None and parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    return CheckResult(
        "config.device_portal.url.valid",
        ok,
        "device_portal.url must be an http or https URL",
    )


def _non_negative_integer_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = not isinstance(value, bool) and isinstance(value, int) and value >= 0
    return CheckResult(result_key, ok, f"{dotted} must be a non-negative integer")


def _positive_integer_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = not isinstance(value, bool) and isinstance(value, int) and value > 0
    return CheckResult(result_key, ok, f"{dotted} must be a positive integer")


def _non_negative_number_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = _is_finite_number(value) and float(value) >= 0.0
    return CheckResult(result_key, ok, f"{dotted} must be a non-negative number")


def _positive_number_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = _is_finite_number(value) and float(value) > 0.0
    return CheckResult(result_key, ok, f"{dotted} must be a positive number")


def _distortion_result(config: dict[str, Any]) -> CheckResult:
    return _number_list_result(
        config,
        ("streams", "pv", "distortion_coefficients"),
        "config.streams.pv.distortion_coefficients.valid",
        allowed_lengths={4, 5, 8, 12, 14},
    )


def _number_list_result(
    config: dict[str, Any],
    key_path: tuple[str, ...],
    result_key: str,
    *,
    allowed_lengths: set[int],
) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = isinstance(value, list) and len(value) in allowed_lengths and all(_is_finite_number(item) for item in value)
    return CheckResult(result_key, ok, f"{dotted} must be numeric with an allowed length")


def _tcp_port_result(config: dict[str, Any]) -> CheckResult:
    return _tcp_port_key_result(config, ("unity", "port"), "config.unity.port.range")


def _tcp_port_key_result(config: dict[str, Any], key_path: tuple[str, ...], result_key: str) -> CheckResult:
    dotted = ".".join(key_path)
    value = nested_get(config, key_path)
    ok = not isinstance(value, bool) and isinstance(value, int) and 1 <= value <= 65535
    return CheckResult(result_key, ok, f"{dotted} must be in range 1..65535")


def _initial_pose_source_results(config: dict[str, Any]) -> list[CheckResult]:
    source = nested_get(config, ("registration", "initial_pose_source"))
    results: list[CheckResult] = []
    if source is not None:
        results.append(
            CheckResult(
                "config.registration.initial_pose_source.allowed",
                source in ALLOWED_INITIAL_POSE_SOURCES,
                "registration.initial_pose_source must be config or manual_tcp",
            )
        )
    if source == "manual_tcp":
        results.extend(_manual_initial_pose_transport_results(config))
    return results


def _manual_initial_pose_transport_results(config: dict[str, Any]) -> list[CheckResult]:
    return [
        _non_empty_text_result(
            config,
            ("manual_initial_pose_transport", "listen_host"),
            "config.manual_initial_pose_transport.listen_host.text",
        ),
        _non_empty_text_result(
            config,
            ("manual_initial_pose_transport", "pc_host"),
            "config.manual_initial_pose_transport.pc_host.text",
        ),
        _tcp_port_key_result(
            config,
            ("manual_initial_pose_transport", "pc_port"),
            "config.manual_initial_pose_transport.pc_port.range",
        ),
        _positive_number_result(
            config,
            ("manual_initial_pose_transport", "connect_timeout_s"),
            "config.manual_initial_pose_transport.connect_timeout_s.positive",
        ),
        _positive_number_result(
            config,
            ("manual_initial_pose_transport", "receive_timeout_s"),
            "config.manual_initial_pose_transport.receive_timeout_s.positive",
        ),
        _positive_integer_result(
            config,
            ("manual_initial_pose_transport", "max_payload_bytes"),
            "config.manual_initial_pose_transport.max_payload_bytes.positive",
        ),
    ]


def _matrix4x4_result(config: dict[str, Any]) -> CheckResult:
    value = nested_get(config, ("display", "w_pc_to_w_hl_matrix4x4"))
    ok = (
        isinstance(value, list)
        and len(value) == 4
        and all(isinstance(row, list) and len(row) == 4 and all(_is_finite_number(item) for item in row) for row in value)
        and float(value[3][3]) != 0.0
    )
    return CheckResult(
        "config.display.w_pc_to_w_hl_matrix4x4.valid",
        ok,
        "display.w_pc_to_w_hl_matrix4x4 must be a finite homogeneous 4x4 matrix",
    )


def _depth_payload_mode_matches_stream(depth_payload_mode: object, depth_mode: object) -> bool:
    if depth_payload_mode == "DECODED":
        return depth_mode in ALLOWED_DEPTH_MODES
    if depth_payload_mode == "RAW_LONG_THROW":
        return depth_mode == "LONG_THROW"
    if depth_payload_mode == "RAW_AHAT":
        return depth_mode == "AHAT"
    return False


def _is_finite_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value))


def _probe_directory_exists(probe: EnvironmentProbe, path: str | Path) -> bool:
    checker = getattr(probe, "directory_exists", None)
    if callable(checker):
        return bool(checker(path))
    return False


def load_lock(path: Path | None) -> tuple[dict[str, Any] | None, list[CheckResult]]:
    if path is None:
        return None, []
    if not path.exists():
        return None, [CheckResult("upstream.lock.file", False, f"Missing upstream lock file: {path}")]
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except json.JSONDecodeError as exc:
        return None, [CheckResult("upstream.lock.json", False, f"Invalid JSON in upstream lock: {exc}")]


def validate_upstream_lock(
    config: dict[str, Any],
    lock: dict[str, Any],
    probe: EnvironmentProbe,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    repositories = lock.get("repositories")
    if not isinstance(repositories, list):
        return [CheckResult("upstream.lock.repositories", False, "upstream lock requires repositories list")]

    for repo in repositories:
        if not isinstance(repo, dict):
            results.append(CheckResult("upstream.lock.repository", False, "repository entry must be an object"))
            continue
        name = repo.get("name")
        config_key = repo.get("config_key")
        expected_head = repo.get("expected_head")
        if not name or not config_key or not expected_head:
            results.append(
                CheckResult(
                    "upstream.lock.repository.fields",
                    False,
                    "repository entry requires name, config_key, and expected_head",
                )
            )
            continue
        upstream_path = dotted_get(config, config_key)
        if not isinstance(upstream_path, str) or not upstream_path:
            results.append(
                CheckResult(
                    f"upstream.{name}.path",
                    False,
                    f"Missing upstream path config for {name}: {config_key}",
                )
            )
            continue
        actual_head = probe.git_head(upstream_path)
        results.append(
            CheckResult(
                f"upstream.{name}.commit",
                actual_head == expected_head,
                f"{name} expected commit {expected_head}, actual {actual_head or 'unavailable'}",
            )
        )
    return results


def validate_depth_calibration_paths(
    *,
    depth_root: str,
    depth_mode: str,
    probe: EnvironmentProbe,
) -> list[CheckResult]:
    results = [
        CheckResult(
            "path.calibration.depth_root",
            probe.path_exists(depth_root),
            f"Missing HoloLens depth calibration root: {depth_root}",
        )
    ]
    if depth_mode not in ALLOWED_DEPTH_MODES:
        return results
    calibration_dir = Path(depth_root) / DEPTH_CALIBRATION_SUBDIRS[depth_mode]
    for filename in DEPTH_CALIBRATION_FILES[depth_mode]:
        key = Path(filename).stem
        file_path = calibration_dir / filename
        results.append(
            CheckResult(
                f"path.calibration.depth.{key}",
                probe.path_exists(file_path),
                f"Missing {depth_mode} HoloLens depth calibration file: {file_path}",
            )
        )
    return results


def run_checks(
    config_path: Path,
    probe: EnvironmentProbe | None = None,
    lock_path: Path | None = Path("apps/hololens2-head-registration/Verification/upstream.lock.json"),
) -> dict[str, Any]:
    probe = probe or EnvironmentProbe()
    results: list[CheckResult] = [
        CheckResult("tool.unity", probe.unity_editor_exists(), "Unity Editor with UWP/HoloLens Build Support is required"),
        CheckResult("tool.visual_studio_uwp", probe.visual_studio_uwp_exists(), "Visual Studio 2022 UWP/MSBuild tooling is required"),
        CheckResult("tool.cmake", probe.command_exists("cmake"), "CMake is required"),
        CheckResult("tool.conda", probe.conda_exists(), "Conda is required for the Python 3.9.16 RegistrationService environment"),
        CheckResult(
            "python.version",
            probe.current_python_version() == REQUIRED_PYTHON_VERSION,
            "Python 3.9.16 is required for RegistrationService",
        ),
        CheckResult(
            "python.conda_environment",
            probe.active_conda_environment(),
            "RegistrationService must run from an active conda environment",
        ),
    ]
    for module_name, message in REQUIRED_PYTHON_MODULES.items():
        results.append(CheckResult(f"python.{module_name}", probe.python_module_exists(module_name), message))

    config, config_results = load_config(config_path)
    results.extend(config_results)
    if config is not None:
        results.extend(validate_config(config))
        upstream_path = nested_get(config, ("upstream", "hl2ss_depth_registration_path"))
        calibration_depth_root = nested_get(config, ("calibration", "depth_root"))
        depth_mode = nested_get(config, ("streams", "depth_mode"))
        detector_model_path = nested_get(config, ("detectors", "head_roi_model_path"))
        detector_config_path = nested_get(config, ("detectors", "head_roi_config_path"))
        facemark_model_path = nested_get(config, ("landmarks", "facemark_model_path"))
        head_model_path = nested_get(config, ("assets", "head_model_path"))
        head_model_metadata_path = nested_get(config, ("assets", "head_model_metadata_path"))
        head_model_landmark_map_path = nested_get(config, ("assets", "head_model_landmark_map_path"))
        session_output_dir = nested_get(config, ("session", "output_dir"))
        session_id = nested_get(config, ("session", "session_id"))
        manifest_path = nested_get(config, ("test_data", "outdoor_recording_manifest"))
        if isinstance(upstream_path, str):
            results.append(
                CheckResult(
                    "path.upstream.hl2ss_depth_registration",
                    probe.path_exists(upstream_path),
                    f"Missing HL2SS-Depth-Registration fork: {upstream_path}",
                )
            )
        if isinstance(calibration_depth_root, str) and isinstance(depth_mode, str):
            results.extend(
                validate_depth_calibration_paths(
                    depth_root=calibration_depth_root,
                    depth_mode=depth_mode,
                    probe=probe,
                )
            )
        if isinstance(detector_model_path, str):
            results.append(
                CheckResult(
                    "path.detectors.head_roi_model",
                    probe.path_exists(detector_model_path),
                    f"Missing head ROI detector model: {detector_model_path}",
                )
            )
        if isinstance(detector_config_path, str):
            results.append(
                CheckResult(
                    "path.detectors.head_roi_config",
                    probe.path_exists(detector_config_path),
                    f"Missing head ROI detector config: {detector_config_path}",
                )
            )
        if isinstance(facemark_model_path, str):
            results.append(
                CheckResult(
                    "path.landmarks.facemark_model",
                    probe.path_exists(facemark_model_path),
                    f"Missing markerless facemark model: {facemark_model_path}",
                )
            )
            results.append(
                CheckResult(
                    "landmarks.facemark_model.loadable",
                    probe.facemark_model_loads(facemark_model_path),
                    f"Markerless facemark model is not loadable by OpenCV LBF: {facemark_model_path}",
                )
            )
        if isinstance(head_model_path, str):
            results.append(
                CheckResult(
                    "path.assets.head_model",
                    probe.path_exists(head_model_path),
                    f"Missing head model asset: {head_model_path}",
                )
            )
        if isinstance(head_model_landmark_map_path, str):
            map_exists = probe.path_exists(head_model_landmark_map_path)
            results.append(
                CheckResult(
                    "path.assets.head_model_landmark_map",
                    map_exists,
                    f"Missing head model landmark map: {head_model_landmark_map_path}",
                )
            )
            try:
                _load_markerless_landmark_provider_module().validate_landmark_correspondence_file(
                    Path(head_model_landmark_map_path)
                )
                map_ok = True
                map_message = "Head model landmark correspondence map is valid"
            except Exception as exc:
                map_ok = False
                map_message = f"Invalid head model landmark correspondence map: {exc}"
            results.append(
                CheckResult(
                    "landmarks.correspondence.valid",
                    map_ok,
                    map_message,
                )
            )
        if isinstance(head_model_metadata_path, str):
            results.append(
                CheckResult(
                    "path.assets.head_model_metadata",
                    probe.path_exists(head_model_metadata_path),
                    f"Missing head model metadata: {head_model_metadata_path}",
                )
            )
            if isinstance(head_model_path, str):
                try:
                    _load_head_model_asset_module().validate_head_model_asset(
                        asset_path=Path(head_model_path),
                        metadata_path=Path(head_model_metadata_path),
                    )
                    metadata_ok = True
                    metadata_message = "Head model metadata is valid"
                except Exception as exc:
                    metadata_ok = False
                    metadata_message = f"Invalid head model metadata: {exc}"
                results.append(
                    CheckResult(
                        "head_model.metadata.valid",
                        metadata_ok,
                        metadata_message,
                    )
                )
        if isinstance(session_output_dir, str):
            results.append(
                CheckResult(
                    "path.session.output_dir",
                    _probe_directory_exists(probe, session_output_dir),
                    f"Missing field session output directory: {session_output_dir}",
                )
            )
        device_password_env = nested_get(config, ("device_portal", "password_env"))
        if isinstance(device_password_env, str):
            results.append(
                CheckResult(
                    "device_portal.password_env.present",
                    probe.environment_variable_exists(device_password_env),
                    f"Device Portal password environment variable is required: {device_password_env}",
                )
            )
        if isinstance(manifest_path, str):
            manifest_exists = probe.path_exists(manifest_path)
            results.append(
                CheckResult(
                    "path.test_data.outdoor_recording_manifest",
                    manifest_exists,
                    f"Missing real outdoor RGB/depth manifest: {manifest_path}",
                )
            )
            if manifest_exists:
                manifest_report = _load_recording_manifest_module().validate_manifest_file(Path(manifest_path))
                results.append(
                    CheckResult(
                        "test_data.outdoor_recording_manifest.valid",
                        bool(manifest_report.get("ok")),
                        "Invalid real outdoor RGB/depth manifest: "
                        + "; ".join(manifest_report.get("errors", [])),
                    )
                )
                if bool(manifest_report.get("ok")) and isinstance(session_id, str):
                    session_report = _load_recording_manifest_module().validate_manifest_file(
                        Path(manifest_path),
                        expected_session_id=session_id,
                    )
                    results.append(
                        CheckResult(
                            "test_data.outdoor_recording_manifest.session_id",
                            bool(session_report.get("ok")),
                            "Real outdoor recording manifest session_id must match config.session.session_id: "
                            + "; ".join(session_report.get("errors", [])),
                        )
                    )
                if bool(manifest_report.get("ok")) and isinstance(depth_mode, str):
                    depth_mode_report = _load_recording_manifest_module().validate_manifest_file(
                        Path(manifest_path),
                        expected_depth_mode=depth_mode,
                    )
                    results.append(
                        CheckResult(
                            "test_data.outdoor_recording_manifest.depth_mode",
                            bool(depth_mode_report.get("ok")),
                            "Real outdoor recording manifest depth mode must match config.streams.depth_mode: "
                            + "; ".join(depth_mode_report.get("errors", [])),
                        )
                    )
        lock, lock_results = load_lock(lock_path)
        results.extend(lock_results)
        if lock is not None:
            results.extend(validate_upstream_lock(config, lock, probe))

    failures = [result for result in results if not result.ok]
    return {
        "ok": not failures,
        "checked": [result.__dict__ for result in results],
        "missing": [result.__dict__ for result in failures],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check HoloLens 2 head registration prerequisites.")
    parser.add_argument(
        "--config",
        default="apps/hololens2-head-registration/Verification/prereqs.local.json",
        help="Path to local prerequisite config. Do not commit secrets or device-specific local config.",
    )
    parser.add_argument(
        "--lock",
        default="apps/hololens2-head-registration/Verification/upstream.lock.json",
        help="Path to upstream source lock file.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args()

    report = run_checks(Path(args.config), lock_path=Path(args.lock))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if report["ok"] else "FAIL"
        print(f"Prerequisite check: {status}")
        for item in report["missing"]:
            print(f"- {item['key']}: {item['message']}")
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
