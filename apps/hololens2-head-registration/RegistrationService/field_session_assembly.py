"""Assemble production FieldSession boundaries from a local prerequisite config."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
CHECK_PREREQS_PATH = ROOT / "Verification" / "check_prereqs.py"
SESSION_RUNNER_PATH = ROOT / "RegistrationService" / "session_runner.py"
HL2SS_CALIBRATION_PATH = ROOT / "RegistrationService" / "hl2ss_calibration.py"
HL2SS_PAYLOAD_DECODER_PATH = ROOT / "RegistrationService" / "hl2ss_payload_decoder.py"
RGB_HEAD_DETECTOR_PATH = ROOT / "RegistrationService" / "rgb_head_detector.py"
MARKERLESS_LANDMARK_PROVIDER_PATH = ROOT / "RegistrationService" / "markerless_landmark_provider.py"
MANUAL_INITIAL_POSE_TRANSPORT_PATH = ROOT / "RegistrationService" / "manual_initial_pose_transport.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check_prereqs = _load_module("head_registration_check_prereqs_for_field_assembly", CHECK_PREREQS_PATH)
session_runner = _load_module("head_registration_session_runner_for_field_assembly", SESSION_RUNNER_PATH)
service = session_runner.service
hl2ss_stream = session_runner.hl2ss_stream
hl2ss_calibration = _load_module("head_registration_hl2ss_calibration_for_field_assembly", HL2SS_CALIBRATION_PATH)
hl2ss_payload_decoder = _load_module(
    "head_registration_hl2ss_payload_decoder_for_field_assembly",
    HL2SS_PAYLOAD_DECODER_PATH,
)
rgb_head_detector = _load_module("head_registration_rgb_head_detector_for_field_assembly", RGB_HEAD_DETECTOR_PATH)
markerless_landmark_provider = _load_module(
    "head_registration_markerless_landmark_provider_for_field_assembly",
    MARKERLESS_LANDMARK_PROVIDER_PATH,
)
manual_initial_pose_transport = _load_module(
    "head_registration_manual_initial_pose_transport_for_field_assembly",
    MANUAL_INITIAL_POSE_TRANSPORT_PATH,
)
field_session_inputs = session_runner.field_session_inputs
unity_transport = session_runner.unity_display_adapter.unity_transport
session_evidence = session_runner.session_evidence
stream_metrics = hl2ss_stream.stream_metrics
field_session_inputs.attach_hl2ss_stream_module(hl2ss_stream)


class FieldSessionAssemblyError(ValueError):
    """Raised when FieldSession boundaries cannot be assembled from explicit evidence."""


@dataclass(frozen=True)
class FieldSessionComponents:
    service_app: object
    stream_session: object
    frame_input_builder: object
    display_mapping_provider: object
    unity_sender: object
    evidence_writer: object
    depth_metrics_recorder: object
    evidence_mode: str


def build_field_session_components_from_prereq_config(
    *,
    config_path: str | Path,
    preflight_probe: object | None = None,
    lock_path: str | Path | None = Path("apps/hololens2-head-registration/Verification/upstream.lock.json"),
    hl2ss_module_loader: Callable[[Path], object] | None = None,
    hl2ss_3dcv_loader: Callable[[Path], object] | None = None,
    cv2_module: object | None = None,
    depth_decoder: object | None = None,
    pv_image_decoder: object | None = None,
    manual_initial_pose_receiver_factory: Callable[[object], object] | None = None,
) -> FieldSessionComponents:
    path = Path(config_path)
    _run_preflight(path, preflight_probe=preflight_probe, lock_path=lock_path)
    config = _load_config(path)
    evidence_mode = _assembly_evidence_mode(
        preflight_probe=preflight_probe,
        lock_path=lock_path,
        hl2ss_module_loader=hl2ss_module_loader,
        hl2ss_3dcv_loader=hl2ss_3dcv_loader,
        cv2_module=cv2_module,
        depth_decoder=depth_decoder,
        pv_image_decoder=pv_image_decoder,
        manual_initial_pose_receiver_factory=manual_initial_pose_receiver_factory,
    )

    stream_config = hl2ss_stream.stream_config_from_prereq_config(path)
    modules = _load_hl2ss_modules(stream_config.upstream_root, hl2ss_module_loader)
    hl2ss_3dcv = _load_hl2ss_3dcv(stream_config.upstream_root, hl2ss_3dcv_loader)

    stream_session = hl2ss_stream.HL2SSStreamSession(config=stream_config, modules=modules)
    calibration = hl2ss_calibration.load_depth_calibration_for_decoder(
        hl2ss_calibration.HL2SSDepthCalibrationConfig(
            hl2ss_module=modules.hl2ss,
            hl2ss_3dcv_module=hl2ss_3dcv,
            calibration_root=_required_text(config, ("calibration", "depth_root"), "calibration.depth_root"),
            depth_mode=stream_config.depth_mode,
        )
    )
    payload_decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
        hl2ss_payload_decoder.HoloLensPayloadDecoderConfig(
            hl2ss_module=modules.hl2ss,
            hl2ss_3dcv_module=hl2ss_3dcv,
            pv_payload_mode=_required_text(config, ("payloads", "pv_payload_mode"), "payloads.pv_payload_mode"),
            depth_payload_mode=_required_text(config, ("payloads", "depth_payload_mode"), "payloads.depth_payload_mode"),
            depth_mode=stream_config.depth_mode,
            pv_width=stream_config.pv_width,
            pv_height=stream_config.pv_height,
            depth_scale=calibration.normalization_scale,
            depth_intrinsics=calibration.depth_intrinsics,
            depth_decoder=depth_decoder,
            pv_image_decoder=pv_image_decoder,
        )
    )
    detector_config = _roi_detector_config(config)
    landmark_provider = markerless_landmark_provider.open_cv_markerless_landmark_provider_from_prereq_config(
        config_path=path,
        field_session_inputs_module=field_session_inputs,
        roi_detector=rgb_head_detector,
        roi_detector_config=detector_config,
        cv2_module=cv2_module,
    )
    manual_initial_pose = _manual_initial_pose_from_config(
        config,
        receiver_factory=manual_initial_pose_receiver_factory,
    )
    frame_input_builder = field_session_inputs.HoloLensFrameInputBuilder(
        field_session_inputs.HoloLensFrameInputBuilderConfig(
            depth_intrinsics=None,
            depth_scale_to_m=1.0,
            detector_net=landmark_provider.config.roi_detector_net,
            detector_config=detector_config,
            head_model_asset_path=_required_text(config, ("assets", "head_model_path"), "assets.head_model_path"),
            head_model_metadata_path=_required_text(
                config,
                ("assets", "head_model_metadata_path"),
                "assets.head_model_metadata_path",
            ),
            landmark_provider=landmark_provider,
            camera_matrix=None,
            distortion_coefficients=_number_list(
                config,
                ("streams", "pv", "distortion_coefficients"),
                "streams.pv.distortion_coefficients",
            ),
            marker_points_used=False,
            transform_age_ms=_required_integer(
                config,
                ("registration", "transform_age_ms"),
                "registration.transform_age_ms",
            ),
            consecutive_pass_frames=_required_integer(
                config,
                ("registration", "consecutive_pass_frames"),
                "registration.consecutive_pass_frames",
            ),
            min_depth_points=_required_integer(
                config,
                ("registration", "min_depth_points"),
                "registration.min_depth_points",
            ),
            min_model_vertices=_required_integer(
                config,
                ("registration", "min_model_vertices"),
                "registration.min_model_vertices",
            ),
            max_correspondence_distance_m=_required_number(
                config,
                ("registration", "max_correspondence_distance_m"),
                "registration.max_correspondence_distance_m",
            ),
            max_iteration=_required_integer(
                config,
                ("registration", "max_iteration"),
                "registration.max_iteration",
            ),
            open3d_module=None,
            manual_initial_pose=manual_initial_pose,
            payload_decoder=payload_decoder,
        )
    )
    display_mapping_provider = field_session_inputs.HoloLensDisplayMappingProvider(
        w_pc_to_w_hl_matrix4x4=_matrix4x4(
            config,
            ("display", "w_pc_to_w_hl_matrix4x4"),
            "display.w_pc_to_w_hl_matrix4x4",
        ),
        spatial_input_module=modules.hl2ss,
    )
    unity_sender = unity_transport.UnityTcpSender(
        unity_transport.UnityConnectionConfig(
            host=_required_text(config, ("unity", "host"), "unity.host"),
            port=_required_integer(config, ("unity", "port"), "unity.port"),
            connect_timeout_s=_required_number(config, ("unity", "connect_timeout_s"), "unity.connect_timeout_s"),
        )
    )
    session_id = _required_text(config, ("session", "session_id"), "session.session_id")
    evidence_writer = session_evidence.SessionEvidenceWriter.start(
        session_dir=_required_text(config, ("session", "output_dir"), "session.output_dir"),
        session_id=session_id,
        started_at=_required_text(config, ("session", "started_at"), "session.started_at"),
        recording_manifest=_required_text(
            config,
            ("test_data", "outdoor_recording_manifest"),
            "test_data.outdoor_recording_manifest",
        ),
    )
    return FieldSessionComponents(
        service_app=service.RegistrationService(),
        stream_session=stream_session,
        frame_input_builder=frame_input_builder,
        display_mapping_provider=display_mapping_provider,
        unity_sender=unity_sender,
        evidence_writer=evidence_writer,
        depth_metrics_recorder=stream_metrics.StreamMetricsRecorder(
            session_id=session_id,
            stream_id=f"HL2SS_{stream_config.depth_mode}",
        ),
        evidence_mode=evidence_mode,
    )


def _run_preflight(path: Path, *, preflight_probe: object | None, lock_path: str | Path | None) -> None:
    try:
        report = check_prereqs.run_checks(
            path,
            probe=preflight_probe,
            lock_path=Path(lock_path) if lock_path is not None else None,
        )
    except Exception as exc:
        raise FieldSessionAssemblyError(f"prerequisites could not be checked: {exc}") from exc
    if not report.get("ok"):
        missing = report.get("missing", [])
        keys = [item.get("key", "unknown") for item in missing if isinstance(item, dict)]
        raise FieldSessionAssemblyError("prerequisites are missing: " + ", ".join(keys))


def _load_config(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FieldSessionAssemblyError(f"prerequisite config is missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FieldSessionAssemblyError(f"prerequisite config JSON is invalid: {exc}") from exc
    if not isinstance(data, dict):
        raise FieldSessionAssemblyError("prerequisite config root must be an object")
    return data


def _assembly_evidence_mode(
    *,
    preflight_probe: object | None,
    lock_path: str | Path | None,
    hl2ss_module_loader: Callable[[Path], object] | None,
    hl2ss_3dcv_loader: Callable[[Path], object] | None,
    cv2_module: object | None,
    depth_decoder: object | None,
    pv_image_decoder: object | None,
    manual_initial_pose_receiver_factory: Callable[[object], object] | None,
) -> str:
    injected_boundary = any(
        value is not None
        for value in (
            preflight_probe,
            hl2ss_module_loader,
            hl2ss_3dcv_loader,
            cv2_module,
            depth_decoder,
            pv_image_decoder,
            manual_initial_pose_receiver_factory,
        )
    )
    if injected_boundary or lock_path is None:
        return "UnitBoundary"
    return "FieldSession"


def _load_hl2ss_modules(upstream_root: Path, loader: Callable[[Path], object] | None) -> object:
    try:
        return loader(upstream_root) if loader is not None else hl2ss_stream.load_hl2ss_modules(upstream_root)
    except Exception as exc:
        raise FieldSessionAssemblyError(f"HL2SS modules cannot be loaded: {exc}") from exc


def _load_hl2ss_3dcv(upstream_root: Path, loader: Callable[[Path], object] | None) -> object:
    if loader is not None:
        try:
            return loader(upstream_root)
        except Exception as exc:
            raise FieldSessionAssemblyError(f"HL2SS 3D CV module cannot be loaded: {exc}") from exc
    module_path = upstream_root / "viewer" / "hl2ss_3dcv.py"
    if not module_path.is_file():
        raise FieldSessionAssemblyError(f"HL2SS 3D CV module is missing: {module_path}")
    try:
        return _load_module("hl2ss_3dcv", module_path)
    except Exception as exc:
        raise FieldSessionAssemblyError(f"HL2SS 3D CV module cannot be loaded: {exc}") from exc


def _roi_detector_config(config: dict[str, Any]) -> object:
    return rgb_head_detector.DnnHeadRoiDetectorConfig(
        detector_name=_required_text(
            config,
            ("detectors", "head_roi_detector_name"),
            "detectors.head_roi_detector_name",
        ),
        input_width=_required_integer(config, ("detectors", "input_width"), "detectors.input_width"),
        input_height=_required_integer(config, ("detectors", "input_height"), "detectors.input_height"),
        scale_factor=_required_number(config, ("detectors", "scale_factor"), "detectors.scale_factor"),
        mean_bgr=tuple(
            _number_list(
                config,
                ("detectors", "mean_bgr"),
                "detectors.mean_bgr",
                expected_length=3,
            )
        ),
        head_margin_ratio=_required_number(
            config,
            ("detectors", "head_margin_ratio"),
            "detectors.head_margin_ratio",
        ),
    )


def _manual_initial_pose_from_config(
    config: dict[str, Any],
    *,
    receiver_factory: Callable[[object], object] | None,
) -> object | None:
    source = _optional_text(config, ("registration", "initial_pose_source"), "registration.initial_pose_source")
    if source == "manual_tcp":
        return _manual_initial_pose_from_tcp(config, receiver_factory=receiver_factory)
    if source is not None and source != "config":
        raise FieldSessionAssemblyError("registration.initial_pose_source must be manual_tcp or config")
    section = config.get("initial_pose")
    if section is None:
        if source == "config":
            raise FieldSessionAssemblyError("initial_pose is required when registration.initial_pose_source is config")
        return None
    if not isinstance(section, dict):
        raise FieldSessionAssemblyError("initial_pose must be an object")
    mode = _required_text(config, ("initial_pose", "mode"), "initial_pose.mode")
    if mode != "ManualCoarseAlignment":
        raise FieldSessionAssemblyError("initial_pose.mode must be ManualCoarseAlignment")
    try:
        evidence = field_session_inputs.registration_pipeline.solve_pnp.initial_pose.InitialPoseEvidence(
            mode=mode,
            source_frame="MODEL",
            target_frame="W_PC",
            matrix4x4=_matrix4x4(config, ("initial_pose", "matrix4x4"), "initial_pose.matrix4x4"),
            timestamp_ms=_required_integer(config, ("initial_pose", "timestamp_ms"), "initial_pose.timestamp_ms"),
            landmark_count=0,
            reprojection_error_px=_required_number(
                config,
                ("initial_pose", "reprojection_error_px"),
                "initial_pose.reprojection_error_px",
            ),
            marker_points_used=_required_false(
                config,
                ("initial_pose", "marker_points_used"),
                "initial_pose.marker_points_used",
            ),
            operator_id=_required_text(config, ("initial_pose", "operator_id"), "initial_pose.operator_id"),
            manual_reason=_required_text(config, ("initial_pose", "manual_reason"), "initial_pose.manual_reason"),
        )
        return field_session_inputs.registration_pipeline._manual_initial_pose(evidence)
    except FieldSessionAssemblyError:
        raise
    except Exception as exc:
        raise FieldSessionAssemblyError(f"initial_pose is invalid: {exc}") from exc


def _manual_initial_pose_from_tcp(
    config: dict[str, Any],
    *,
    receiver_factory: Callable[[object], object] | None,
) -> object:
    if "initial_pose" in config:
        raise FieldSessionAssemblyError("initial_pose cannot be combined with registration.initial_pose_source manual_tcp")
    try:
        receiver_config = manual_initial_pose_transport.ManualInitialPoseReceiverConfig(
            listen_host=_required_text(
                config,
                ("manual_initial_pose_transport", "listen_host"),
                "manual_initial_pose_transport.listen_host",
            ),
            port=_required_integer(
                config,
                ("manual_initial_pose_transport", "pc_port"),
                "manual_initial_pose_transport.pc_port",
            ),
            receive_timeout_s=_required_number(
                config,
                ("manual_initial_pose_transport", "receive_timeout_s"),
                "manual_initial_pose_transport.receive_timeout_s",
            ),
            max_payload_bytes=_required_positive_integer(
                config,
                ("manual_initial_pose_transport", "max_payload_bytes"),
                "manual_initial_pose_transport.max_payload_bytes",
            ),
        )
        receiver = (
            receiver_factory(receiver_config)
            if receiver_factory is not None
            else manual_initial_pose_transport.ManualInitialPoseTcpReceiver(receiver_config)
        )
        receive_once = getattr(receiver, "receive_once", None)
        if not callable(receive_once):
            raise FieldSessionAssemblyError("manual_initial_pose_transport receiver.receive_once is required")
        record = receive_once()
        return field_session_inputs.registration_pipeline._manual_initial_pose(record)
    except FieldSessionAssemblyError:
        raise
    except Exception as exc:
        raise FieldSessionAssemblyError(f"manual_initial_pose_transport is invalid: {exc}") from exc


def _optional_text(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> str | None:
    current: Any = config
    for key in key_path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    if not isinstance(current, str) or not current:
        raise FieldSessionAssemblyError(f"{label} must be text")
    return current


def _required_text(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> str:
    value = _nested_value(config, key_path, label)
    if not isinstance(value, str) or not value:
        raise FieldSessionAssemblyError(f"{label} is required")
    return value


def _required_integer(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> int:
    value = _nested_value(config, key_path, label)
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldSessionAssemblyError(f"{label} must be an integer")
    return value


def _required_number(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> float:
    value = _nested_value(config, key_path, label)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FieldSessionAssemblyError(f"{label} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise FieldSessionAssemblyError(f"{label} must be finite")
    return result


def _required_false(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> bool:
    value = _nested_value(config, key_path, label)
    if value is not False:
        raise FieldSessionAssemblyError(f"{label} must be explicit false")
    return False


def _required_positive_integer(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> int:
    current = _nested_value(config, key_path, label)
    if isinstance(current, bool) or not isinstance(current, int) or current <= 0:
        raise FieldSessionAssemblyError(f"{label} must be a positive integer")
    return current


def _number_list(
    config: dict[str, Any],
    key_path: tuple[str, ...],
    label: str,
    *,
    expected_length: int | None = None,
) -> list[float]:
    value = _nested_value(config, key_path, label)
    if not isinstance(value, list):
        raise FieldSessionAssemblyError(f"{label} must be a list")
    if expected_length is not None and len(value) != expected_length:
        raise FieldSessionAssemblyError(f"{label} must contain {expected_length} values")
    return [_list_number(item, label) for item in value]


def _matrix4x4(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> list[list[float]]:
    value = _nested_value(config, key_path, label)
    if not isinstance(value, list) or len(value) != 4:
        raise FieldSessionAssemblyError(f"{label} must be a 4x4 matrix")
    rows: list[list[float]] = []
    for row in value:
        if not isinstance(row, list) or len(row) != 4:
            raise FieldSessionAssemblyError(f"{label} must be a 4x4 matrix")
        rows.append([_list_number(item, label) for item in row])
    return rows


def _list_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FieldSessionAssemblyError(f"{label} values must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise FieldSessionAssemblyError(f"{label} values must be finite")
    return result


def _nested_value(config: dict[str, Any], key_path: tuple[str, ...], label: str) -> Any:
    current: Any = config
    for key in key_path:
        if not isinstance(current, dict) or key not in current:
            raise FieldSessionAssemblyError(f"{label} is required")
        current = current[key]
    return current
