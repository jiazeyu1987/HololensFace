#!/usr/bin/env python
"""Command entry point for real FieldSession registration frames."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Callable, TextIO


ROOT = Path(__file__).resolve().parents[1]
FIELD_SESSION_ASSEMBLY_PATH = ROOT / "RegistrationService" / "field_session_assembly.py"
SESSION_RUNNER_PATH = ROOT / "RegistrationService" / "session_runner.py"
SESSION_REPORT_PATH = ROOT / "Verification" / "session_report.py"
DEFAULT_CONFIG_PATH = ROOT / "Verification" / "prereqs.local.json"
DEFAULT_LOCK_PATH = ROOT / "Verification" / "upstream.lock.json"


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


field_session_assembly = _load_module(
    "head_registration_field_session_assembly_for_app",
    FIELD_SESSION_ASSEMBLY_PATH,
)
session_runner = _load_module("head_registration_session_runner_for_app", SESSION_RUNNER_PATH)
session_report = _load_module("head_registration_session_report_for_app", SESSION_REPORT_PATH)


class FieldSessionAppError(RuntimeError):
    """Raised when the FieldSession command cannot run a verified field boundary."""


@dataclass(frozen=True)
class FieldSessionFrameRecord:
    sequence_id: int
    unity_bytes_sent: int
    latency_ms: float

    @classmethod
    def from_frame_result(cls, result: object) -> "FieldSessionFrameRecord":
        return cls(
            sequence_id=_non_negative_integer(getattr(result, "sequence_id", None), "frame_result.sequence_id"),
            unity_bytes_sent=_non_negative_integer(
                getattr(result, "unity_bytes_sent", None),
                "frame_result.unity_bytes_sent",
            ),
            latency_ms=_non_negative_number(getattr(result, "latency_ms", None), "frame_result.latency_ms"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "sequence_id": self.sequence_id,
            "unity_bytes_sent": self.unity_bytes_sent,
            "latency_ms": self.latency_ms,
        }


@dataclass(frozen=True)
class FieldSessionRunRecord:
    status: str
    evidence_mode: str
    start_sequence_id: int
    completed_frame_count: int
    unity_bytes_sent: int
    latency_ms: float
    frame_results: tuple[FieldSessionFrameRecord, ...]
    session_manifest: Path | None = None
    report_output: Path | None = None
    report: dict[str, Any] | None = None

    @classmethod
    def from_step_result(cls, result: object, *, sequence_id: int) -> "FieldSessionRunRecord":
        status = _required_text(getattr(result, "status", None), "status")
        evidence_mode = _required_text(getattr(result, "evidence_mode", None), "evidence_mode")
        unity_bytes_sent = _non_negative_integer(getattr(result, "unity_bytes_sent", None), "unity_bytes_sent")
        latency_ms = _non_negative_number(getattr(result, "latency_ms", None), "latency_ms")
        start_sequence_id = _non_negative_integer(sequence_id, "sequence_id")
        frame_record = FieldSessionFrameRecord(
            sequence_id=start_sequence_id,
            unity_bytes_sent=unity_bytes_sent,
            latency_ms=latency_ms,
        )
        return cls(
            status=status,
            evidence_mode=evidence_mode,
            start_sequence_id=start_sequence_id,
            completed_frame_count=1,
            unity_bytes_sent=unity_bytes_sent,
            latency_ms=latency_ms,
            frame_results=(frame_record,),
        )

    @classmethod
    def from_sequence_result(cls, result: object) -> "FieldSessionRunRecord":
        status = _required_text(getattr(result, "status", None), "status")
        evidence_mode = _required_text(getattr(result, "evidence_mode", None), "evidence_mode")
        start_sequence_id = _non_negative_integer(
            getattr(result, "start_sequence_id", None),
            "start_sequence_id",
        )
        completed_frame_count = _positive_integer(
            getattr(result, "completed_frame_count", None),
            "completed_frame_count",
        )
        raw_frames = getattr(result, "frame_results", None)
        if not isinstance(raw_frames, tuple):
            raise FieldSessionAppError("frame_results must be a tuple")
        if len(raw_frames) != completed_frame_count:
            raise FieldSessionAppError("completed_frame_count must match frame_results")
        frame_records = tuple(FieldSessionFrameRecord.from_frame_result(item) for item in raw_frames)
        return cls(
            status=status,
            evidence_mode=evidence_mode,
            start_sequence_id=start_sequence_id,
            completed_frame_count=completed_frame_count,
            unity_bytes_sent=sum(item.unity_bytes_sent for item in frame_records),
            latency_ms=max(item.latency_ms for item in frame_records),
            frame_results=frame_records,
        )

    def with_session_report(
        self,
        *,
        session_manifest: Path,
        report_output: Path | None,
        report: dict[str, Any] | None,
    ) -> "FieldSessionRunRecord":
        return FieldSessionRunRecord(
            status=self.status,
            evidence_mode=self.evidence_mode,
            start_sequence_id=self.start_sequence_id,
            completed_frame_count=self.completed_frame_count,
            unity_bytes_sent=self.unity_bytes_sent,
            latency_ms=self.latency_ms,
            frame_results=self.frame_results,
            session_manifest=session_manifest,
            report_output=report_output,
            report=report,
        )

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "status": self.status,
            "evidence_mode": self.evidence_mode,
            "start_sequence_id": self.start_sequence_id,
            "completed_frame_count": self.completed_frame_count,
            "unity_bytes_sent": self.unity_bytes_sent,
            "latency_ms": self.latency_ms,
            "frame_results": [item.to_dict() for item in self.frame_results],
        }
        if self.session_manifest is not None:
            payload["session_manifest"] = _path_text(self.session_manifest)
        if self.report_output is not None:
            payload["report_output"] = _path_text(self.report_output)
        if self.report is not None:
            payload["report"] = self.report
        return payload


def run_field_session_from_config(
    *,
    config_path: str | Path = DEFAULT_CONFIG_PATH,
    lock_path: str | Path | None = DEFAULT_LOCK_PATH,
    sequence_id: int = 0,
    frame_count: int = 1,
    finish_at: str | None = None,
    report_output_path: str | Path | None = None,
    screenshot_paths: list[str | Path] | tuple[str | Path, ...] | None = None,
    recording_paths: list[str | Path] | tuple[str | Path, ...] | None = None,
    clock_ms: Callable[[], int] | None = None,
) -> FieldSessionRunRecord:
    sequence = _non_negative_integer(sequence_id, "sequence_id")
    frames = _positive_integer(frame_count, "frame_count")
    finish_timestamp = _optional_text(finish_at, "finish_at")
    screenshots = _media_paths(screenshot_paths, "screenshot_paths")
    recordings = _media_paths(recording_paths, "recording_paths")
    if report_output_path is not None and finish_timestamp is None:
        raise FieldSessionAppError("finish_at is required when report_output_path is provided")
    if (screenshots or recordings) and finish_timestamp is None:
        raise FieldSessionAppError("finish_at is required when media evidence is provided")
    components = field_session_assembly.build_field_session_components_from_prereq_config(
        config_path=Path(config_path),
        lock_path=Path(lock_path) if lock_path is not None else None,
    )
    evidence_mode = _required_text(getattr(components, "evidence_mode", None), "components.evidence_mode")
    if evidence_mode != "FieldSession":
        raise FieldSessionAppError("FieldSession evidence is required for the live command")

    if frames == 1:
        step_result = session_runner.run_single_frame_registration_session(
            service_app=components.service_app,
            stream_session=components.stream_session,
            frame_input_builder=components.frame_input_builder,
            display_mapping_provider=components.display_mapping_provider,
            unity_sender=components.unity_sender,
            evidence_writer=components.evidence_writer,
            depth_metrics_recorder=components.depth_metrics_recorder,
            sequence_id=sequence,
            evidence_mode=evidence_mode,
            clock_ms=clock_ms,
        )
        run_record = FieldSessionRunRecord.from_step_result(step_result, sequence_id=sequence)
    else:
        sequence_result = session_runner.run_registration_frame_sequence(
            service_app=components.service_app,
            stream_session=components.stream_session,
            frame_input_builder=components.frame_input_builder,
            display_mapping_provider=components.display_mapping_provider,
            unity_sender=components.unity_sender,
            evidence_writer=components.evidence_writer,
            depth_metrics_recorder=components.depth_metrics_recorder,
            start_sequence_id=sequence,
            frame_count=frames,
            evidence_mode=evidence_mode,
            clock_ms=clock_ms,
        )
        run_record = FieldSessionRunRecord.from_sequence_result(sequence_result)
    return _finish_and_report(
        run_record,
        evidence_writer=components.evidence_writer,
        finish_at=finish_timestamp,
        report_output_path=report_output_path,
        screenshot_paths=screenshots,
        recording_paths=recordings,
    )


def run_field_session_once_from_config(
    *,
    config_path: str | Path = DEFAULT_CONFIG_PATH,
    lock_path: str | Path | None = DEFAULT_LOCK_PATH,
    sequence_id: int = 0,
    clock_ms: Callable[[], int] | None = None,
) -> FieldSessionRunRecord:
    return run_field_session_from_config(
        config_path=config_path,
        lock_path=lock_path,
        sequence_id=sequence_id,
        frame_count=1,
        clock_ms=clock_ms,
    )


def main(argv: list[str] | None = None, *, output: TextIO | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run HoloLens 2 markerless FieldSession registration frames.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="Path to prereqs.local.json.")
    parser.add_argument("--lock", default=str(DEFAULT_LOCK_PATH), help="Path to upstream lock JSON.")
    parser.add_argument("--sequence-id", default=0, type=int, help="First Unity message sequence id.")
    parser.add_argument("--frame-count", default=1, type=int, help="Number of connected frames to process.")
    parser.add_argument("--finish-at", default=None, help="Session end timestamp to write session.json.")
    parser.add_argument("--report-output", default=None, help="Path to write a field evidence report JSON.")
    parser.add_argument("--screenshot", action="append", default=[], help="Screenshot evidence to attach before finish.")
    parser.add_argument("--recording", action="append", default=[], help="Recording evidence to attach before finish.")
    args = parser.parse_args(argv)

    stream = output or sys.stdout
    try:
        record = run_field_session_from_config(
            config_path=args.config,
            lock_path=args.lock,
            sequence_id=args.sequence_id,
            frame_count=args.frame_count,
            finish_at=args.finish_at,
            report_output_path=args.report_output,
            screenshot_paths=args.screenshot,
            recording_paths=args.recording,
        )
    except Exception as exc:  # noqa: BLE001
        stream.write(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2) + "\n")
        return 2

    stream.write(json.dumps({"ok": True, "run": record.to_dict()}, ensure_ascii=False, indent=2) + "\n")
    return 0


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise FieldSessionAppError(f"{label} is required")
    return value


def _optional_text(value: object, label: str) -> str | None:
    if value is None:
        return None
    return _required_text(value, label)


def _path_text(path: Path) -> str:
    return path.as_posix()


def _media_paths(values: object, label: str) -> tuple[Path, ...]:
    if values is None:
        return ()
    if not isinstance(values, (list, tuple)):
        raise FieldSessionAppError(f"{label} must be a list")
    paths: list[Path] = []
    for value in values:
        if not isinstance(value, (str, Path)) or not str(value):
            raise FieldSessionAppError(f"{label} entries must be paths")
        paths.append(Path(value))
    return tuple(paths)


def _finish_and_report(
    run_record: FieldSessionRunRecord,
    *,
    evidence_writer: object,
    finish_at: str | None,
    report_output_path: str | Path | None,
    screenshot_paths: tuple[Path, ...],
    recording_paths: tuple[Path, ...],
) -> FieldSessionRunRecord:
    if finish_at is None:
        return run_record
    _attach_media(evidence_writer, "screenshots", screenshot_paths)
    _attach_media(evidence_writer, "recordings", recording_paths)
    finish = getattr(evidence_writer, "finish", None)
    if not callable(finish):
        raise FieldSessionAppError("evidence_writer.finish is required to finalize a session")
    try:
        session_manifest = Path(finish(finish_at))
    except Exception as exc:  # noqa: BLE001
        raise FieldSessionAppError(f"session finalization failed: {exc}") from exc
    if report_output_path is None:
        _require_existing_session_manifest(session_manifest)
        return run_record.with_session_report(
            session_manifest=session_manifest,
            report_output=None,
            report=None,
        )
    output_path = Path(report_output_path)
    try:
        report = session_report.write_session_report_file(session_manifest, output_path)
    except Exception as exc:  # noqa: BLE001
        raise FieldSessionAppError(f"session report export failed: {exc}") from exc
    if not isinstance(report, dict):
        raise FieldSessionAppError("session report export must return an object")
    return run_record.with_session_report(
        session_manifest=session_manifest,
        report_output=output_path,
        report=report,
    )


def _attach_media(evidence_writer: object, kind: str, paths: tuple[Path, ...]) -> None:
    if not paths:
        return
    add_media_reference = getattr(evidence_writer, "add_media_reference", None)
    if not callable(add_media_reference):
        raise FieldSessionAppError("evidence_writer.add_media_reference is required for media evidence")
    for path in paths:
        try:
            add_media_reference(kind, path)
        except Exception as exc:  # noqa: BLE001
            raise FieldSessionAppError(f"{kind} media evidence failed: {exc}") from exc


def _require_existing_session_manifest(session_manifest: Path) -> None:
    if not session_manifest.is_file():
        raise FieldSessionAppError(f"session_manifest file is required: {session_manifest}")


def _non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldSessionAppError(f"{label} must be an integer")
    if value < 0:
        raise FieldSessionAppError(f"{label} must be non-negative")
    return value


def _non_negative_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FieldSessionAppError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise FieldSessionAppError(f"{label} must be finite")
    if number < 0.0:
        raise FieldSessionAppError(f"{label} must be non-negative")
    return number


def _positive_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldSessionAppError(f"{label} must be an integer")
    if value <= 0:
        raise FieldSessionAppError(f"{label} must be positive")
    return value


if __name__ == "__main__":
    raise SystemExit(main())
