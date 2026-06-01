#!/usr/bin/env python
"""Session evidence writer for HoloLens 2 markerless head registration."""

from __future__ import annotations

from dataclasses import dataclass, field
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any


class SessionEvidenceError(ValueError):
    """Raised when session evidence cannot be written as a valid field record."""


FIELD_SESSION_EVIDENCE_SOURCE_TOKEN = object()
ROOT = Path(__file__).resolve().parents[1]
INITIAL_POSE_PATH = ROOT / "RegistrationService" / "initial_pose.py"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
MP4_FTYP_OFFSET = 4
MP4_FTYP_SIGNATURE = b"ftyp"
MKV_SIGNATURE = b"\x1aE\xdf\xa3"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


initial_pose = _load_module("head_registration_initial_pose_for_evidence", INITIAL_POSE_PATH)


@dataclass
class SessionEvidenceWriter:
    session_dir: Path
    session_id: str
    started_at: str
    recording_manifest: str
    initial_pose_log: Path
    transform_log: Path
    latency_log: Path
    failure_log: Path
    media: dict[str, list[str]] = field(default_factory=lambda: {"screenshots": [], "recordings": []})
    _field_session_source_token: object = field(
        init=False,
        repr=False,
        default=FIELD_SESSION_EVIDENCE_SOURCE_TOKEN,
    )

    @classmethod
    def start(
        cls,
        session_dir: str | Path,
        session_id: str,
        started_at: str,
        recording_manifest: str | Path,
    ) -> "SessionEvidenceWriter":
        root = Path(session_dir)
        if not root.is_dir():
            raise SessionEvidenceError(f"session_dir is missing: {root}")
        session_id = _required_text(session_id, "session_id")
        started_at = _required_text(started_at, "started_at")
        recording_path = _existing_file(recording_manifest, "recording_manifest")
        recording_ref = _portable_reference(recording_path, root)

        logs_dir = root / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        initial_pose_log = logs_dir / "initial_pose.jsonl"
        transform_log = logs_dir / "transforms.jsonl"
        latency_log = logs_dir / "latency.jsonl"
        failure_log = logs_dir / "failures.jsonl"
        session_path = root / "session.json"
        _reject_existing_file(initial_pose_log, "initial_pose_log")
        _reject_existing_file(transform_log, "transform_log")
        _reject_existing_file(latency_log, "latency_log")
        _reject_existing_file(failure_log, "failure_log")
        _reject_existing_file(session_path, "session")
        for path in (initial_pose_log, transform_log, latency_log, failure_log):
            path.write_text("", encoding="utf-8")

        return cls(
            session_dir=root,
            session_id=session_id,
            started_at=started_at,
            recording_manifest=recording_ref,
            initial_pose_log=initial_pose_log,
            transform_log=transform_log,
            latency_log=latency_log,
            failure_log=failure_log,
        )

    def append_initial_pose(self, pose: Any) -> None:
        row = _initial_pose_row(pose)
        _append_json_line(self.initial_pose_log, row)

    def append_registration_result(self, result: Any) -> None:
        try:
            result.validate()
            row = result.to_dict()
        except Exception as exc:  # noqa: BLE001
            raise SessionEvidenceError(f"registration evidence is invalid: {exc}") from exc
        if not isinstance(row, dict):
            raise SessionEvidenceError("registration evidence must encode to an object")
        _append_json_line(self.transform_log, row)

    def append_latency(self, timestamp_ms: int | float, capture_to_result_ms: int | float) -> None:
        timestamp = _non_negative_number(timestamp_ms, "timestamp_ms")
        latency = _non_negative_number(capture_to_result_ms, "capture_to_result_ms")
        _append_json_line(
            self.latency_log,
            {
                "timestamp_ms": timestamp,
                "capture_to_result_ms": latency,
            },
        )

    def append_failure(self, failure: Any) -> None:
        try:
            failure.validate()
        except Exception as exc:  # noqa: BLE001
            raise SessionEvidenceError(f"failure evidence is invalid: {exc}") from exc
        row = {
            "code": getattr(failure, "code", None),
            "severity": getattr(failure, "severity", None),
            "message": getattr(failure, "message", None),
            "timestamp_ms": getattr(failure, "timestamp_ms", None),
            "details": getattr(failure, "details", None),
        }
        _append_json_line(self.failure_log, row)

    def add_media_reference(self, kind: str, path: str | Path) -> None:
        if kind not in {"screenshots", "recordings"}:
            raise SessionEvidenceError(f"media kind is not supported: {kind}")
        media_path = _existing_file(path, "media")
        suffixes = {
            "screenshots": {".png", ".jpg", ".jpeg"},
            "recordings": {".mp4", ".mov", ".mkv"},
        }
        if media_path.suffix.lower() not in suffixes[kind]:
            raise SessionEvidenceError(f"media file type is not supported: {media_path}")
        _validate_media_signature(media_path)
        self.media[kind].append(_relative_reference(media_path, self.session_dir, "media"))

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token

    def finish(self, ended_at: str) -> Path:
        ended_at = _required_text(ended_at, "ended_at")
        session_path = self.session_dir / "session.json"
        _reject_existing_file(session_path, "session")
        session = {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "ended_at": ended_at,
            "recording_manifest": self.recording_manifest,
            "initial_pose_log": _relative_reference(self.initial_pose_log, self.session_dir, "initial_pose_log"),
            "transform_log": _relative_reference(self.transform_log, self.session_dir, "transform_log"),
            "latency_log": _relative_reference(self.latency_log, self.session_dir, "latency_log"),
            "failure_log": _relative_reference(self.failure_log, self.session_dir, "failure_log"),
            "media": self.media,
        }
        session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
        return session_path


def _append_json_line(path: Path, row: dict[str, Any]) -> None:
    if not path.is_file():
        raise SessionEvidenceError(f"log file is missing: {path}")
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _initial_pose_row(pose: Any) -> dict[str, Any]:
    try:
        row = pose.to_dict()
    except Exception as exc:  # noqa: BLE001
        raise SessionEvidenceError(f"initial pose evidence is invalid: {exc}") from exc
    if not isinstance(row, dict):
        raise SessionEvidenceError("initial pose evidence must encode to an object")
    _validate_initial_pose_row(row, "initial_pose")
    return row


def _validate_initial_pose_row(row: dict[str, Any], label: str) -> None:
    try:
        if row["status"] != "InitialPoseAccepted":
            raise SessionEvidenceError(f"{label}.status must be InitialPoseAccepted")
        evidence = initial_pose.InitialPoseEvidence(
            mode=row["mode"],
            source_frame=row["source_frame"],
            target_frame=row["target_frame"],
            matrix4x4=row["matrix4x4"],
            timestamp_ms=row["timestamp_ms"],
            landmark_count=row["landmark_count"],
            reprojection_error_px=row["reprojection_error_px"],
            marker_points_used=row["marker_points_used"],
            operator_id=row.get("operator_id"),
            manual_reason=row.get("manual_reason"),
        )
        initial_pose.validate_initial_pose(evidence)
    except KeyError as exc:
        raise SessionEvidenceError(f"{label} missing field: {exc.args[0]}") from exc
    except initial_pose.InitialPoseError as exc:
        raise SessionEvidenceError(f"{label} violates initial pose contract: {exc}") from exc


def _existing_file(path: str | Path, label: str) -> Path:
    value = Path(path)
    if not value.is_file():
        raise SessionEvidenceError(f"{label} file is missing: {value}")
    return value


def _validate_media_signature(path: Path) -> None:
    suffix = path.suffix.lower()
    prefix = _read_prefix(path, 32)
    valid = False
    if suffix == ".png":
        valid = prefix.startswith(PNG_SIGNATURE)
    elif suffix in {".jpg", ".jpeg"}:
        valid = prefix.startswith(JPEG_SIGNATURE)
    elif suffix in {".mp4", ".mov"}:
        valid = len(prefix) >= MP4_FTYP_OFFSET + len(MP4_FTYP_SIGNATURE) and (
            prefix[MP4_FTYP_OFFSET : MP4_FTYP_OFFSET + len(MP4_FTYP_SIGNATURE)] == MP4_FTYP_SIGNATURE
        )
    elif suffix == ".mkv":
        valid = prefix.startswith(MKV_SIGNATURE)
    if not valid:
        raise SessionEvidenceError(f"media signature is invalid: {path}")


def _read_prefix(path: Path, byte_count: int) -> bytes:
    with path.open("rb") as handle:
        return handle.read(byte_count)


def _non_negative_number(value: int | float, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SessionEvidenceError(f"{label} must be numeric")
    if not math.isfinite(value) or value < 0:
        raise SessionEvidenceError(f"{label} must be non-negative")
    return float(value)


def _reject_existing_file(path: Path, label: str) -> None:
    if path.exists():
        raise SessionEvidenceError(f"{label} file already exists: {path}")


def _relative_reference(path: Path, root: Path, label: str) -> str:
    resolved_root = root.resolve()
    resolved_path = path.resolve()
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError as exc:
        raise SessionEvidenceError(f"{label} must be inside session_dir: {path}") from exc


def _portable_reference(path: Path, root: Path) -> str:
    resolved_root = root.resolve()
    resolved_path = path.resolve()
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError:
        return str(resolved_path)


def _required_text(value: str, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise SessionEvidenceError(f"{label} is required")
    return value
