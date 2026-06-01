"""TCP receive boundary for Unity manual initial-pose evidence."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import socket
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
INITIAL_POSE_PATH = ROOT / "RegistrationService" / "initial_pose.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


initial_pose = _load_module("head_registration_initial_pose_for_manual_transport", INITIAL_POSE_PATH)


class ManualInitialPoseTransportError(ValueError):
    """Raised when Unity manual initial-pose evidence cannot be received or validated."""


@dataclass(frozen=True)
class ManualInitialPoseReceiverConfig:
    listen_host: str
    port: int
    receive_timeout_s: float
    max_payload_bytes: int

    def validate(self) -> None:
        if not isinstance(self.listen_host, str) or not self.listen_host.strip():
            raise ManualInitialPoseTransportError("listen_host is required")
        if isinstance(self.port, bool) or not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ManualInitialPoseTransportError("port must be in range 1..65535")
        if not _is_positive_number(self.receive_timeout_s):
            raise ManualInitialPoseTransportError("receive_timeout_s must be positive")
        if (
            isinstance(self.max_payload_bytes, bool)
            or not isinstance(self.max_payload_bytes, int)
            or self.max_payload_bytes <= 0
        ):
            raise ManualInitialPoseTransportError("max_payload_bytes must be positive")


class ManualInitialPoseTcpReceiver:
    """Receive one validated ManualCoarseAlignment record from Unity."""

    def __init__(self, config: ManualInitialPoseReceiverConfig) -> None:
        config.validate()
        self.config = config

    def receive_once(self) -> object:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.settimeout(float(self.config.receive_timeout_s))
                server.bind((self.config.listen_host, self.config.port))
                server.listen(1)
                connection, _address = server.accept()
                with connection:
                    connection.settimeout(float(self.config.receive_timeout_s))
                    payload = _read_newline_record(
                        connection,
                        max_payload_bytes=self.config.max_payload_bytes,
                    )
        except ManualInitialPoseTransportError:
            raise
        except OSError as exc:
            raise ManualInitialPoseTransportError(f"manual initial pose TCP receive failed: {exc}") from exc
        return manual_initial_pose_record_from_json(payload)


def manual_initial_pose_record_from_json(payload_text: str) -> object:
    if not isinstance(payload_text, str) or not payload_text.strip():
        raise ManualInitialPoseTransportError("manual initial pose payload is required")
    try:
        payload = json.loads(payload_text, parse_constant=_reject_json_constant)
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ManualInitialPoseTransportError(f"manual initial pose JSON is invalid: {exc}") from exc
    if not isinstance(payload, dict):
        raise ManualInitialPoseTransportError("manual initial pose JSON root must be an object")

    try:
        mode = _required_text(payload, "mode")
        if mode != "ManualCoarseAlignment":
            raise ManualInitialPoseTransportError("mode must be ManualCoarseAlignment")
        evidence = initial_pose.InitialPoseEvidence(
            mode=mode,
            source_frame=_required_text(payload, "source_frame"),
            target_frame=_required_text(payload, "target_frame"),
            matrix4x4=_required_value(payload, "matrix4x4"),
            timestamp_ms=_required_integer(payload, "timestamp_ms"),
            landmark_count=_required_integer(payload, "landmark_count"),
            reprojection_error_px=_required_number(payload, "reprojection_error_px"),
            marker_points_used=_required_false(payload, "marker_points_used"),
            operator_id=_required_text(payload, "operator_id"),
            manual_reason=_required_text(payload, "manual_reason"),
        )
        record = initial_pose.validate_initial_pose(evidence)
    except ManualInitialPoseTransportError:
        raise
    except Exception as exc:
        raise ManualInitialPoseTransportError(f"manual initial pose evidence is invalid: {exc}") from exc

    return record


def _read_newline_record(connection: socket.socket, *, max_payload_bytes: int) -> str:
    chunks: list[bytes] = []
    while True:
        chunk = connection.recv(min(1024, max_payload_bytes + 1))
        if not chunk:
            raise ManualInitialPoseTransportError("manual initial pose TCP payload must end with newline")
        chunks.append(chunk)
        data = b"".join(chunks)
        if len(data) > max_payload_bytes:
            raise ManualInitialPoseTransportError("manual initial pose payload exceeds max_payload_bytes")
        if b"\n" in data:
            line, extra = data.split(b"\n", 1)
            if extra.strip():
                raise ManualInitialPoseTransportError(
                    "manual initial pose TCP payload must contain one newline-delimited record"
                )
            try:
                return line.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ManualInitialPoseTransportError("manual initial pose payload must be UTF-8") from exc


def _required_value(payload: dict[str, Any], key: str) -> Any:
    if key not in payload:
        raise ManualInitialPoseTransportError(f"{key} is required")
    return payload[key]


def _required_text(payload: dict[str, Any], key: str) -> str:
    value = _required_value(payload, key)
    if not isinstance(value, str) or not value.strip():
        raise ManualInitialPoseTransportError(f"{key} must be non-empty text")
    return value


def _required_integer(payload: dict[str, Any], key: str) -> int:
    value = _required_value(payload, key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ManualInitialPoseTransportError(f"{key} must be an integer")
    return value


def _required_number(payload: dict[str, Any], key: str) -> float:
    value = _required_value(payload, key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ManualInitialPoseTransportError(f"{key} must be finite")
    result = float(value)
    if not math.isfinite(result):
        raise ManualInitialPoseTransportError(f"{key} must be finite")
    return result


def _required_false(payload: dict[str, Any], key: str) -> bool:
    value = _required_value(payload, key)
    if value is not False:
        raise ManualInitialPoseTransportError(f"{key} must be explicit false markerless evidence")
    return False


def _is_positive_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value)) and value > 0.0


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"non-finite JSON token is not allowed: {token}")
