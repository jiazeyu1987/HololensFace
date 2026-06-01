#!/usr/bin/env python
"""Field session evidence report builder for markerless head registration."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
RECORDING_MANIFEST_PATH = ROOT / "Verification" / "recording_manifest.py"
INITIAL_POSE_PATH = ROOT / "RegistrationService" / "initial_pose.py"


class SessionReportError(ValueError):
    """Raised when field-session evidence is incomplete or invalid."""


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


contracts = _load_module("head_registration_contracts_for_report", CONTRACTS_PATH)
recording_manifest = _load_module("head_registration_recording_manifest_for_report", RECORDING_MANIFEST_PATH)
initial_pose = _load_module("head_registration_initial_pose_for_report", INITIAL_POSE_PATH)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
MP4_FTYP_OFFSET = 4
MP4_FTYP_SIGNATURE = b"ftyp"
MKV_SIGNATURE = b"\x1aE\xdf\xa3"


def build_session_report_file(session_path: Path) -> dict[str, Any]:
    if not session_path.is_file():
        raise SessionReportError(f"session file is missing: {session_path}")
    try:
        session = json.loads(session_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SessionReportError(f"session JSON is invalid: {exc}") from exc
    if not isinstance(session, dict):
        raise SessionReportError("session file must contain an object")
    return build_session_report(session, session_path.parent)


def write_session_report_file(session_path: Path, output_path: Path) -> dict[str, Any]:
    if not output_path.parent.is_dir():
        raise SessionReportError(f"output directory is missing: {output_path.parent}")
    report = build_session_report_file(session_path)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def build_session_report(session: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    session_id = _required_text(session, "session_id")
    started_at = _required_text(session, "started_at")
    ended_at = _required_text(session, "ended_at")

    recording_path = _existing_file(session, "recording_manifest", base_dir)
    recording_report = recording_manifest.validate_manifest_file(recording_path)
    if not recording_report.get("ok"):
        errors = recording_report.get("errors", [])
        raise SessionReportError("recording_manifest is invalid: " + "; ".join(str(error) for error in errors))

    initial_pose_rows = _read_jsonl(_existing_file(session, "initial_pose_log", base_dir), "initial_pose_log")
    transform_rows = _read_jsonl(_existing_file(session, "transform_log", base_dir), "transform_log")
    latency_rows = _read_jsonl(_existing_file(session, "latency_log", base_dir), "latency_log")
    failure_rows = _read_jsonl(_existing_file(session, "failure_log", base_dir), "failure_log")
    media = _validate_media(session, base_dir)

    initial_poses = [
        _initial_pose_from_dict(row, f"initial_pose_log line {index + 1}")
        for index, row in enumerate(initial_pose_rows)
    ]
    registrations = [_registration_from_dict(row, f"transform_log line {index + 1}") for index, row in enumerate(transform_rows)]
    registered = [item for item in registrations if item.status == "Registered"]
    if not initial_poses:
        raise SessionReportError("initial pose evidence is required")
    if not registered:
        raise SessionReportError("registered transform evidence is required")
    if len(initial_poses) != len(registered):
        raise SessionReportError("initial pose evidence count must match registered transform count")

    latencies = [_latency_from_dict(row, f"latency_log line {index + 1}") for index, row in enumerate(latency_rows)]
    if not latencies:
        raise SessionReportError("latency evidence is required")

    failures = [_failure_from_dict(row, f"failure_log line {index + 1}") for index, row in enumerate(failure_rows)]
    if not failures:
        raise SessionReportError("failure event evidence is required")

    qualities = [item.quality for item in registered]
    capture_to_result = [item["capture_to_result_ms"] for item in latencies]

    return {
        "session_id": session_id,
        "started_at": started_at,
        "ended_at": ended_at,
        "recording_manifest": _required_text(session, "recording_manifest"),
        "registered_transform_count": len(registered),
        "failure_event_count": len(failures),
        "failure_codes": [item.code for item in failures],
        "initial_pose": _initial_pose_summary(initial_poses),
        "latency": {
            "record_count": len(latencies),
            "capture_to_result_ms_avg": sum(capture_to_result) / len(capture_to_result),
            "capture_to_result_ms_max": max(capture_to_result),
        },
        "quality": {
            "min_roi_confidence": min(item.roi_confidence for item in qualities),
            "min_valid_depth_points": min(item.valid_depth_points for item in qualities),
            "min_icp_fitness": min(item.icp_fitness for item in qualities),
            "max_transform_age_ms": max(item.transform_age_ms for item in qualities),
            "min_consecutive_pass_frames": min(item.consecutive_pass_frames for item in qualities),
        },
        "errors": {
            "max_pnp_reprojection_error_px": max(item.pnp_reprojection_error_px for item in qualities),
            "max_icp_inlier_rmse_m": max(item.icp_inlier_rmse_m for item in qualities),
        },
        "media": media,
    }


def _initial_pose_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    mode_counts: dict[str, int] = {}
    manual_records: list[dict[str, Any]] = []
    for record in records:
        mode = record["mode"]
        mode_counts[mode] = mode_counts.get(mode, 0) + 1
        if mode == "ManualCoarseAlignment":
            manual_records.append(
                {
                    "timestamp_ms": record["timestamp_ms"],
                    "operator_id": record["operator_id"],
                    "manual_reason": record["manual_reason"],
                    "marker_points_used": record["marker_points_used"],
                }
            )
    return {
        "record_count": len(records),
        "mode_counts": mode_counts,
        "manual_coarse_alignment_count": len(manual_records),
        "manual_records": manual_records,
    }


def _read_jsonl(path: Path, label: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SessionReportError(f"{label} line {line_number} JSON is invalid: {exc}") from exc
        if not isinstance(value, dict):
            raise SessionReportError(f"{label} line {line_number} must contain an object")
        rows.append(value)
    return rows


def _initial_pose_from_dict(data: dict[str, Any], label: str) -> dict[str, Any]:
    try:
        if data["status"] != "InitialPoseAccepted":
            raise SessionReportError(f"{label}.status must be InitialPoseAccepted")
        evidence = initial_pose.InitialPoseEvidence(
            mode=data["mode"],
            source_frame=data["source_frame"],
            target_frame=data["target_frame"],
            matrix4x4=data["matrix4x4"],
            timestamp_ms=data["timestamp_ms"],
            landmark_count=data["landmark_count"],
            reprojection_error_px=data["reprojection_error_px"],
            marker_points_used=data["marker_points_used"],
            operator_id=data.get("operator_id"),
            manual_reason=data.get("manual_reason"),
        )
        record = initial_pose.validate_initial_pose(evidence)
        return record.to_dict()
    except KeyError as exc:
        raise SessionReportError(f"{label} missing field: {exc.args[0]}") from exc
    except initial_pose.InitialPoseError as exc:
        raise SessionReportError(f"{label} violates initial pose contract: {exc}") from exc


def _registration_from_dict(data: dict[str, Any], label: str):
    try:
        quality = _quality_from_dict(data["quality"], f"{label}.quality")
        transform = None
        if data.get("transform") is not None:
            transform = _transform_from_dict(data["transform"], f"{label}.transform")
        failure = None
        if data.get("failure") is not None:
            failure = _failure_from_dict(data["failure"], f"{label}.failure")
        result = contracts.RegistrationResult(
            status=data["status"],
            transform=transform,
            quality=quality,
            failure=failure,
        )
        result.validate()
        return result
    except KeyError as exc:
        raise SessionReportError(f"{label} missing field: {exc.args[0]}") from exc
    except contracts.ContractError as exc:
        raise SessionReportError(f"{label} violates registration contract: {exc}") from exc


def _transform_from_dict(data: dict[str, Any], label: str):
    try:
        transform = contracts.TransformRecord(
            source_frame=data["source_frame"],
            target_frame=data["target_frame"],
            purpose=data["purpose"],
            matrix4x4=data["matrix4x4"],
            timestamp_ms=data["timestamp_ms"],
            quality=_quality_from_dict(data["quality"], f"{label}.quality"),
        )
        transform.validate()
        return transform
    except KeyError as exc:
        raise SessionReportError(f"{label} missing field: {exc.args[0]}") from exc
    except contracts.ContractError as exc:
        raise SessionReportError(f"{label} violates transform contract: {exc}") from exc


def _quality_from_dict(data: dict[str, Any], label: str):
    if not isinstance(data, dict):
        raise SessionReportError(f"{label} must contain an object")
    try:
        quality = contracts.QualityMetrics(
            roi_confidence=data["roi_confidence"],
            valid_depth_points=data["valid_depth_points"],
            pnp_reprojection_error_px=data["pnp_reprojection_error_px"],
            icp_fitness=data["icp_fitness"],
            icp_inlier_rmse_m=data["icp_inlier_rmse_m"],
            transform_age_ms=data["transform_age_ms"],
            consecutive_pass_frames=data["consecutive_pass_frames"],
        )
    except KeyError as exc:
        raise SessionReportError(f"{label} missing field: {exc.args[0]}") from exc
    return quality


def _failure_from_dict(data: dict[str, Any], label: str):
    if not isinstance(data, dict):
        raise SessionReportError(f"{label} must contain an object")
    try:
        failure = contracts.FailureState(
            code=data["code"],
            severity=data["severity"],
            message=data["message"],
            timestamp_ms=data["timestamp_ms"],
            details=data.get("details"),
        )
        failure.validate()
        return failure
    except KeyError as exc:
        raise SessionReportError(f"{label} missing field: {exc.args[0]}") from exc
    except contracts.ContractError as exc:
        raise SessionReportError(f"{label} violates failure contract: {exc}") from exc


def _latency_from_dict(data: dict[str, Any], label: str) -> dict[str, float]:
    timestamp_ms = data.get("timestamp_ms")
    capture_to_result_ms = data.get("capture_to_result_ms")
    if (
        isinstance(timestamp_ms, bool)
        or not isinstance(timestamp_ms, (int, float))
        or not math.isfinite(timestamp_ms)
        or timestamp_ms < 0
    ):
        raise SessionReportError(f"{label}.timestamp_ms must be non-negative")
    if (
        isinstance(capture_to_result_ms, bool)
        or not isinstance(capture_to_result_ms, (int, float))
        or not math.isfinite(capture_to_result_ms)
        or capture_to_result_ms < 0
    ):
        raise SessionReportError(f"{label}.capture_to_result_ms must be non-negative")
    return {
        "timestamp_ms": float(timestamp_ms),
        "capture_to_result_ms": float(capture_to_result_ms),
    }


def _validate_media(session: dict[str, Any], base_dir: Path) -> dict[str, list[str]]:
    media = session.get("media")
    if not isinstance(media, dict):
        raise SessionReportError("media is required")
    screenshots = _media_list(media, "screenshots", {".png", ".jpg", ".jpeg"}, base_dir)
    recordings = _media_list(media, "recordings", {".mp4", ".mov", ".mkv"}, base_dir)
    if not screenshots and not recordings:
        raise SessionReportError("at least one screenshot or recording reference is required")
    return {"screenshots": screenshots, "recordings": recordings}


def _media_list(media: dict[str, Any], key: str, allowed_suffixes: set[str], base_dir: Path) -> list[str]:
    values = media.get(key, [])
    if not isinstance(values, list):
        raise SessionReportError(f"media.{key} must be a list")
    refs: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value:
            raise SessionReportError(f"media.{key} entries must be paths")
        if Path(value).suffix.lower() not in allowed_suffixes:
            raise SessionReportError(f"media.{key} has unsupported file type: {value}")
        media_path = _require_file(value, base_dir, f"media.{key}")
        _validate_media_signature(media_path, f"media.{key}")
        refs.append(value)
    return refs


def _existing_file(parent: dict[str, Any], key: str, base_dir: Path) -> Path:
    value = _required_text(parent, key)
    return _require_file(value, base_dir, key)


def _require_file(raw_path: str, base_dir: Path, label: str) -> Path:
    candidate = Path(raw_path)
    resolved = candidate if candidate.is_absolute() else base_dir / candidate
    if not resolved.is_file():
        raise SessionReportError(f"{label} file is missing: {raw_path}")
    return resolved


def _validate_media_signature(path: Path, label: str) -> None:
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
        raise SessionReportError(f"{label} file signature is invalid: {path}")


def _read_prefix(path: Path, byte_count: int) -> bytes:
    with path.open("rb") as handle:
        return handle.read(byte_count)


def _required_text(parent: dict[str, Any], key: str) -> str:
    value = parent.get(key)
    if not isinstance(value, str) or not value:
        raise SessionReportError(f"{key} is required")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a HoloLens 2 head-registration field evidence report.")
    parser.add_argument("session", help="Path to the session evidence manifest.")
    parser.add_argument("output", help="Path to write the report JSON.")
    args = parser.parse_args()
    try:
        write_session_report_file(Path(args.session), Path(args.output))
    except SessionReportError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"ok": True, "report": args.output}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
