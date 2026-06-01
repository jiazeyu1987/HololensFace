"""HL2SS stream configuration boundary for real HoloLens 2 capture."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import ipaddress
import json
import math
import multiprocessing as mp
from numbers import Real
from pathlib import Path
import sys
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
STREAM_METRICS_PATH = ROOT / "RegistrationService" / "stream_metrics.py"

ALLOWED_DEPTH_MODES = {"AHAT", "LONG_THROW"}
ALLOWED_RGB_SOURCES = {"PV"}
FIELD_HL2SS_STREAM_SOURCE_TOKEN = object()


def _load_contracts_module():
    spec = importlib.util.spec_from_file_location("head_registration_contracts_for_hl2ss_stream", CONTRACTS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load shared contracts from {CONTRACTS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_contracts_for_hl2ss_stream"] = module
    spec.loader.exec_module(module)
    return module


contracts = _load_contracts_module()


def _load_stream_metrics_module():
    spec = importlib.util.spec_from_file_location("head_registration_stream_metrics_for_hl2ss", STREAM_METRICS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load stream metrics from {STREAM_METRICS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["head_registration_stream_metrics_for_hl2ss"] = module
    spec.loader.exec_module(module)
    return module


stream_metrics = _load_stream_metrics_module()


class HL2SSStreamError(ValueError):
    """Raised when the HL2SS stream boundary cannot be configured."""


@dataclass(frozen=True)
class HoloLensStreamConfig:
    host: str
    upstream_root: Path
    depth_mode: str
    rgb_source: str = "PV"
    buffer_elements: int = 60
    pv_width: int = 1280
    pv_height: int = 720
    pv_framerate: int = 30
    pv_bitrate: int = 5_000_000
    ahat_bitrate: int = 8_000_000
    decoded_format: str = "bgr24"

    def validate(self) -> None:
        _require_ip_address(self.host, "host")
        if self.depth_mode not in ALLOWED_DEPTH_MODES:
            raise HL2SSStreamError("depth_mode must be AHAT or LONG_THROW")
        if self.rgb_source not in ALLOWED_RGB_SOURCES:
            raise HL2SSStreamError("rgb_source must be PV")
        _require_positive_integer(self.buffer_elements, "buffer_elements")
        _require_positive_integer(self.pv_width, "pv_width")
        _require_positive_integer(self.pv_height, "pv_height")
        _require_positive_integer(self.pv_framerate, "pv_framerate")
        _require_positive_integer(self.pv_bitrate, "pv_bitrate")
        _require_positive_integer(self.ahat_bitrate, "ahat_bitrate")
        if self.decoded_format != "bgr24":
            raise HL2SSStreamError("decoded_format must be bgr24")
        _require_viewer_files(self.upstream_root)


@dataclass(frozen=True)
class StreamPortSpec:
    name: str
    role: str
    port: int
    expected_fps: int
    width: int | None
    height: int | None


@dataclass(frozen=True)
class HL2SSStreamPlan:
    host: str
    depth_mode: str
    rgb_source: str
    ports: tuple[StreamPortSpec, ...]
    buffer_elements: int
    streaming: bool


@dataclass(frozen=True)
class HL2SSStreamRuntime:
    host: str
    sink_ports: tuple[int, ...]
    attach_responses: dict[int, Any]
    streaming: bool


@dataclass(frozen=True)
class HL2SSFrameRecord:
    port: int
    role: str
    frame_stamp: int
    packet: Any
    raw_timestamp: int
    raw_payload: Any
    raw_pose: Any | None


@dataclass(frozen=True)
class HL2SSModuleBundle:
    hl2ss: Any
    hl2ss_mp: Any


class HL2SSStreamSession:
    def __init__(
        self,
        *,
        config: HoloLensStreamConfig,
        modules: HL2SSModuleBundle | None = None,
        manager_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.config = config
        self.modules = modules
        self.manager_factory = manager_factory or mp.Manager
        self._producer: Any | None = None
        self._consumer: Any | None = None
        self._manager: Any | None = None
        self._plan: HL2SSStreamPlan | None = None
        self._sinks: dict[int, Any] = {}
        self._started_ports: list[int] = []
        self._streaming = False
        self._field_session_source_token = FIELD_HL2SS_STREAM_SOURCE_TOKEN

    @property
    def is_streaming(self) -> bool:
        return self._streaming

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def configure(self) -> HL2SSStreamPlan:
        if self._producer is not None:
            raise HL2SSStreamError("stream producer is already configured")
        self.config.validate()
        modules = self.modules or load_hl2ss_modules(self.config.upstream_root)
        self.modules = modules
        hl2ss = modules.hl2ss
        producer = modules.hl2ss_mp.producer()
        producer.configure_pv(
            True,
            self.config.host,
            hl2ss.StreamPort.PERSONAL_VIDEO,
            hl2ss.ChunkSize.PERSONAL_VIDEO,
            hl2ss.StreamMode.MODE_1,
            self.config.pv_width,
            self.config.pv_height,
            self.config.pv_framerate,
            hl2ss.VideoProfile.H265_MAIN,
            self.config.pv_bitrate,
            self.config.decoded_format,
        )
        depth_port = _configure_depth_stream(producer, hl2ss, self.config)
        producer.configure_si(
            self.config.host,
            hl2ss.StreamPort.SPATIAL_INPUT,
            hl2ss.ChunkSize.SPATIAL_INPUT,
        )
        self._producer = producer
        self._plan = HL2SSStreamPlan(
            host=self.config.host,
            depth_mode=self.config.depth_mode,
            rgb_source=self.config.rgb_source,
            ports=(
                StreamPortSpec(
                    name="PERSONAL_VIDEO",
                    role="RGB",
                    port=hl2ss.StreamPort.PERSONAL_VIDEO,
                    expected_fps=self.config.pv_framerate,
                    width=self.config.pv_width,
                    height=self.config.pv_height,
                ),
                depth_port,
                StreamPortSpec(
                    name="SPATIAL_INPUT",
                    role="POSE",
                    port=hl2ss.StreamPort.SPATIAL_INPUT,
                    expected_fps=60,
                    width=None,
                    height=None,
                ),
            ),
            buffer_elements=self.config.buffer_elements,
            streaming=False,
        )
        return self._plan

    def start(self) -> HL2SSStreamRuntime:
        if self._plan is None or self._producer is None or self.modules is None:
            raise HL2SSStreamError("configure must be called before start")
        if self._streaming:
            raise HL2SSStreamError("stream session is already started")
        attach_responses: dict[int, Any] = {}
        try:
            self._manager = self.manager_factory()
            self._consumer = self.modules.hl2ss_mp.consumer()
            for port in self._plan.ports:
                self._producer.initialize(port.port, self.config.buffer_elements)
                self._started_ports.append(port.port)
                self._producer.start(port.port)
            for port in self._plan.ports:
                sink = self._consumer.create_sink(self._producer, port.port, self._manager, None)
                self._sinks[port.port] = sink
                attach_responses[port.port] = sink.get_attach_response()
        except Exception as exc:
            self._streaming = False
            cleanup_errors = self._release_started_resources()
            self._consumer = None
            self._manager = None
            if cleanup_errors:
                raise HL2SSStreamError(
                    f"HL2SS stream start failed: {exc}; release failed: {'; '.join(cleanup_errors)}"
                ) from exc
            raise HL2SSStreamError(f"HL2SS stream start failed: {exc}") from exc
        self._streaming = True
        return HL2SSStreamRuntime(
            host=self.config.host,
            sink_ports=tuple(port.port for port in self._plan.ports),
            attach_responses=attach_responses,
            streaming=True,
        )

    def stop(self) -> HL2SSStreamRuntime:
        if not self._streaming or self._producer is None:
            raise HL2SSStreamError("stream session is not started")
        for sink in self._sinks.values():
            sink.detach()
        for port in reversed(self._started_ports):
            self._producer.stop(port)
        sink_ports = tuple(self._sinks.keys())
        self._sinks.clear()
        self._started_ports.clear()
        self._streaming = False
        return HL2SSStreamRuntime(
            host=self.config.host,
            sink_ports=sink_ports,
            attach_responses={},
            streaming=False,
        )

    def poll_most_recent(self) -> tuple[HL2SSFrameRecord, ...]:
        if not self._streaming or self._plan is None:
            raise HL2SSStreamError("stream session must be started before polling frames")
        frames: list[HL2SSFrameRecord] = []
        for port_spec in self._plan.ports:
            sink = self._sinks.get(port_spec.port)
            if sink is None:
                raise HL2SSStreamError(f"sink is missing for port {port_spec.port}")
            try:
                frame_stamp, data = sink.get_most_recent_frame()
            except Exception as exc:
                raise HL2SSStreamError(f"HL2SS sink poll failed for port {port_spec.port}: {exc}") from exc
            frames.append(_frame_record_from_hl2ss_data(port_spec, frame_stamp, data))
        return tuple(frames)

    def record_depth_timing(self, recorder: Any, *, received_timestamp_ms: int) -> Any:
        return record_depth_frame_timing(
            recorder,
            self.poll_most_recent(),
            depth_mode=self.config.depth_mode,
            received_timestamp_ms=received_timestamp_ms,
        )

    def _release_started_resources(self) -> list[str]:
        cleanup_errors: list[str] = []
        for sink in self._sinks.values():
            try:
                sink.detach()
            except Exception as exc:
                cleanup_errors.append(f"sink detach error: {exc}")
        for port in reversed(self._started_ports):
            try:
                self._producer.stop(port)
            except Exception as exc:
                cleanup_errors.append(f"port {port} stop error: {exc}")
        self._sinks.clear()
        self._started_ports.clear()
        return cleanup_errors


def _frame_record_from_hl2ss_data(port_spec: StreamPortSpec, frame_stamp: Any, data: Any) -> HL2SSFrameRecord:
    frame_index = _require_non_negative_integer(frame_stamp, "frame_stamp")
    raw_timestamp = _require_non_negative_integer(getattr(data, "timestamp", None), "timestamp")
    raw_payload = _require_payload(getattr(data, "payload", None))
    raw_pose = getattr(data, "pose", None)
    if port_spec.role in {"RGB", "DEPTH"}:
        _require_pose_matrix(raw_pose, f"{port_spec.role} pose")
    frame_type, source_frame = _contract_frame_metadata(port_spec.role)
    packet = contracts.FramePacket(
        stream_id=port_spec.name,
        frame_type=frame_type,
        frame_index=frame_index,
        timestamp_ms=raw_timestamp // 10_000,
        source_frame=source_frame,
    )
    packet.validate()
    return HL2SSFrameRecord(
        port=port_spec.port,
        role=port_spec.role,
        frame_stamp=frame_index,
        packet=packet,
        raw_timestamp=raw_timestamp,
        raw_payload=raw_payload,
        raw_pose=raw_pose,
    )


def record_depth_frame_timing(
    recorder: Any,
    frames: tuple[HL2SSFrameRecord, ...] | list[HL2SSFrameRecord],
    *,
    depth_mode: str,
    received_timestamp_ms: int,
) -> Any:
    received = _require_non_negative_integer(received_timestamp_ms, "received_timestamp_ms")
    if depth_mode not in ALLOWED_DEPTH_MODES:
        raise HL2SSStreamError("depth_mode must be AHAT or LONG_THROW")
    _require_hl2ss_frame_records(frames)
    depth_frames = [frame for frame in frames if frame.packet.frame_type == "DEPTH"]
    if len(depth_frames) != 1:
        raise HL2SSStreamError("exactly one DEPTH frame is required for stream metrics")
    depth_frame = depth_frames[0]
    record = stream_metrics.FrameTimingRecord(
        frame_index=depth_frame.packet.frame_index,
        capture_timestamp_ms=depth_frame.packet.timestamp_ms,
        received_timestamp_ms=received,
        depth_mode=depth_mode,
    )
    try:
        recorder.add(record)
    except Exception as exc:
        raise HL2SSStreamError(f"depth stream timing record is invalid: {exc}") from exc
    return record


def _require_hl2ss_frame_records(frames: object) -> None:
    if not isinstance(frames, (tuple, list)):
        raise HL2SSStreamError("HL2SSFrameRecord evidence must be a tuple or list")
    for frame in frames:
        if not isinstance(frame, HL2SSFrameRecord):
            raise HL2SSStreamError("HL2SSFrameRecord evidence is required for stream metrics")


def _contract_frame_metadata(role: str) -> tuple[str, str]:
    if role == "RGB":
        return "RGB", "RGB_CAMERA"
    if role == "DEPTH":
        return "DEPTH", "DEPTH_CAMERA"
    if role == "POSE":
        return "POSE", "W_HL"
    raise HL2SSStreamError(f"unknown stream role: {role}")


def load_hl2ss_modules(upstream_root: str | Path) -> HL2SSModuleBundle:
    root = Path(upstream_root).resolve()
    _require_viewer_files(root)
    viewer = root / "viewer"
    hl2ss = _load_viewer_module("hl2ss", viewer / "hl2ss.py")
    hl2ss_mp = _load_viewer_module("hl2ss_mp", viewer / "hl2ss_mp.py")
    return HL2SSModuleBundle(hl2ss=hl2ss, hl2ss_mp=hl2ss_mp)


def stream_config_from_prereq_config(config_path: str | Path) -> HoloLensStreamConfig:
    data = _load_prereq_config_json(config_path)
    config = HoloLensStreamConfig(
        host=_require_config_text(data, ("hololens", "ip"), "hololens.ip"),
        upstream_root=Path(
            _require_config_text(
                data,
                ("upstream", "hl2ss_depth_registration_path"),
                "upstream.hl2ss_depth_registration_path",
            )
        ),
        depth_mode=_require_config_text(data, ("streams", "depth_mode"), "streams.depth_mode"),
        rgb_source=_require_config_text(data, ("streams", "rgb_source"), "streams.rgb_source"),
        buffer_elements=_require_config_integer(data, ("streams", "buffer_elements"), "streams.buffer_elements"),
        pv_width=_require_config_integer(data, ("streams", "pv", "width"), "streams.pv.width"),
        pv_height=_require_config_integer(data, ("streams", "pv", "height"), "streams.pv.height"),
        pv_framerate=_require_config_integer(data, ("streams", "pv", "framerate"), "streams.pv.framerate"),
        pv_bitrate=_require_config_integer(data, ("streams", "pv", "bitrate"), "streams.pv.bitrate"),
        ahat_bitrate=_require_config_integer(data, ("streams", "ahat_bitrate"), "streams.ahat_bitrate"),
        decoded_format=_require_config_text(data, ("streams", "decoded_format"), "streams.decoded_format"),
    )
    config.validate()
    return config


def _load_viewer_module(module_name: str, module_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise HL2SSStreamError(f"Cannot import selected HL2SS viewer module: {module_path}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
        raise HL2SSStreamError(f"Cannot import selected HL2SS viewer module {module_path}: {exc}") from exc
    return module


def _configure_depth_stream(producer: Any, hl2ss: Any, config: HoloLensStreamConfig) -> StreamPortSpec:
    if config.depth_mode == "AHAT":
        producer.configure_rm_depth_ahat(
            True,
            config.host,
            hl2ss.StreamPort.RM_DEPTH_AHAT,
            hl2ss.ChunkSize.RM_DEPTH_AHAT,
            hl2ss.StreamMode.MODE_1,
            hl2ss.VideoProfile.H265_MAIN,
            config.ahat_bitrate,
        )
        return StreamPortSpec(
            name="RM_DEPTH_AHAT",
            role="DEPTH",
            port=hl2ss.StreamPort.RM_DEPTH_AHAT,
            expected_fps=hl2ss.Parameters_RM_DEPTH_AHAT.FPS,
            width=hl2ss.Parameters_RM_DEPTH_AHAT.WIDTH,
            height=hl2ss.Parameters_RM_DEPTH_AHAT.HEIGHT,
        )

    producer.configure_rm_depth_longthrow(
        True,
        config.host,
        hl2ss.StreamPort.RM_DEPTH_LONGTHROW,
        hl2ss.ChunkSize.RM_DEPTH_LONGTHROW,
        hl2ss.StreamMode.MODE_1,
        hl2ss.PngFilterMode.Paeth,
    )
    return StreamPortSpec(
        name="RM_DEPTH_LONGTHROW",
        role="DEPTH",
        port=hl2ss.StreamPort.RM_DEPTH_LONGTHROW,
        expected_fps=hl2ss.Parameters_RM_DEPTH_LONGTHROW.FPS,
        width=hl2ss.Parameters_RM_DEPTH_LONGTHROW.WIDTH,
        height=hl2ss.Parameters_RM_DEPTH_LONGTHROW.HEIGHT,
    )


def _require_viewer_files(upstream_root: str | Path) -> None:
    root = Path(upstream_root)
    viewer = root / "viewer"
    missing = [
        path
        for path in (
            viewer,
            viewer / "hl2ss.py",
            viewer / "hl2ss_mp.py",
        )
        if not path.exists()
    ]
    if missing:
        raise HL2SSStreamError("HL2SS viewer files are missing: " + ", ".join(str(path) for path in missing))


def _load_prereq_config_json(config_path: str | Path) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        raise HL2SSStreamError(f"prerequisite config is missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HL2SSStreamError(f"prerequisite config JSON is invalid: {exc}") from exc
    if not isinstance(data, dict):
        raise HL2SSStreamError("prerequisite config root must be an object")
    return data


def _require_config_text(data: dict[str, Any], key_path: tuple[str, ...], label: str) -> str:
    value = _nested_config_value(data, key_path)
    if not isinstance(value, str) or value == "":
        raise HL2SSStreamError(f"{label} is required")
    return value


def _require_config_integer(data: dict[str, Any], key_path: tuple[str, ...], label: str) -> int:
    value = _nested_config_value(data, key_path)
    if isinstance(value, bool) or not isinstance(value, int):
        raise HL2SSStreamError(f"{label} must be an integer")
    return value


def _nested_config_value(data: dict[str, Any], key_path: tuple[str, ...]) -> Any:
    current: Any = data
    for key in key_path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def _require_ip_address(value: str, label: str) -> None:
    if not isinstance(value, str) or not value:
        raise HL2SSStreamError(f"{label} is required")
    try:
        ipaddress.ip_address(value)
    except ValueError as exc:
        raise HL2SSStreamError(f"{label} must be a valid IP address") from exc


def _require_positive_integer(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise HL2SSStreamError(f"{label} must be an integer")
    if value <= 0:
        raise HL2SSStreamError(f"{label} must be positive")


def _require_non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise HL2SSStreamError(f"{label} must be an integer")
    if value < 0:
        raise HL2SSStreamError(f"{label} must be non-negative")
    return value


def _require_payload(value: object) -> object:
    if value is None:
        raise HL2SSStreamError("payload is required")
    if isinstance(value, (bytes, bytearray, memoryview, str)) and len(value) == 0:
        raise HL2SSStreamError("payload must be non-empty")
    size = getattr(value, "size", None)
    if isinstance(size, int) and size == 0:
        raise HL2SSStreamError("payload must be non-empty")
    return value


def _require_pose_matrix(value: object, label: str) -> None:
    rows = _pose_rows(value, label)
    for row in rows:
        for item in row:
            _require_finite_real(item, label)
    if float(rows[3][3]) == 0.0:
        raise HL2SSStreamError(f"{label} must be a valid HL2SS pose")


def _pose_rows(value: object, label: str) -> list[list[object]]:
    if value is None:
        raise HL2SSStreamError(f"{label} is required")
    shape = getattr(value, "shape", None)
    if shape is not None:
        if tuple(shape) != (4, 4):
            raise HL2SSStreamError(f"{label} must be a 4x4 matrix")
        return [[value[row, column] for column in range(4)] for row in range(4)]
    try:
        if len(value) != 4:
            raise HL2SSStreamError(f"{label} must be a 4x4 matrix")
        rows = []
        for row in value:
            if len(row) != 4:
                raise HL2SSStreamError(f"{label} must be a 4x4 matrix")
            rows.append(list(row))
    except TypeError as exc:
        raise HL2SSStreamError(f"{label} must be a 4x4 matrix") from exc
    return rows


def _require_finite_real(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise HL2SSStreamError(f"{label} values must be numeric")
    if not math.isfinite(float(value)):
        raise HL2SSStreamError(f"{label} values must be finite")
