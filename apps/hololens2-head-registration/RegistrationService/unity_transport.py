"""PC-to-Unity transport for validated registration display messages."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import socket
import sys


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
FIELD_UNITY_TRANSPORT_SOURCE_TOKEN = object()


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


contracts = _load_module("head_registration_contracts_for_unity_transport", CONTRACTS_PATH)


class UnityTransportError(RuntimeError):
    """Raised when a Unity display message cannot be encoded or delivered."""


@dataclass(frozen=True)
class UnityConnectionConfig:
    host: str
    port: int
    connect_timeout_s: float

    def validate(self) -> None:
        if not isinstance(self.host, str) or not self.host:
            raise UnityTransportError("Unity host is required")
        if not isinstance(self.port, int) or self.port < 1 or self.port > 65535:
            raise UnityTransportError("Unity port must be in range 1..65535")
        if (
            not isinstance(self.connect_timeout_s, (int, float))
            or not math.isfinite(self.connect_timeout_s)
            or self.connect_timeout_s <= 0
        ):
            raise UnityTransportError("Unity connect_timeout_s must be positive")


class UnityMessageEncoder:
    @staticmethod
    def encode(result: object, *, sequence_id: int, sent_timestamp_ms: int) -> bytes:
        try:
            message = contracts.UnityDisplayMessage(
                message_type="RegistrationResult",
                sequence_id=sequence_id,
                sent_timestamp_ms=sent_timestamp_ms,
                result=result,
            )
            payload = _to_unity_wire_payload(message.to_dict())
        except contracts.ContractError as exc:
            raise UnityTransportError(str(exc)) from exc
        try:
            text = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        except ValueError as exc:
            raise UnityTransportError(f"Unity JSON payload must be strict JSON: {exc}") from exc
        return (text + "\n").encode("utf-8")


class UnityTcpSender:
    def __init__(self, config: UnityConnectionConfig) -> None:
        config.validate()
        self.config = config
        self._field_session_source_token = FIELD_UNITY_TRANSPORT_SOURCE_TOKEN

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def send(self, result: object, *, sequence_id: int, sent_timestamp_ms: int) -> int:
        payload = UnityMessageEncoder.encode(
            result,
            sequence_id=sequence_id,
            sent_timestamp_ms=sent_timestamp_ms,
        )
        try:
            with socket.create_connection(
                (self.config.host, self.config.port),
                timeout=float(self.config.connect_timeout_s),
            ) as connection:
                connection.sendall(payload)
        except OSError as exc:
            raise UnityTransportError(f"Unity TCP send failed: {exc}") from exc
        return len(payload)


def _to_unity_wire_payload(payload: dict) -> dict:
    transform = payload.get("result", {}).get("transform")
    if transform is not None:
        matrix = transform.get("matrix4x4")
        transform["matrix4x4"] = _flatten_matrix4x4(matrix)
    return payload


def _flatten_matrix4x4(matrix: object) -> list[float]:
    if not isinstance(matrix, list) or len(matrix) != 4:
        raise UnityTransportError("Unity transform matrix4x4 must contain 4 rows")
    values: list[float] = []
    for row in matrix:
        if not isinstance(row, list) or len(row) != 4:
            raise UnityTransportError("Unity transform matrix4x4 rows must contain 4 values")
        values.extend(float(value) for value in row)
    return values
