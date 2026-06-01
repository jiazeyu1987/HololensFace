"""Validation for real outdoor HoloLens 2 RGB/depth recording manifests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def validate_manifest_file(
    path: Path,
    *,
    expected_session_id: str | None = None,
    expected_min_frame_count: int | None = None,
    expected_depth_mode: str | None = None,
) -> dict[str, Any]:
    if not path.exists():
        return {"ok": False, "errors": [f"manifest file is missing: {path}"]}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"ok": False, "errors": [f"manifest JSON is invalid: {exc}"]}
    return validate_manifest(
        manifest,
        base_dir=path.parent,
        expected_session_id=expected_session_id,
        expected_min_frame_count=expected_min_frame_count,
        expected_depth_mode=expected_depth_mode,
    )


def validate_manifest(
    manifest: dict[str, Any],
    base_dir: Path | None = None,
    *,
    expected_session_id: str | None = None,
    expected_min_frame_count: int | None = None,
    expected_depth_mode: str | None = None,
) -> dict[str, Any]:
    errors: list[str] = []

    _require_non_empty(manifest, "session_id", errors)
    if expected_session_id is not None and manifest.get("session_id") != expected_session_id:
        errors.append("session_id must match expected session_id")
    if manifest.get("capture_type") != "real_hololens2":
        errors.append("capture_type must be real_hololens2")
    if manifest.get("markerless") is not True:
        errors.append("markerless must be true")
    if manifest.get("uses_marker_points") is not False:
        errors.append("uses_marker_points must be false")

    device = _require_object(manifest, "device", errors)
    if device:
        if device.get("model") != "HoloLens 2":
            errors.append("device.model must be HoloLens 2")
        if device.get("research_mode") is not True:
            errors.append("device.research_mode must be true")
        if device.get("developer_mode") is not True:
            errors.append("device.developer_mode must be true")
        depth_modes = device.get("depth_modes")
        if not isinstance(depth_modes, list) or not any(mode in {"AHAT", "LONG_THROW"} for mode in depth_modes):
            errors.append("device.depth_modes must include AHAT or LONG_THROW")
        elif expected_depth_mode is not None and expected_depth_mode not in depth_modes:
            errors.append(f"device.depth_modes must include expected depth mode {expected_depth_mode}")

    environment = _require_object(manifest, "environment", errors)
    if environment:
        for key in ("location_type", "illumination", "occlusion", "subject_posture"):
            _require_non_empty(environment, key, errors, prefix="environment")
        distance = environment.get("distance_m")
        if not isinstance(distance, (int, float)) or not (0.0 < float(distance) <= 5.0):
            errors.append("environment.distance_m must be a positive number no greater than 5.0")

    streams = _require_object(manifest, "streams", errors)
    if streams:
        _validate_stream(
            streams,
            "rgb",
            errors,
            require_unit=False,
            base_dir=base_dir,
            expected_min_frame_count=expected_min_frame_count,
        )
        _validate_stream(
            streams,
            "depth",
            errors,
            require_unit=True,
            base_dir=base_dir,
            expected_min_frame_count=expected_min_frame_count,
        )
        _validate_stream(
            streams,
            "pose",
            errors,
            require_unit=False,
            base_dir=base_dir,
            expected_min_frame_count=expected_min_frame_count,
        )

    head_model = _require_object(manifest, "head_model", errors)
    if head_model:
        model_path = head_model.get("path")
        _require_non_empty(head_model, "path", errors, prefix="head_model")
        if isinstance(model_path, str) and model_path and base_dir is not None:
            _require_existing_file(model_path, base_dir, "head_model.path", errors)
        if head_model.get("unit") != "m":
            errors.append("head_model.unit must be m")
        if head_model.get("orientation") not in {"RAS", "LPS"}:
            errors.append("head_model.orientation must be RAS or LPS")

    evidence = _require_object(manifest, "evidence", errors)
    if evidence:
        _require_non_empty(evidence, "operator", errors, prefix="evidence")
        _require_non_empty(evidence, "recorded_at", errors, prefix="evidence")

    return {"ok": not errors, "errors": errors}


def _validate_stream(
    streams: dict[str, Any],
    stream_name: str,
    errors: list[str],
    *,
    require_unit: bool,
    base_dir: Path | None,
    expected_min_frame_count: int | None,
) -> None:
    stream = streams.get(stream_name)
    if not isinstance(stream, dict):
        errors.append(f"streams.{stream_name} is required")
        return
    path = stream.get("path")
    if not isinstance(path, str) or not path:
        errors.append(f"streams.{stream_name}.path is required")
    elif Path(path).suffix.lower() not in {".json", ".jsonl", ".csv"}:
        errors.append(f"streams.{stream_name}.path must reference an index or frame sequence")
    elif base_dir is not None:
        _require_existing_file(path, base_dir, f"streams.{stream_name}.path", errors)
    frame_count = stream.get("frame_count")
    if isinstance(frame_count, bool) or not isinstance(frame_count, int) or frame_count <= 0:
        errors.append(f"streams.{stream_name}.frame_count must be positive")
    elif expected_min_frame_count is not None and frame_count < expected_min_frame_count:
        errors.append(
            f"streams.{stream_name}.frame_count must be at least expected frame count {expected_min_frame_count}"
        )
    if require_unit and stream.get("unit") != "m":
        errors.append(f"streams.{stream_name}.unit must be m")


def _require_existing_file(raw_path: str, base_dir: Path, dotted_key: str, errors: list[str]) -> None:
    candidate = Path(raw_path)
    resolved = candidate if candidate.is_absolute() else base_dir / candidate
    if not resolved.is_file():
        errors.append(f"{dotted_key} file is missing: {raw_path}")


def _require_object(parent: dict[str, Any], key: str, errors: list[str]) -> dict[str, Any] | None:
    value = parent.get(key)
    if not isinstance(value, dict):
        errors.append(f"{key} is required")
        return None
    return value


def _require_non_empty(parent: dict[str, Any], key: str, errors: list[str], *, prefix: str | None = None) -> None:
    value = parent.get(key)
    dotted = f"{prefix}.{key}" if prefix else key
    if not isinstance(value, str) or not value:
        errors.append(f"{dotted} is required")
