"""Single-frame PC session orchestration for markerless head registration."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys
import time
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
SERVICE_PATH = ROOT / "RegistrationService" / "service.py"
HL2SS_STREAM_PATH = ROOT / "RegistrationService" / "hl2ss_stream.py"
PIPELINE_PATH = ROOT / "RegistrationService" / "registration_pipeline.py"
UNITY_DISPLAY_ADAPTER_PATH = ROOT / "RegistrationService" / "unity_display_adapter.py"
SESSION_EVIDENCE_PATH = ROOT / "RegistrationService" / "session_evidence.py"
FIELD_SESSION_INPUTS_PATH = ROOT / "RegistrationService" / "field_session_inputs.py"


def _load_module(name: str, path: Path):
    existing = sys.modules.get(name)
    if existing is not None and Path(getattr(existing, "__file__", "")).resolve() == path.resolve():
        return existing
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


service = _load_module("head_registration_service_for_session_runner", SERVICE_PATH)
hl2ss_stream = _load_module("head_registration_hl2ss_stream_for_session_runner", HL2SS_STREAM_PATH)
registration_pipeline = _load_module("head_registration_pipeline_for_session_runner", PIPELINE_PATH)
unity_display_adapter = _load_module(
    "head_registration_unity_display_adapter_for_session_runner",
    UNITY_DISPLAY_ADAPTER_PATH,
)
session_evidence = _load_module("head_registration_session_evidence_for_session_runner", SESSION_EVIDENCE_PATH)
field_session_inputs = _load_module(
    "head_registration_field_session_inputs_for_session_runner",
    FIELD_SESSION_INPUTS_PATH,
)
field_session_inputs.attach_hl2ss_stream_module(hl2ss_stream)
contracts = unity_display_adapter.contracts

ALLOWED_EVIDENCE_MODES = {"UnitBoundary", "FieldSession"}


class RegistrationSessionError(RuntimeError):
    """Raised when a registration session cannot complete its required path."""


@dataclass(frozen=True)
class RegistrationSessionStepResult:
    status: str
    evidence_mode: str
    frames: tuple[object, ...]
    depth_timing_record: object
    pipeline_result: object
    registration_result: object
    display_result: object
    unity_bytes_sent: int
    latency_ms: float


@dataclass(frozen=True)
class RegistrationFrameResult:
    sequence_id: int
    frames: tuple[object, ...]
    depth_timing_record: object
    pipeline_result: object
    registration_result: object
    display_result: object
    unity_bytes_sent: int
    latency_ms: float


@dataclass(frozen=True)
class RegistrationSessionSequenceResult:
    status: str
    evidence_mode: str
    start_sequence_id: int
    completed_frame_count: int
    frame_results: tuple[RegistrationFrameResult, ...]


def run_single_frame_registration_session(
    *,
    service_app: object,
    stream_session: object,
    frame_input_builder: object,
    display_mapping_provider: object,
    unity_sender: object,
    evidence_writer: object,
    depth_metrics_recorder: object,
    sequence_id: int,
    evidence_mode: str,
    clock_ms: Callable[[], int] | None = None,
) -> RegistrationSessionStepResult:
    _validate_boundaries(
        service_app=service_app,
        stream_session=stream_session,
        frame_input_builder=frame_input_builder,
        display_mapping_provider=display_mapping_provider,
        unity_sender=unity_sender,
        evidence_writer=evidence_writer,
        depth_metrics_recorder=depth_metrics_recorder,
        sequence_id=sequence_id,
        evidence_mode=evidence_mode,
        clock_ms=clock_ms,
    )
    clock = clock_ms or _timestamp_ms
    connected = False
    run_error: RegistrationSessionError | None = None
    result: RegistrationSessionStepResult | None = None
    start_timestamp_ms = _clock_value(clock, "start_timestamp_ms")

    try:
        service_app.start()
        service_app.connect_streams(stream_session)
        connected = True

        frames = _frame_tuple(stream_session.poll_most_recent())
        received_timestamp_ms = _clock_value(clock, "received_timestamp_ms")
        depth_timing_record = hl2ss_stream.record_depth_frame_timing(
            depth_metrics_recorder,
            frames,
            depth_mode=_depth_mode(stream_session),
            received_timestamp_ms=received_timestamp_ms,
        )

        pipeline_input = frame_input_builder.build(frames)
        pipeline_result = registration_pipeline.run_markerless_registration_pipeline(pipeline_input)
        evidence_writer.append_initial_pose(_initial_pose_record(pipeline_result))
        registration_result = _registered_result(pipeline_result)
        evidence_writer.append_registration_result(registration_result)

        result_timestamp_ms = _clock_value(clock, "result_timestamp_ms")
        latency_ms = _latency(start_timestamp_ms, result_timestamp_ms)
        evidence_writer.append_latency(
            timestamp_ms=float(result_timestamp_ms),
            capture_to_result_ms=latency_ms,
        )

        try:
            display_result = unity_display_adapter.build_unity_display_result(
                registration_result,
                w_pc_to_w_hl_matrix4x4=display_mapping_provider.current_w_pc_to_w_hl_matrix4x4(frames),
                display_timestamp_ms=result_timestamp_ms,
            )
        except Exception as exc:
            raise RegistrationSessionError(f"Unity display output failed: {exc}") from exc

        sent_timestamp_ms = _clock_value(clock, "sent_timestamp_ms")
        unity_bytes_sent = unity_sender.send(
            display_result,
            sequence_id=sequence_id,
            sent_timestamp_ms=sent_timestamp_ms,
        )
        _require_positive_integer(unity_bytes_sent, "unity_bytes_sent")
        result = RegistrationSessionStepResult(
            status="RegisteredFrameSent",
            evidence_mode=evidence_mode,
            frames=frames,
            depth_timing_record=depth_timing_record,
            pipeline_result=pipeline_result,
            registration_result=registration_result,
            display_result=display_result,
            unity_bytes_sent=unity_bytes_sent,
            latency_ms=latency_ms,
        )
    except Exception as exc:  # noqa: BLE001
        run_error = exc if isinstance(exc, RegistrationSessionError) else RegistrationSessionError(str(exc))
        try:
            _publish_run_failure(
                evidence_writer,
                unity_sender,
                run_error,
                timestamp_ms=_clock_value(clock, "failure_timestamp_ms"),
                sequence_id=sequence_id,
            )
        except Exception as notify_exc:  # noqa: BLE001
            run_error = RegistrationSessionError(f"{run_error}; Unity failure notification failed: {notify_exc}")
    finally:
        if connected:
            try:
                service_app.stop_streams()
            except Exception as stop_exc:  # noqa: BLE001
                stop_error = RegistrationSessionError(f"stream stop failed: {stop_exc}")
                try:
                    _publish_run_failure(
                        evidence_writer,
                        unity_sender,
                        stop_error,
                        timestamp_ms=_clock_value(clock, "stop_failure_timestamp_ms"),
                        sequence_id=sequence_id + 1,
                    )
                except Exception as notify_exc:  # noqa: BLE001
                    stop_error = RegistrationSessionError(
                        f"{stop_error}; Unity failure notification failed: {notify_exc}"
                    )
                if run_error is not None:
                    raise RegistrationSessionError(f"{run_error}; {stop_error}") from stop_exc
                raise stop_error from stop_exc

    if run_error is not None:
        raise run_error
    if result is None:
        raise RegistrationSessionError("registration session did not produce a result")
    return result


def run_registration_frame_sequence(
    *,
    service_app: object,
    stream_session: object,
    frame_input_builder: object,
    display_mapping_provider: object,
    unity_sender: object,
    evidence_writer: object,
    depth_metrics_recorder: object,
    start_sequence_id: int,
    frame_count: int,
    evidence_mode: str,
    clock_ms: Callable[[], int] | None = None,
) -> RegistrationSessionSequenceResult:
    _validate_boundaries(
        service_app=service_app,
        stream_session=stream_session,
        frame_input_builder=frame_input_builder,
        display_mapping_provider=display_mapping_provider,
        unity_sender=unity_sender,
        evidence_writer=evidence_writer,
        depth_metrics_recorder=depth_metrics_recorder,
        sequence_id=start_sequence_id,
        evidence_mode=evidence_mode,
        clock_ms=clock_ms,
    )
    _require_positive_integer(frame_count, "frame_count")
    clock = clock_ms or _timestamp_ms
    connected = False
    run_error: RegistrationSessionError | None = None
    frame_results: list[RegistrationFrameResult] = []

    try:
        service_app.start()
        service_app.connect_streams(stream_session)
        connected = True
        for offset in range(frame_count):
            sequence_id = start_sequence_id + offset
            start_timestamp_ms = _clock_value(clock, "start_timestamp_ms")
            frame_results.append(
                _run_connected_registration_frame(
                    stream_session=stream_session,
                    frame_input_builder=frame_input_builder,
                    display_mapping_provider=display_mapping_provider,
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=depth_metrics_recorder,
                    sequence_id=sequence_id,
                    clock=clock,
                    start_timestamp_ms=start_timestamp_ms,
                )
            )
    except Exception as exc:  # noqa: BLE001
        run_error = exc if isinstance(exc, RegistrationSessionError) else RegistrationSessionError(str(exc))
        try:
            _publish_run_failure(
                evidence_writer,
                unity_sender,
                run_error,
                timestamp_ms=_clock_value(clock, "failure_timestamp_ms"),
                sequence_id=start_sequence_id + len(frame_results),
                runner_name="frame_sequence",
            )
        except Exception as notify_exc:  # noqa: BLE001
            run_error = RegistrationSessionError(f"{run_error}; Unity failure notification failed: {notify_exc}")
    finally:
        if connected:
            try:
                service_app.stop_streams()
            except Exception as stop_exc:  # noqa: BLE001
                stop_error = RegistrationSessionError(f"stream stop failed: {stop_exc}")
                try:
                    _publish_run_failure(
                        evidence_writer,
                        unity_sender,
                        stop_error,
                        timestamp_ms=_clock_value(clock, "stop_failure_timestamp_ms"),
                        sequence_id=_stop_failure_sequence_id(
                            start_sequence_id=start_sequence_id,
                            completed_frame_count=len(frame_results),
                            frame_error=run_error is not None,
                        ),
                        runner_name="frame_sequence",
                    )
                except Exception as notify_exc:  # noqa: BLE001
                    stop_error = RegistrationSessionError(
                        f"{stop_error}; Unity failure notification failed: {notify_exc}"
                    )
                if run_error is not None:
                    raise RegistrationSessionError(f"{run_error}; {stop_error}") from stop_exc
                raise stop_error from stop_exc

    if run_error is not None:
        raise run_error
    if len(frame_results) != frame_count:
        raise RegistrationSessionError("registration frame sequence did not produce the requested frame count")
    return RegistrationSessionSequenceResult(
        status="FrameSequenceSent",
        evidence_mode=evidence_mode,
        start_sequence_id=start_sequence_id,
        completed_frame_count=len(frame_results),
        frame_results=tuple(frame_results),
    )


def _run_connected_registration_frame(
    *,
    stream_session: object,
    frame_input_builder: object,
    display_mapping_provider: object,
    unity_sender: object,
    evidence_writer: object,
    depth_metrics_recorder: object,
    sequence_id: int,
    clock: Callable[[], int],
    start_timestamp_ms: int,
) -> RegistrationFrameResult:
    frames = _frame_tuple(stream_session.poll_most_recent())
    received_timestamp_ms = _clock_value(clock, "received_timestamp_ms")
    depth_timing_record = hl2ss_stream.record_depth_frame_timing(
        depth_metrics_recorder,
        frames,
        depth_mode=_depth_mode(stream_session),
        received_timestamp_ms=received_timestamp_ms,
    )

    pipeline_input = frame_input_builder.build(frames)
    pipeline_result = registration_pipeline.run_markerless_registration_pipeline(pipeline_input)
    evidence_writer.append_initial_pose(_initial_pose_record(pipeline_result))
    registration_result = _registered_result(pipeline_result)
    evidence_writer.append_registration_result(registration_result)

    result_timestamp_ms = _clock_value(clock, "result_timestamp_ms")
    latency_ms = _latency(start_timestamp_ms, result_timestamp_ms)
    evidence_writer.append_latency(
        timestamp_ms=float(result_timestamp_ms),
        capture_to_result_ms=latency_ms,
    )

    try:
        display_result = unity_display_adapter.build_unity_display_result(
            registration_result,
            w_pc_to_w_hl_matrix4x4=display_mapping_provider.current_w_pc_to_w_hl_matrix4x4(frames),
            display_timestamp_ms=result_timestamp_ms,
        )
    except Exception as exc:
        raise RegistrationSessionError(f"Unity display output failed: {exc}") from exc

    sent_timestamp_ms = _clock_value(clock, "sent_timestamp_ms")
    unity_bytes_sent = unity_sender.send(
        display_result,
        sequence_id=sequence_id,
        sent_timestamp_ms=sent_timestamp_ms,
    )
    _require_positive_integer(unity_bytes_sent, "unity_bytes_sent")
    return RegistrationFrameResult(
        sequence_id=sequence_id,
        frames=frames,
        depth_timing_record=depth_timing_record,
        pipeline_result=pipeline_result,
        registration_result=registration_result,
        display_result=display_result,
        unity_bytes_sent=unity_bytes_sent,
        latency_ms=latency_ms,
    )


def _validate_boundaries(
    *,
    service_app: object,
    stream_session: object,
    frame_input_builder: object,
    display_mapping_provider: object,
    unity_sender: object,
    evidence_writer: object,
    depth_metrics_recorder: object,
    sequence_id: int,
    evidence_mode: str,
    clock_ms: Callable[[], int] | None,
) -> None:
    _require_methods(service_app, "service_app", ("start", "connect_streams", "stop_streams"))
    _require_methods(stream_session, "stream_session", ("configure", "start", "poll_most_recent", "stop"))
    _require_methods(frame_input_builder, "frame_input_builder", ("build",))
    _require_methods(display_mapping_provider, "display_mapping_provider", ("current_w_pc_to_w_hl_matrix4x4",))
    _require_methods(unity_sender, "unity_sender", ("send",))
    _require_methods(
        evidence_writer,
        "evidence_writer",
        ("append_initial_pose", "append_registration_result", "append_latency", "append_failure"),
    )
    _require_methods(depth_metrics_recorder, "depth_metrics_recorder", ("add",))
    _require_non_negative_integer(sequence_id, "sequence_id")
    _validate_evidence_mode(
        evidence_mode,
        service_app=service_app,
        stream_session=stream_session,
        frame_input_builder=frame_input_builder,
        display_mapping_provider=display_mapping_provider,
        unity_sender=unity_sender,
        evidence_writer=evidence_writer,
    )
    if clock_ms is not None and not callable(clock_ms):
        raise RegistrationSessionError("clock_ms must be callable")


def _validate_evidence_mode(
    evidence_mode: object,
    *,
    service_app: object,
    stream_session: object,
    frame_input_builder: object,
    display_mapping_provider: object,
    unity_sender: object,
    evidence_writer: object,
) -> None:
    if evidence_mode not in ALLOWED_EVIDENCE_MODES:
        raise RegistrationSessionError("evidence_mode must be UnitBoundary or FieldSession")
    if evidence_mode != "FieldSession":
        return
    if not isinstance(service_app, service.RegistrationService):
        raise RegistrationSessionError("FieldSession requires RegistrationService")
    if getattr(service_app, "field_session_source_token", None) is not service.FIELD_SESSION_SOURCE_TOKEN:
        raise RegistrationSessionError("FieldSession requires RegistrationService field source token")
    if not isinstance(getattr(service_app, "prereq_runner", None), service.DefaultPrereqRunner):
        raise RegistrationSessionError("FieldSession requires the default prerequisite runner")
    if not isinstance(stream_session, hl2ss_stream.HL2SSStreamSession):
        raise RegistrationSessionError("FieldSession requires HL2SSStreamSession")
    if (
        getattr(stream_session, "field_session_source_token", None)
        is not hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN
    ):
        raise RegistrationSessionError("FieldSession requires HL2SS stream field source token")
    if not isinstance(unity_sender, unity_display_adapter.unity_transport.UnityTcpSender):
        raise RegistrationSessionError("FieldSession requires UnityTcpSender")
    if (
        getattr(unity_sender, "field_session_source_token", None)
        is not unity_display_adapter.unity_transport.FIELD_UNITY_TRANSPORT_SOURCE_TOKEN
    ):
        raise RegistrationSessionError("FieldSession requires Unity transport field source token")
    if not isinstance(evidence_writer, session_evidence.SessionEvidenceWriter):
        raise RegistrationSessionError("FieldSession requires SessionEvidenceWriter")
    if (
        getattr(evidence_writer, "field_session_source_token", None)
        is not session_evidence.FIELD_SESSION_EVIDENCE_SOURCE_TOKEN
    ):
        raise RegistrationSessionError("FieldSession requires session evidence field source token")
    if (
        getattr(frame_input_builder, "field_session_source_token", None)
        is not field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN
    ):
        raise RegistrationSessionError("FieldSession requires an HL2SS RGB/depth/pose frame input builder")
    if not isinstance(frame_input_builder, field_session_inputs.HoloLensFrameInputBuilder):
        raise RegistrationSessionError("FieldSession requires HoloLensFrameInputBuilder")
    if (
        getattr(display_mapping_provider, "field_session_source_token", None)
        is not field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN
    ):
        raise RegistrationSessionError("FieldSession requires an HL2SS spatial-input display mapping provider")
    if not isinstance(display_mapping_provider, field_session_inputs.HoloLensDisplayMappingProvider):
        raise RegistrationSessionError("FieldSession requires HoloLensDisplayMappingProvider")
    _validate_field_session_display_dependencies(
        stream_session=stream_session,
        display_mapping_provider=display_mapping_provider,
    )
    _validate_field_session_frame_input_dependencies(
        stream_session=stream_session,
        frame_input_builder=frame_input_builder,
    )


def _validate_field_session_display_dependencies(
    *,
    stream_session: object,
    display_mapping_provider: object,
) -> None:
    modules = _field_stream_modules(stream_session)
    if getattr(display_mapping_provider, "spatial_input_module", None) is not modules.hl2ss:
        raise RegistrationSessionError("FieldSession requires Spatial Input module from the active HL2SS stream")


def _validate_field_session_frame_input_dependencies(
    *,
    stream_session: object,
    frame_input_builder: object,
) -> None:
    modules = _field_stream_modules(stream_session)
    config = getattr(frame_input_builder, "config", None)
    if config is None:
        raise RegistrationSessionError("FieldSession frame input config is required")
    if getattr(config, "open3d_module", None) is not None:
        raise RegistrationSessionError("FieldSession frame input must not carry an injected Open3D boundary")
    payload_decoder = getattr(config, "payload_decoder", None)
    if payload_decoder is None:
        raise RegistrationSessionError("FieldSession requires HL2SS payload decoder")
    payload_config = getattr(payload_decoder, "config", None)
    if payload_decoder.__class__.__name__ != "HL2SSPayloadDecoder" or payload_config is None:
        raise RegistrationSessionError("FieldSession requires HL2SSPayloadDecoder")
    if getattr(payload_config, "hl2ss_module", None) is not modules.hl2ss:
        raise RegistrationSessionError("FieldSession payload decoder must use the active HL2SS module")
    if getattr(payload_config, "depth_decoder", None) is not None:
        raise RegistrationSessionError("FieldSession payload decoder must not carry an injected depth decoder")
    if getattr(payload_config, "pv_image_decoder", None) is not None:
        raise RegistrationSessionError("FieldSession payload decoder must not carry an injected PV image decoder")
    landmark_provider = getattr(config, "landmark_provider", None)
    if landmark_provider.__class__.__name__ != "OpenCvMarkerlessLandmarkProvider":
        raise RegistrationSessionError("FieldSession requires OpenCvMarkerlessLandmarkProvider")
    landmark_config = getattr(landmark_provider, "config", None)
    if landmark_config is None:
        raise RegistrationSessionError("FieldSession markerless landmark provider config is required")
    if getattr(landmark_config, "roi_detector_net", None) is not getattr(config, "detector_net", None):
        raise RegistrationSessionError("FieldSession detector_net must come from the markerless landmark provider")
    if getattr(landmark_config, "roi_detector_config", None) is not getattr(config, "detector_config", None):
        raise RegistrationSessionError("FieldSession detector_config must come from the markerless landmark provider")


def _field_stream_modules(stream_session: object) -> object:
    modules = getattr(stream_session, "modules", None)
    if modules is None or getattr(modules, "hl2ss", None) is None:
        raise RegistrationSessionError("FieldSession requires active HL2SS stream modules")
    return modules


def _require_methods(value: object, label: str, method_names: tuple[str, ...]) -> None:
    if value is None:
        raise RegistrationSessionError(f"{label} is required")
    for method_name in method_names:
        if not callable(getattr(value, method_name, None)):
            raise RegistrationSessionError(f"{label}.{method_name} is required")


def _frame_tuple(frames: object) -> tuple[object, ...]:
    if not isinstance(frames, tuple) or not frames:
        raise RegistrationSessionError("HL2SS frame evidence must be a non-empty tuple")
    return frames


def _depth_mode(stream_session: object) -> str:
    config = getattr(stream_session, "config", None)
    depth_mode = getattr(config, "depth_mode", None)
    if depth_mode not in hl2ss_stream.ALLOWED_DEPTH_MODES:
        raise RegistrationSessionError("stream_session.config.depth_mode must be AHAT or LONG_THROW")
    return depth_mode


def _registered_result(pipeline_result: object) -> object:
    registration_result = getattr(pipeline_result, "registration_result", None)
    if getattr(registration_result, "status", None) != "Registered":
        raise RegistrationSessionError("pipeline must emit a Registered result")
    try:
        registration_result.validate()
    except Exception as exc:  # noqa: BLE001
        raise RegistrationSessionError(f"pipeline registration result is invalid: {exc}") from exc
    return registration_result


def _initial_pose_record(pipeline_result: object) -> object:
    record = getattr(pipeline_result, "initial_pose", None)
    if getattr(record, "status", None) != "InitialPoseAccepted":
        raise RegistrationSessionError("pipeline initial pose evidence is missing")
    row = record.to_dict() if callable(getattr(record, "to_dict", None)) else None
    if not isinstance(row, dict):
        raise RegistrationSessionError("pipeline initial pose evidence must encode to an object")
    if row.get("marker_points_used") is not False:
        raise RegistrationSessionError("pipeline initial pose evidence must be markerless")
    return record


def _publish_run_failure(
    evidence_writer: object,
    unity_sender: object,
    error: RegistrationSessionError,
    *,
    timestamp_ms: int,
    sequence_id: int,
    runner_name: str = "single_frame",
) -> None:
    failure = contracts.FailureState(
        code="SESSION_RUN_FAILED",
        severity="Fault",
        message=str(error),
        timestamp_ms=timestamp_ms,
        details={"runner": runner_name},
    )
    failure.validate()
    evidence_writer.append_failure(failure)
    failure_result = contracts.RegistrationResult(
        status="Fault",
        transform=None,
        quality=_failure_quality(),
        failure=failure,
    )
    failure_result.validate()
    unity_sender.send(
        failure_result,
        sequence_id=sequence_id,
        sent_timestamp_ms=timestamp_ms,
    )


def _failure_quality() -> object:
    return contracts.QualityMetrics(
        roi_confidence=0.0,
        valid_depth_points=0,
        pnp_reprojection_error_px=9999.0,
        icp_fitness=0.0,
        icp_inlier_rmse_m=9999.0,
        transform_age_ms=999999,
        consecutive_pass_frames=0,
    )


def _latency(start_timestamp_ms: int, result_timestamp_ms: int) -> float:
    latency_ms = result_timestamp_ms - start_timestamp_ms
    if latency_ms < 0:
        raise RegistrationSessionError("result_timestamp_ms must be greater than or equal to start_timestamp_ms")
    return float(latency_ms)


def _stop_failure_sequence_id(
    *,
    start_sequence_id: int,
    completed_frame_count: int,
    frame_error: bool,
) -> int:
    sequence_id = start_sequence_id + completed_frame_count
    if frame_error:
        sequence_id += 1
    return sequence_id


def _clock_value(clock: Callable[[], int], label: str) -> int:
    value = clock()
    return _require_non_negative_integer(value, label)


def _timestamp_ms() -> int:
    return int(time.time() * 1000)


def _require_non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RegistrationSessionError(f"{label} must be an integer")
    if value < 0:
        raise RegistrationSessionError(f"{label} must be non-negative")
    return value


def _require_positive_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RegistrationSessionError(f"{label} must be an integer")
    if value <= 0:
        raise RegistrationSessionError(f"{label} must be positive")
    return value
