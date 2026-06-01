#!/usr/bin/env python
"""Fail-fast field acceptance workflow for HoloLens 2 head registration."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Callable, TextIO


ROOT = Path(__file__).resolve().parents[1]
VERIFICATION_ROOT = ROOT / "Verification"
DEFAULT_CONFIG_PATH = VERIFICATION_ROOT / "prereqs.local.json"
DEFAULT_LOCK_PATH = VERIFICATION_ROOT / "upstream.lock.json"
DEFAULT_PROJECT = ROOT / "UnityClient"
DEFAULT_UNITY_ASSET = "Assets/HeadModels/SubjectHead.obj"
DEFAULT_SCENE_ASSET = "Assets/Scenes/MarkerlessHeadRegistration.unity"
DEFAULT_BUILD_ROOT = ROOT / "UnityClientBuild"
DEFAULT_SCENE_LOG = DEFAULT_BUILD_ROOT / "unity-scene.log"
DEFAULT_BUILD_OUTPUT = DEFAULT_BUILD_ROOT / "HoloLensUwp"
DEFAULT_BUILD_LOG = DEFAULT_BUILD_ROOT / "unity-build.log"
DEFAULT_PACKAGE_OUTPUT = DEFAULT_BUILD_ROOT / "AppPackages"
DEFAULT_PACKAGE_LOG = DEFAULT_BUILD_ROOT / "msbuild-package.log"

CHECK_PREREQS_PATH = VERIFICATION_ROOT / "check_prereqs.py"
PREPARE_CLIENT_PATH = VERIFICATION_ROOT / "prepare_unity_client.py"
BUILD_CLIENT_PATH = VERIFICATION_ROOT / "build_unity_client.py"
PACKAGE_CLIENT_PATH = VERIFICATION_ROOT / "package_unity_uwp.py"
DEPLOY_CLIENT_PATH = VERIFICATION_ROOT / "deploy_hololens_app.py"
FIELD_SESSION_APP_PATH = ROOT / "RegistrationService" / "field_session_app.py"
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
SESSION_REPORT_PATH = VERIFICATION_ROOT / "session_report.py"
RECORDING_MANIFEST_PATH = VERIFICATION_ROOT / "recording_manifest.py"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
MP4_FTYP_OFFSET = 4
MP4_FTYP_SIGNATURE = b"ftyp"
MKV_SIGNATURE = b"\x1aE\xdf\xa3"
REQUESTED_MEDIA_SUFFIXES = {
    "screenshots": {".png", ".jpg", ".jpeg"},
    "recordings": {".mp4", ".mov", ".mkv"},
}


class FieldAcceptanceError(RuntimeError):
    """Raised when the field acceptance workflow cannot produce required evidence."""


class FieldAcceptancePreconditionError(FieldAcceptanceError):
    """Raised when workstation, device, data, or asset preconditions are absent."""

    def __init__(self, message: str, missing: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.missing = tuple(missing or ())


@dataclass(frozen=True)
class FieldAcceptanceConfig:
    unity_editor_path: Path
    msbuild_path: Path = Path("msbuild")
    prereq_config_path: Path = DEFAULT_CONFIG_PATH
    lock_path: Path = DEFAULT_LOCK_PATH
    unity_project_path: Path = DEFAULT_PROJECT
    unity_asset_path: str = DEFAULT_UNITY_ASSET
    scene_asset_path: str = DEFAULT_SCENE_ASSET
    scene_log_path: Path = DEFAULT_SCENE_LOG
    build_output_path: Path = DEFAULT_BUILD_OUTPUT
    build_log_path: Path = DEFAULT_BUILD_LOG
    package_output_path: Path = DEFAULT_PACKAGE_OUTPUT
    package_log_path: Path = DEFAULT_PACKAGE_LOG
    device_portal_url: str = ""
    device_portal_username: str = ""
    device_portal_password: str = ""
    device_package_family_name: str = ""
    device_app_id: str = ""
    device_process_image_name: str = ""
    device_install_poll_count: int | None = None
    sequence_id: int = 0
    frame_count: int = 3
    finish_at: str | None = None
    report_output_path: Path | None = None
    screenshot_paths: tuple[Path, ...] = ()
    recording_paths: tuple[Path, ...] = ()


@dataclass(frozen=True)
class FieldAcceptanceRecord:
    prereq_checked_count: int
    unity_prepare: dict[str, Any]
    unity_build: dict[str, str]
    unity_package: dict[str, str]
    device_deploy: dict[str, Any]
    field_session: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "prerequisites": {"checked_count": self.prereq_checked_count},
            "unity_client": {
                "prepare": self.unity_prepare,
                "build": self.unity_build,
                "package": self.unity_package,
            },
            "hololens_device": {"deploy": self.device_deploy},
            "field_session": self.field_session,
        }


PrereqRunner = Callable[[Path, Path], dict[str, Any]]
UnityPreparer = Callable[[Any], object]
UnityBuilder = Callable[[Any], object]
DeviceDeployer = Callable[[Any], object]
FieldRunner = Callable[..., object]


def _load_module(module_name: str, module_path: Path):
    existing = sys.modules.get(module_name)
    if existing is not None and Path(getattr(existing, "__file__", "")).resolve() == module_path.resolve():
        return existing
    if not module_path.exists():
        raise FieldAcceptanceError(f"required workflow module is missing: {module_path}")
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise FieldAcceptanceError(f"required workflow module cannot be loaded: {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


check_prereqs = _load_module("head_registration_check_prereqs_for_acceptance", CHECK_PREREQS_PATH)
prepare_unity_client = _load_module("head_registration_prepare_client_for_acceptance", PREPARE_CLIENT_PATH)
build_unity_client = _load_module("head_registration_build_client_for_acceptance", BUILD_CLIENT_PATH)
package_unity_uwp = _load_module("head_registration_package_client_for_acceptance", PACKAGE_CLIENT_PATH)
deploy_hololens_app = _load_module("head_registration_deploy_client_for_acceptance", DEPLOY_CLIENT_PATH)
field_session_app = _load_module("head_registration_field_session_app_for_acceptance", FIELD_SESSION_APP_PATH)
contracts = _load_module("head_registration_contracts_for_acceptance", CONTRACTS_PATH)
session_report = _load_module("head_registration_session_report_for_acceptance", SESSION_REPORT_PATH)
recording_manifest_module = _load_module("head_registration_recording_manifest_for_acceptance", RECORDING_MANIFEST_PATH)


def run_field_acceptance(
    config: FieldAcceptanceConfig,
    *,
    prereq_runner: PrereqRunner | None = None,
    unity_preparer: UnityPreparer | None = None,
    unity_builder: UnityBuilder | None = None,
    unity_packager: Callable[[Any], object] | None = None,
    device_deployer: DeviceDeployer | None = None,
    field_runner: FieldRunner | None = None,
) -> FieldAcceptanceRecord:
    normalized = _normalize_config(config)
    _validate_command_inputs(normalized)

    run_prereqs = prereq_runner or _run_prereqs
    prereq_report = run_prereqs(normalized.prereq_config_path, normalized.lock_path)
    prereq_checked_count = _require_prereqs_ready(prereq_report)
    _validate_report_output_parent(normalized.report_output_path)
    prereq_config = _load_prereq_config(normalized.prereq_config_path)
    source_asset_path = _required_existing_file(
        _nested_text(prereq_config, ("assets", "head_model_path"), "assets.head_model_path"),
        "assets.head_model_path",
    )
    source_metadata_path = _required_existing_file(
        _nested_text(prereq_config, ("assets", "head_model_metadata_path"), "assets.head_model_metadata_path"),
        "assets.head_model_metadata_path",
    )
    expected_session_manifest = _required_existing_directory(
        _nested_text(prereq_config, ("session", "output_dir"), "session.output_dir"),
        "session.output_dir",
    ) / "session.json"
    expected_session_id = _nested_text(prereq_config, ("session", "session_id"), "session.session_id")
    expected_started_at = _nested_text(prereq_config, ("session", "started_at"), "session.started_at")
    expected_ended_at = _required_text(normalized.finish_at, "finish_at")
    expected_depth_mode = _nested_text(prereq_config, ("streams", "depth_mode"), "streams.depth_mode")
    expected_recording_manifest = _required_existing_file(
        _nested_text(
            prereq_config,
            ("test_data", "outdoor_recording_manifest"),
            "test_data.outdoor_recording_manifest",
        ),
        "test_data.outdoor_recording_manifest",
    )
    manual_pose_host = _nested_text(
        prereq_config,
        ("manual_initial_pose_transport", "pc_host"),
        "manual_initial_pose_transport.pc_host",
    )
    manual_pose_port = _positive_integer(
        _nested_value(
            prereq_config,
            ("manual_initial_pose_transport", "pc_port"),
            "manual_initial_pose_transport.pc_port",
        ),
        "manual_initial_pose_transport.pc_port",
    )
    manual_pose_timeout_s = _positive_number(
        _nested_value(
            prereq_config,
            ("manual_initial_pose_transport", "connect_timeout_s"),
            "manual_initial_pose_transport.connect_timeout_s",
        ),
        "manual_initial_pose_transport.connect_timeout_s",
    )

    prepare_step = unity_preparer or prepare_unity_client.prepare_unity_client
    prepare_record = prepare_step(
        prepare_unity_client.UnityClientPrepareConfig(
            unity_editor_path=normalized.unity_editor_path,
            source_asset_path=source_asset_path,
            source_metadata_path=source_metadata_path,
            manual_pose_host=manual_pose_host,
            manual_pose_port=manual_pose_port,
            manual_pose_timeout_s=manual_pose_timeout_s,
            unity_project_path=normalized.unity_project_path,
            unity_asset_path=normalized.unity_asset_path,
            scene_asset_path=normalized.scene_asset_path,
            scene_log_path=normalized.scene_log_path,
        )
    )
    prepare_payload = _unity_prepare_payload(prepare_record, normalized)

    build_step = unity_builder or build_unity_client.run_build
    build_record = build_step(
        build_unity_client.UnityBuildConfig(
            unity_editor_path=normalized.unity_editor_path,
            project_path=normalized.unity_project_path,
            build_output_path=normalized.build_output_path,
            log_path=normalized.build_log_path,
        )
    )
    build_payload = _unity_build_payload(build_record, normalized)

    pack_step = unity_packager or package_unity_uwp.run_package
    package_record = pack_step(
        package_unity_uwp.UwpPackageConfig(
            msbuild_path=normalized.msbuild_path,
            solution_path=Path(build_payload["solution_path"]),
            appx_manifest_path=Path(build_payload["appx_manifest_path"]),
            package_output_path=normalized.package_output_path,
            log_path=normalized.package_log_path,
        )
    )
    package_payload = _unity_package_payload(package_record, normalized)

    deploy_step = device_deployer or deploy_hololens_app.run_deploy
    deploy_config = _device_deploy_config(normalized, prereq_config, package_path=Path(package_payload["package_path"]))
    deploy_record = deploy_step(deploy_config)
    deploy_payload = _device_deploy_payload(
        deploy_record,
        deploy_config,
        expected_package_path=Path(package_payload["package_path"]),
    )

    field_step = field_runner or field_session_app.run_field_session_from_config
    field_record = field_step(
        config_path=normalized.prereq_config_path,
        lock_path=normalized.lock_path,
        sequence_id=normalized.sequence_id,
        frame_count=normalized.frame_count,
        finish_at=normalized.finish_at,
        report_output_path=str(normalized.report_output_path),
        screenshot_paths=normalized.screenshot_paths,
        recording_paths=normalized.recording_paths,
    )
    field_payload = _field_session_payload(
        field_record,
        expected_start_sequence_id=normalized.sequence_id,
        expected_frame_count=normalized.frame_count,
        expected_report_output=normalized.report_output_path,
        expected_session_manifest=expected_session_manifest,
        expected_session_id=expected_session_id,
        expected_started_at=expected_started_at,
        expected_ended_at=expected_ended_at,
        expected_depth_mode=expected_depth_mode,
        expected_recording_manifest=expected_recording_manifest,
        expected_screenshot_paths=normalized.screenshot_paths,
        expected_recording_paths=normalized.recording_paths,
    )
    _validate_report_output_file(
        Path(field_payload["report_output"]),
        field_payload["report"],
    )

    return FieldAcceptanceRecord(
        prereq_checked_count=prereq_checked_count,
        unity_prepare=prepare_payload,
        unity_build=build_payload,
        unity_package=package_payload,
        device_deploy=deploy_payload,
        field_session=field_payload,
    )


def _run_prereqs(config_path: Path, lock_path: Path) -> dict[str, Any]:
    return check_prereqs.run_checks(config_path, lock_path=lock_path)


def _normalize_config(config: FieldAcceptanceConfig) -> FieldAcceptanceConfig:
    return FieldAcceptanceConfig(
        unity_editor_path=Path(config.unity_editor_path),
        msbuild_path=Path(config.msbuild_path),
        prereq_config_path=Path(config.prereq_config_path),
        lock_path=Path(config.lock_path),
        unity_project_path=Path(config.unity_project_path),
        unity_asset_path=config.unity_asset_path,
        scene_asset_path=config.scene_asset_path,
        scene_log_path=Path(config.scene_log_path),
        build_output_path=Path(config.build_output_path),
        build_log_path=Path(config.build_log_path),
        package_output_path=Path(config.package_output_path),
        package_log_path=Path(config.package_log_path),
        device_portal_url=config.device_portal_url.strip().rstrip("/"),
        device_portal_username=config.device_portal_username.strip(),
        device_portal_password=config.device_portal_password.strip(),
        device_package_family_name=config.device_package_family_name.strip(),
        device_app_id=config.device_app_id.strip(),
        device_process_image_name=config.device_process_image_name.strip(),
        device_install_poll_count=config.device_install_poll_count,
        sequence_id=config.sequence_id,
        frame_count=config.frame_count,
        finish_at=config.finish_at,
        report_output_path=Path(config.report_output_path) if config.report_output_path is not None else None,
        screenshot_paths=_path_tuple(config.screenshot_paths, "screenshot_paths"),
        recording_paths=_path_tuple(config.recording_paths, "recording_paths"),
    )


def _validate_command_inputs(config: FieldAcceptanceConfig) -> None:
    _non_negative_integer(config.sequence_id, "sequence_id")
    _positive_integer(config.frame_count, "frame_count")
    if config.report_output_path is None:
        raise FieldAcceptanceError("report_output_path is required")
    _required_text(config.finish_at, "finish_at")
    if not config.screenshot_paths and not config.recording_paths:
        raise FieldAcceptanceError("at least one screenshot or recording path is required")


def _validate_report_output_parent(report_output_path: Path | None) -> None:
    if report_output_path is None:
        raise FieldAcceptanceError("report_output_path is required")
    if not report_output_path.parent.is_dir():
        raise FieldAcceptancePreconditionError(f"report output directory is required: {report_output_path.parent}")


def _require_prereqs_ready(report: dict[str, Any]) -> int:
    if not isinstance(report, dict):
        raise FieldAcceptancePreconditionError("prerequisite check must return an object")
    checked = report.get("checked")
    if not isinstance(checked, list):
        raise FieldAcceptancePreconditionError("prerequisite check evidence is required")
    if report.get("ok") is True:
        return len(checked)
    raw_missing = report.get("missing", [])
    missing = raw_missing if isinstance(raw_missing, list) else []
    summary = "; ".join(_missing_item_text(item) for item in missing) or "precondition evidence is incomplete"
    raise FieldAcceptancePreconditionError(f"field acceptance preconditions failed: {summary}", missing)


def _missing_item_text(item: object) -> str:
    if not isinstance(item, dict):
        return str(item)
    key = item.get("key")
    message = item.get("message")
    if isinstance(key, str) and isinstance(message, str):
        return f"{key}: {message}"
    if isinstance(message, str):
        return message
    return str(item)


def _load_prereq_config(config_path: Path) -> dict[str, Any]:
    if not config_path.is_file():
        raise FieldAcceptancePreconditionError(f"prerequisite config file is required: {config_path}")
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FieldAcceptancePreconditionError(f"prerequisite config JSON is invalid: {exc}") from exc
    if not isinstance(data, dict):
        raise FieldAcceptancePreconditionError("prerequisite config must contain an object")
    return data


def _nested_text(data: dict[str, Any], keys: tuple[str, ...], label: str) -> str:
    return _required_text(_nested_value(data, keys, label), label)


def _nested_value(data: dict[str, Any], keys: tuple[str, ...], label: str) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            raise FieldAcceptancePreconditionError(f"{label} is required")
        current = current[key]
    return current


def _required_existing_file(raw_path: str, label: str) -> Path:
    path = Path(raw_path)
    if not path.is_file():
        raise FieldAcceptancePreconditionError(f"{label} file is required: {path}")
    return path


def _required_existing_directory(raw_path: str, label: str) -> Path:
    path = Path(raw_path)
    if not path.is_dir():
        raise FieldAcceptancePreconditionError(f"{label} directory is required: {path}")
    return path


def _record_payload(record: object, label: str) -> dict[str, Any]:
    to_dict = getattr(record, "to_dict", None)
    if not callable(to_dict):
        raise FieldAcceptanceError(f"{label} evidence must provide to_dict()")
    payload = to_dict()
    if not isinstance(payload, dict):
        raise FieldAcceptanceError(f"{label} evidence must be an object")
    return payload


def _unity_prepare_payload(record: object, config: FieldAcceptanceConfig) -> dict[str, str]:
    payload = _record_payload(record, "UnityClient preparation")
    unity_asset_path = _required_text(payload.get("unity_asset_path"), "UnityClient preparation.unity_asset_path")
    if unity_asset_path != config.unity_asset_path:
        raise FieldAcceptanceError("UnityClient preparation evidence must match requested Unity head model asset path")
    imported_asset_path = _required_file_payload(payload, "imported_asset_path", "UnityClient preparation evidence")
    imported_metadata_path = _required_file_payload(
        payload,
        "imported_metadata_path",
        "UnityClient preparation evidence",
    )
    scene_asset_path = _required_text(payload.get("scene_asset_path"), "UnityClient preparation.scene_asset_path")
    if scene_asset_path != config.scene_asset_path:
        raise FieldAcceptanceError("UnityClient preparation evidence must match requested scene asset path")
    scene_path = config.unity_project_path / Path(scene_asset_path)
    if not scene_path.is_file():
        raise FieldAcceptanceError(f"UnityClient preparation scene asset file is required: {scene_path}")
    scene_log_path = _required_file_payload(payload, "scene_log_path", "UnityClient preparation evidence")
    if scene_log_path.resolve() != config.scene_log_path.resolve():
        raise FieldAcceptanceError("UnityClient preparation evidence must match requested scene log path")
    if scene_log_path.stat().st_size <= 0:
        raise FieldAcceptanceError(f"UnityClient preparation scene log must be non-empty: {scene_log_path}")
    return {
        "unity_asset_path": unity_asset_path,
        "imported_asset_path": imported_asset_path.as_posix(),
        "imported_metadata_path": imported_metadata_path.as_posix(),
        "scene_asset_path": scene_asset_path,
        "scene_log_path": scene_log_path.as_posix(),
    }


def _field_session_payload(
    record: object,
    *,
    expected_start_sequence_id: int,
    expected_frame_count: int,
    expected_report_output: Path,
    expected_session_manifest: Path,
    expected_session_id: str,
    expected_started_at: str,
    expected_ended_at: str,
    expected_depth_mode: str,
    expected_recording_manifest: Path,
    expected_screenshot_paths: tuple[Path, ...],
    expected_recording_paths: tuple[Path, ...],
) -> dict[str, Any]:
    payload = _record_payload(record, "FieldSession")
    status = _required_text(payload.get("status"), "FieldSession.status")
    if status != "FrameSequenceSent":
        raise FieldAcceptanceError("FieldSession.status must be FrameSequenceSent")
    evidence_mode = _required_text(payload.get("evidence_mode"), "FieldSession.evidence_mode")
    if evidence_mode != "FieldSession":
        raise FieldAcceptanceError("FieldSession.evidence_mode must be FieldSession")
    start_sequence_id = _non_negative_integer(payload.get("start_sequence_id"), "start_sequence_id")
    if start_sequence_id != expected_start_sequence_id:
        raise FieldAcceptanceError("start_sequence_id must match requested sequence_id")
    completed_frame_count = _positive_integer(payload.get("completed_frame_count"), "completed_frame_count")
    if completed_frame_count != expected_frame_count:
        raise FieldAcceptanceError("completed_frame_count must match requested frame_count")
    _require_frame_results_evidence(
        payload,
        start_sequence_id=start_sequence_id,
        completed_frame_count=completed_frame_count,
    )
    report_output = _required_text(payload.get("report_output"), "report_output")
    report_output_path = Path(report_output)
    if report_output_path.resolve() != expected_report_output.resolve():
        raise FieldAcceptanceError("report_output must match requested output path")
    if not report_output_path.is_file():
        raise FieldAcceptanceError(f"report output file is required: {report_output_path}")
    session_manifest_path = _session_manifest_path(payload, expected_session_manifest=expected_session_manifest)
    session_manifest_report = _session_manifest_report(session_manifest_path)
    report = payload.get("report")
    if not isinstance(report, dict):
        raise FieldAcceptanceError("field report evidence is required")
    _require_session_metadata_matches(
        report,
        expected_session_id=expected_session_id,
        expected_started_at=expected_started_at,
        expected_ended_at=expected_ended_at,
    )
    registered_transform_count = _positive_integer(
        report.get("registered_transform_count"),
        "registered_transform_count",
    )
    if registered_transform_count <= 0:
        raise FieldAcceptanceError("registered_transform_count must be positive")
    if registered_transform_count > completed_frame_count:
        raise FieldAcceptanceError("registered_transform_count cannot exceed completed_frame_count")
    if registered_transform_count < contracts.DEFAULT_THRESHOLDS.consecutive_pass_frames:
        raise FieldAcceptanceError("registered_transform_count is below consecutive-pass threshold")
    _require_recording_manifest_matches(
        report,
        session_manifest_path.parent,
        expected_recording_manifest,
        expected_session_id=expected_session_id,
        expected_min_frame_count=completed_frame_count,
        expected_depth_mode=expected_depth_mode,
    )
    _require_field_report_quality_evidence(report, completed_frame_count=completed_frame_count)
    media = report.get("media")
    if not isinstance(media, dict):
        raise FieldAcceptanceError("field report media evidence is required")
    screenshots = _media_entries(media.get("screenshots"), "media.screenshots")
    recordings = _media_entries(media.get("recordings"), "media.recordings")
    if not screenshots and not recordings:
        raise FieldAcceptanceError("field report media evidence is required")
    _require_requested_media_evidence(
        expected_screenshot_paths,
        screenshots,
        "screenshots",
        session_manifest_path.parent,
    )
    _require_requested_media_evidence(
        expected_recording_paths,
        recordings,
        "recordings",
        session_manifest_path.parent,
    )
    _require_session_manifest_report_matches(session_manifest_report, report)
    return payload


def _session_manifest_path(payload: dict[str, Any], *, expected_session_manifest: Path) -> Path:
    path = Path(_required_text(payload.get("session_manifest"), "session_manifest"))
    if not path.is_file():
        raise FieldAcceptanceError(f"session_manifest file is required: {path}")
    if path.resolve() != expected_session_manifest.resolve():
        raise FieldAcceptanceError("session_manifest must match configured session.output_dir")
    return path


def _session_manifest_report(session_manifest_path: Path) -> dict[str, Any]:
    try:
        report = session_report.build_session_report_file(session_manifest_path)
    except Exception as exc:  # noqa: BLE001
        raise FieldAcceptanceError(f"session_manifest report is invalid: {exc}") from exc
    if not isinstance(report, dict):
        raise FieldAcceptanceError("session_manifest report must be an object")
    return report


def _require_session_manifest_report_matches(
    session_manifest_report: dict[str, Any],
    returned_report: dict[str, Any],
) -> None:
    if session_manifest_report != returned_report:
        raise FieldAcceptanceError("session_manifest report must match returned report evidence")


def _require_session_metadata_matches(
    report: dict[str, Any],
    *,
    expected_session_id: str,
    expected_started_at: str,
    expected_ended_at: str,
) -> None:
    session_id = _required_text(report.get("session_id"), "field report session_id")
    if session_id != expected_session_id:
        raise FieldAcceptanceError("field report session_id must match configured session.session_id")
    started_at = _required_text(report.get("started_at"), "field report started_at")
    if started_at != expected_started_at:
        raise FieldAcceptanceError("field report started_at must match configured session.started_at")
    ended_at = _required_text(report.get("ended_at"), "field report ended_at")
    if ended_at != expected_ended_at:
        raise FieldAcceptanceError("field report ended_at must match requested finish_at")


def _require_recording_manifest_matches(
    report: dict[str, Any],
    session_dir: Path,
    expected_recording_manifest: Path,
    *,
    expected_session_id: str,
    expected_min_frame_count: int,
    expected_depth_mode: str,
) -> None:
    recording_manifest_ref = _required_text(report.get("recording_manifest"), "field report recording_manifest")
    candidate = Path(recording_manifest_ref)
    resolved = candidate if candidate.is_absolute() else session_dir / candidate
    if not resolved.is_file():
        raise FieldAcceptanceError(f"field report recording_manifest file is required: {recording_manifest_ref}")
    if resolved.resolve() != expected_recording_manifest.resolve():
        raise FieldAcceptanceError("field report recording_manifest must match configured test_data.outdoor_recording_manifest")
    manifest_report = recording_manifest_module.validate_manifest_file(
        resolved,
        expected_session_id=expected_session_id,
        expected_min_frame_count=expected_min_frame_count,
        expected_depth_mode=expected_depth_mode,
    )
    if not manifest_report.get("ok"):
        raise FieldAcceptanceError(
            "field report recording_manifest must match configured session.session_id, depth mode, and completed_frame_count: "
            + "; ".join(str(error) for error in manifest_report.get("errors", []))
        )


def _require_field_report_quality_evidence(report: dict[str, Any], *, completed_frame_count: int) -> None:
    thresholds = contracts.DEFAULT_THRESHOLDS
    failure_event_count = _positive_integer(report.get("failure_event_count"), "field report failure_event_count")
    failure_codes = report.get("failure_codes")
    if not isinstance(failure_codes, list):
        raise FieldAcceptanceError("field report failure_codes evidence is required")
    if len(failure_codes) != failure_event_count:
        raise FieldAcceptanceError("field report failure_codes must match failure_event_count")
    for code in failure_codes:
        _required_text(code, "field report failure_codes")

    latency = _required_report_object(report.get("latency"), "field report latency evidence")
    latency_count = _positive_integer(latency.get("record_count"), "field report latency.record_count")
    if latency_count != completed_frame_count:
        raise FieldAcceptanceError("field report latency.record_count must match completed_frame_count")
    latency_avg = _positive_number(
        latency.get("capture_to_result_ms_avg"),
        "field report latency.capture_to_result_ms_avg",
    )
    latency_max = _positive_number(
        latency.get("capture_to_result_ms_max"),
        "field report latency.capture_to_result_ms_max",
    )
    if latency_max < latency_avg:
        raise FieldAcceptanceError("field report latency max must be greater than or equal to average")

    quality = _required_report_object(report.get("quality"), "field report quality evidence")
    min_roi_confidence = _finite_number(quality.get("min_roi_confidence"), "field report quality.min_roi_confidence")
    if min_roi_confidence < thresholds.roi_confidence:
        raise FieldAcceptanceError("field report quality.min_roi_confidence is below threshold")
    min_valid_depth_points = _positive_integer(
        quality.get("min_valid_depth_points"),
        "field report quality.min_valid_depth_points",
    )
    if min_valid_depth_points < thresholds.valid_depth_points:
        raise FieldAcceptanceError("field report quality.min_valid_depth_points is below threshold")
    min_icp_fitness = _finite_number(quality.get("min_icp_fitness"), "field report quality.min_icp_fitness")
    if min_icp_fitness < thresholds.icp_fitness:
        raise FieldAcceptanceError("field report quality.min_icp_fitness is below threshold")
    max_transform_age_ms = _non_negative_number(
        quality.get("max_transform_age_ms"),
        "field report quality.max_transform_age_ms",
    )
    if max_transform_age_ms > thresholds.transform_age_ms:
        raise FieldAcceptanceError("field report quality.max_transform_age_ms exceeds threshold")
    min_consecutive_pass_frames = _positive_integer(
        quality.get("min_consecutive_pass_frames"),
        "field report quality.min_consecutive_pass_frames",
    )
    if min_consecutive_pass_frames < thresholds.consecutive_pass_frames:
        raise FieldAcceptanceError("field report quality.min_consecutive_pass_frames is below threshold")

    errors = _required_report_object(report.get("errors"), "field report error evidence")
    max_pnp_reprojection_error = _non_negative_number(
        errors.get("max_pnp_reprojection_error_px"),
        "field report errors.max_pnp_reprojection_error_px",
    )
    if max_pnp_reprojection_error > thresholds.pnp_reprojection_error_px:
        raise FieldAcceptanceError("field report errors.max_pnp_reprojection_error_px exceeds threshold")
    max_icp_inlier_rmse = _non_negative_number(
        errors.get("max_icp_inlier_rmse_m"),
        "field report errors.max_icp_inlier_rmse_m",
    )
    if max_icp_inlier_rmse > thresholds.icp_inlier_rmse_m:
        raise FieldAcceptanceError("field report errors.max_icp_inlier_rmse_m exceeds threshold")


def _require_frame_results_evidence(
    payload: dict[str, Any],
    *,
    start_sequence_id: int,
    completed_frame_count: int,
) -> None:
    frame_results = payload.get("frame_results")
    if not isinstance(frame_results, list):
        raise FieldAcceptanceError("frame_results evidence must be a list")
    if len(frame_results) != completed_frame_count:
        raise FieldAcceptanceError("frame_results count must match completed_frame_count")
    total_unity_bytes = 0
    max_latency_ms = 0.0
    for index, frame_result in enumerate(frame_results):
        if not isinstance(frame_result, dict):
            raise FieldAcceptanceError("frame_results entries must be objects")
        expected_sequence_id = start_sequence_id + index
        sequence_id = _non_negative_integer(
            frame_result.get("sequence_id"),
            f"frame_results[{index}].sequence_id",
        )
        if sequence_id != expected_sequence_id:
            raise FieldAcceptanceError("frame_results sequence_id values must be contiguous")
        unity_bytes_sent = _positive_integer(
            frame_result.get("unity_bytes_sent"),
            f"frame_results[{index}].unity_bytes_sent",
        )
        latency_ms = _non_negative_number(
            frame_result.get("latency_ms"),
            f"frame_results[{index}].latency_ms",
        )
        total_unity_bytes += unity_bytes_sent
        max_latency_ms = max(max_latency_ms, latency_ms)
    payload_unity_bytes = _positive_integer(payload.get("unity_bytes_sent"), "unity_bytes_sent")
    if payload_unity_bytes != total_unity_bytes:
        raise FieldAcceptanceError("unity_bytes_sent must match frame_results total")
    payload_latency_ms = _non_negative_number(payload.get("latency_ms"), "latency_ms")
    if payload_latency_ms != max_latency_ms:
        raise FieldAcceptanceError("latency_ms must match frame_results maximum latency")


def _validate_report_output_file(report_output_path: Path, expected_report: dict[str, Any]) -> None:
    if not report_output_path.is_file():
        raise FieldAcceptanceError(f"report output file is required: {report_output_path}")
    try:
        actual_report = json.loads(report_output_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FieldAcceptanceError(f"report output file JSON is invalid: {exc}") from exc
    if not isinstance(actual_report, dict):
        raise FieldAcceptanceError("report output file must contain an object")
    if actual_report != expected_report:
        raise FieldAcceptanceError("report output file must match returned report evidence")


def _unity_build_payload(record: object, config: FieldAcceptanceConfig) -> dict[str, str]:
    payload = _record_payload(record, "Unity build")
    build_output_path = _required_path_payload(payload, "build_output_path", "Unity build evidence")
    if build_output_path.resolve() != config.build_output_path.resolve():
        raise FieldAcceptanceError("Unity build evidence must match requested build output path")
    solution_path = _required_file_payload(payload, "solution_path", "Unity build evidence")
    appx_manifest_path = _required_file_payload(payload, "appx_manifest_path", "Unity build evidence")
    log_path = _required_path_payload(payload, "log_path", "Unity build evidence")
    if log_path.resolve() != config.build_log_path.resolve():
        raise FieldAcceptanceError("Unity build evidence must match requested log path")
    return {
        "build_output_path": build_output_path.as_posix(),
        "solution_path": solution_path.as_posix(),
        "appx_manifest_path": appx_manifest_path.as_posix(),
        "log_path": log_path.as_posix(),
    }


def _unity_package_payload(record: object, config: FieldAcceptanceConfig) -> dict[str, str]:
    payload = _record_payload(record, "Unity package")
    solution_path = _required_file_payload(payload, "solution_path", "Unity package evidence")
    appx_manifest_path = _required_file_payload(payload, "appx_manifest_path", "Unity package evidence")
    package_output_path = _required_path_payload(payload, "package_output_path", "Unity package evidence")
    package_path = _required_file_payload(payload, "package_path", "Unity package evidence")
    log_path = _required_path_payload(payload, "log_path", "Unity package evidence")
    if package_output_path.resolve() != config.package_output_path.resolve():
        raise FieldAcceptanceError("Unity package evidence must match requested package output path")
    if log_path.resolve() != config.package_log_path.resolve():
        raise FieldAcceptanceError("Unity package evidence must match requested package log path")
    return {
        "solution_path": solution_path.as_posix(),
        "appx_manifest_path": appx_manifest_path.as_posix(),
        "package_output_path": package_output_path.as_posix(),
        "package_path": package_path.as_posix(),
        "log_path": log_path.as_posix(),
    }


def _device_deploy_config(
    config: FieldAcceptanceConfig,
    prereq_config: dict[str, Any],
    *,
    package_path: Path,
) -> Any:
    section = prereq_config.get("device_portal")
    if section is not None and not isinstance(section, dict):
        raise FieldAcceptancePreconditionError("device_portal config must contain an object")
    section = section or {}
    portal_url = _device_text(config.device_portal_url, section.get("url"), "device_portal.url")
    username = _device_text(config.device_portal_username, section.get("username"), "device_portal.username")
    package_family_name = _device_text(
        config.device_package_family_name,
        section.get("package_family_name"),
        "device_portal.package_family_name",
    )
    app_id = _device_text(config.device_app_id, section.get("app_id"), "device_portal.app_id")
    process_image_name = _device_text(
        config.device_process_image_name,
        section.get("process_image_name"),
        "device_portal.process_image_name",
    )
    password = _device_password(config.device_portal_password, section.get("password_env"))
    poll_count = _device_poll_count(config.device_install_poll_count, section.get("install_poll_count"))
    return deploy_hololens_app.DevicePortalDeployConfig(
        portal_url=portal_url,
        username=username,
        password=password,
        package_path=package_path,
        package_family_name=package_family_name,
        app_id=app_id,
        process_image_name=process_image_name,
        install_poll_count=poll_count,
    )


def _device_text(cli_value: str, config_value: object, label: str) -> str:
    config_text = config_value.strip() if isinstance(config_value, str) else ""
    cli_text = cli_value.strip()
    if cli_text and config_text and cli_text != config_text:
        raise FieldAcceptancePreconditionError(f"{label} conflicts with prerequisite config")
    return _required_text(cli_text or config_text, label)


def _device_password(cli_value: str, password_env_value: object) -> str:
    cli_text = cli_value.strip()
    password_env = password_env_value.strip() if isinstance(password_env_value, str) else ""
    env_text = os.environ.get(password_env, "").strip() if password_env else ""
    if cli_text and env_text and cli_text != env_text:
        raise FieldAcceptancePreconditionError("device_portal.password conflicts with environment evidence")
    password = cli_text or env_text
    return _required_text(password, "device_portal.password")


def _device_poll_count(cli_value: int | None, config_value: object) -> int:
    if cli_value is not None:
        if isinstance(config_value, bool) or (isinstance(config_value, int) and config_value != cli_value):
            raise FieldAcceptancePreconditionError("device_portal.install_poll_count conflicts with prerequisite config")
        return _positive_integer(cli_value, "device_portal.install_poll_count")
    return _positive_integer(config_value, "device_portal.install_poll_count")


def _device_deploy_payload(
    record: object,
    deploy_config: Any,
    *,
    expected_package_path: Path,
) -> dict[str, Any]:
    payload = _record_payload(record, "HoloLens device deploy")
    portal_url = _required_text(payload.get("portal_url"), "HoloLens device deploy evidence.portal_url")
    package_path = _required_file_payload(payload, "package_path", "HoloLens device deploy evidence")
    package_family_name = _required_text(
        payload.get("package_family_name"),
        "HoloLens device deploy evidence.package_family_name",
    )
    package_full_name = _required_text(
        payload.get("package_full_name"),
        "HoloLens device deploy evidence.package_full_name",
    )
    app_id = _required_text(payload.get("app_id"), "HoloLens device deploy evidence.app_id")
    process_image_name = _required_text(
        payload.get("process_image_name"),
        "HoloLens device deploy evidence.process_image_name",
    )
    process_id = _positive_integer(payload.get("process_id"), "HoloLens device deploy evidence.process_id")
    installed = payload.get("installed")
    launched = payload.get("launched")
    running = payload.get("running")
    if package_path.resolve() != expected_package_path.resolve():
        raise FieldAcceptanceError("HoloLens device deploy evidence must match requested package path")
    if portal_url != deploy_config.portal_url:
        raise FieldAcceptanceError("HoloLens device deploy evidence must match requested portal URL")
    if package_family_name != deploy_config.package_family_name:
        raise FieldAcceptanceError("HoloLens device deploy evidence must match requested package family")
    if not deploy_hololens_app.package_full_name_matches_family(package_full_name, package_family_name):
        raise FieldAcceptanceError("HoloLens device deploy evidence.PackageFullName must match PackageFamilyName")
    if app_id != deploy_config.app_id:
        raise FieldAcceptanceError("HoloLens device deploy evidence must match requested app id")
    if process_image_name != deploy_config.process_image_name:
        raise FieldAcceptanceError("HoloLens device deploy evidence must match requested process image")
    if installed is not True or launched is not True or running is not True:
        raise FieldAcceptanceError("HoloLens device deploy evidence must prove install, launch, and running process")
    return {
        "portal_url": portal_url,
        "package_path": package_path.as_posix(),
        "package_family_name": package_family_name,
        "package_full_name": package_full_name,
        "app_id": app_id,
        "process_image_name": process_image_name,
        "process_id": process_id,
        "installed": installed,
        "launched": launched,
        "running": running,
    }


def _required_path_payload(payload: dict[str, Any], key: str, label: str) -> Path:
    return Path(_required_text(payload.get(key), f"{label}.{key}"))


def _required_file_payload(payload: dict[str, Any], key: str, label: str) -> Path:
    path = _required_path_payload(payload, key, label)
    if not path.is_file():
        raise FieldAcceptanceError(f"{label}.{key} file is required: {path}")
    return path


def _media_entries(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise FieldAcceptanceError(f"{label} must be a list")
    entries: list[str] = []
    for item in value:
        entries.append(_required_text(item, label))
    return tuple(entries)


def _required_report_object(value: object, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise FieldAcceptanceError(f"{label} is required")
    return value


def _require_requested_media_evidence(
    requested_paths: tuple[Path, ...],
    report_refs: tuple[str, ...],
    kind: str,
    session_dir: Path,
) -> None:
    for requested_path in requested_paths:
        _validate_requested_media_file(requested_path, kind)
    report_paths = tuple(_resolve_report_media_path(report_ref, session_dir, kind) for report_ref in report_refs)
    for requested_path in requested_paths:
        if not any(_same_resolved_path(requested_path, report_path) for report_path in report_paths):
            raise FieldAcceptanceError(f"requested media is missing from field report: {kind}.{requested_path}")
    for report_ref, report_path in zip(report_refs, report_paths):
        if not any(_same_resolved_path(requested_path, report_path) for requested_path in requested_paths):
            raise FieldAcceptanceError(f"unrequested media is present in field report: {kind}.{report_ref}")


def _resolve_report_media_path(report_ref: str, session_dir: Path, kind: str) -> Path:
    candidate = Path(report_ref)
    resolved = candidate if candidate.is_absolute() else session_dir / candidate
    if not resolved.is_file():
        raise FieldAcceptanceError(f"field report media file is required: {kind}.{report_ref}")
    try:
        resolved.resolve().relative_to(session_dir.resolve())
    except ValueError as exc:
        raise FieldAcceptanceError(f"field report media must be inside session output: {kind}.{report_ref}") from exc
    return resolved


def _same_resolved_path(left: Path, right: Path) -> bool:
    return left.resolve() == right.resolve()


def _validate_requested_media_file(path: Path, kind: str) -> None:
    if not path.is_file():
        raise FieldAcceptanceError(f"requested media file is required: {kind}.{path}")
    suffix = path.suffix.lower()
    allowed_suffixes = REQUESTED_MEDIA_SUFFIXES.get(kind)
    if allowed_suffixes is None:
        raise FieldAcceptanceError(f"requested media kind is not supported: {kind}")
    if suffix not in allowed_suffixes:
        raise FieldAcceptanceError(f"requested media file type is not supported: {kind}.{path}")
    _validate_requested_media_signature(path, kind)


def _validate_requested_media_signature(path: Path, kind: str) -> None:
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
        raise FieldAcceptanceError(f"requested media file signature is invalid: {kind}.{path}")


def _read_prefix(path: Path, byte_count: int) -> bytes:
    with path.open("rb") as handle:
        return handle.read(byte_count)


def _path_tuple(values: object, label: str) -> tuple[Path, ...]:
    if values is None:
        return ()
    if not isinstance(values, (list, tuple)):
        raise FieldAcceptanceError(f"{label} must be a list")
    paths: list[Path] = []
    for value in values:
        if not isinstance(value, (str, Path)) or not str(value):
            raise FieldAcceptanceError(f"{label} entries must be paths")
        paths.append(Path(value))
    return tuple(paths)


def _path_text(path: Path) -> str:
    return path.as_posix()


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FieldAcceptanceError(f"{label} is required")
    return value


def _non_negative_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldAcceptanceError(f"{label} must be an integer")
    if value < 0:
        raise FieldAcceptanceError(f"{label} must be non-negative")
    return value


def _positive_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldAcceptanceError(f"{label} must be an integer")
    if value <= 0:
        raise FieldAcceptanceError(f"{label} must be positive")
    return value


def _positive_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FieldAcceptanceError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise FieldAcceptanceError(f"{label} must be positive")
    return number


def _non_negative_number(value: object, label: str) -> float:
    number = _finite_number(value, label)
    if number < 0.0:
        raise FieldAcceptanceError(f"{label} must be non-negative")
    return number


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FieldAcceptanceError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise FieldAcceptanceError(f"{label} must be finite")
    return number


def main(argv: list[str] | None = None, *, output: TextIO | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the HoloLens 2 markerless field acceptance workflow.")
    parser.add_argument("--unity-editor", required=True, help="Path to Unity.exe for the pinned editor version.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="Path to prereqs.local.json.")
    parser.add_argument("--lock", default=str(DEFAULT_LOCK_PATH), help="Path to upstream lock JSON.")
    parser.add_argument("--unity-project", default=str(DEFAULT_PROJECT), help="UnityClient project path.")
    parser.add_argument("--unity-asset-path", default=DEFAULT_UNITY_ASSET, help="Unity destination head model asset.")
    parser.add_argument("--scene-path", default=DEFAULT_SCENE_ASSET, help="Unity registration scene asset path.")
    parser.add_argument("--scene-log", default=str(DEFAULT_SCENE_LOG), help="Unity scene-generation log path.")
    parser.add_argument("--build-output", default=str(DEFAULT_BUILD_OUTPUT), help="Unity UWP build output path.")
    parser.add_argument("--build-log", default=str(DEFAULT_BUILD_LOG), help="Unity build log path.")
    parser.add_argument("--msbuild", default="msbuild", help="MSBuild.exe path or command.")
    parser.add_argument("--package-output", default=str(DEFAULT_PACKAGE_OUTPUT), help="MSBuild app package output path.")
    parser.add_argument("--package-log", default=str(DEFAULT_PACKAGE_LOG), help="MSBuild package log path.")
    parser.add_argument("--device-portal-url", default="", help="HoloLens Device Portal URL, including scheme.")
    parser.add_argument("--device-portal-user", default="", help="Device Portal username.")
    parser.add_argument("--device-portal-password-env", default="", help="Environment variable containing the Device Portal password.")
    parser.add_argument("--device-package-family", default="", help="Expected installed PackageFamilyName.")
    parser.add_argument("--device-app-id", default="", help="UWP app ID/PRAID to launch.")
    parser.add_argument("--device-process-image-name", default="", help="Expected running process ImageName after launch.")
    parser.add_argument("--device-install-polls", default=None, type=int, help="Number of install-state poll attempts.")
    parser.add_argument("--sequence-id", default=0, type=int, help="First Unity message sequence id.")
    parser.add_argument("--frame-count", default=3, type=int, help="Number of connected frames to process.")
    parser.add_argument("--finish-at", default=None, help="Session end timestamp for session evidence.")
    parser.add_argument("--report-output", default=None, help="Field evidence report JSON output path.")
    parser.add_argument("--screenshot", action="append", default=[], help="Screenshot evidence path.")
    parser.add_argument("--recording", action="append", default=[], help="Recording evidence path.")
    args = parser.parse_args(argv)

    stream = output or sys.stdout
    device_password = os.environ.get(args.device_portal_password_env, "") if args.device_portal_password_env else ""
    try:
        record = run_field_acceptance(
            FieldAcceptanceConfig(
                unity_editor_path=Path(args.unity_editor),
                msbuild_path=Path(args.msbuild),
                prereq_config_path=Path(args.config),
                lock_path=Path(args.lock),
                unity_project_path=Path(args.unity_project),
                unity_asset_path=args.unity_asset_path,
                scene_asset_path=args.scene_path,
                scene_log_path=Path(args.scene_log),
                build_output_path=Path(args.build_output),
                build_log_path=Path(args.build_log),
                package_output_path=Path(args.package_output),
                package_log_path=Path(args.package_log),
                device_portal_url=args.device_portal_url,
                device_portal_username=args.device_portal_user,
                device_portal_password=device_password,
                device_package_family_name=args.device_package_family,
                device_app_id=args.device_app_id,
                device_process_image_name=args.device_process_image_name,
                device_install_poll_count=args.device_install_polls,
                sequence_id=args.sequence_id,
                frame_count=args.frame_count,
                finish_at=args.finish_at,
                report_output_path=Path(args.report_output) if args.report_output is not None else None,
                screenshot_paths=tuple(Path(item) for item in args.screenshot),
                recording_paths=tuple(Path(item) for item in args.recording),
            )
        )
    except FieldAcceptancePreconditionError as exc:
        payload: dict[str, Any] = {"ok": False, "error": str(exc)}
        if exc.missing:
            payload["missing"] = list(exc.missing)
        stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        return 2
    except Exception as exc:  # noqa: BLE001
        stream.write(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2) + "\n")
        return 2

    stream.write(json.dumps({"ok": True, "acceptance": record.to_dict()}, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
