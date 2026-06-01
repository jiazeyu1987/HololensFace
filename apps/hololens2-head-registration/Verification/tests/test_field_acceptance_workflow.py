from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / "Verification" / "run_field_acceptance.py"
PNG_BYTES = b"\x89PNG\r\n\x1a\nfield-acceptance-overlay"
MP4_FTYP_BYTES = b"\x00\x00\x00\x18ftypmp42field-acceptance-recording"


def load_workflow():
    if not WORKFLOW_PATH.exists():
        raise AssertionError(f"Missing field acceptance workflow: {WORKFLOW_PATH}")
    spec = importlib.util.spec_from_file_location("run_field_acceptance", WORKFLOW_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["run_field_acceptance"] = module
    spec.loader.exec_module(module)
    return module


def write_png(path: Path) -> None:
    path.write_bytes(PNG_BYTES)


def write_mp4(path: Path) -> None:
    path.write_bytes(MP4_FTYP_BYTES)


class PrereqRunner:
    def __init__(self, report: dict[str, object]) -> None:
        self.report = report
        self.calls: list[tuple[Path, Path]] = []

    def __call__(self, config_path: Path, lock_path: Path) -> dict[str, object]:
        self.calls.append((config_path, lock_path))
        return self.report


class UnityPreparer:
    def __init__(self) -> None:
        self.calls: list[object] = []

    def __call__(self, config: object) -> object:
        self.calls.append(config)
        imported_asset = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.obj")
        imported_metadata = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.metadata.json")
        scene_asset = config.unity_project_path / Path(config.scene_asset_path)
        imported_asset.parent.mkdir(parents=True, exist_ok=True)
        scene_asset.parent.mkdir(parents=True, exist_ok=True)
        imported_asset.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
        imported_metadata.write_text('{"unit":"m","coordinate_frame":"MODEL"}\n', encoding="utf-8")
        scene_asset.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        config.scene_log_path.write_text("scene generated\n", encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "unity_asset_path": "Assets/HeadModels/SubjectHead.obj",
                "imported_asset_path": imported_asset.as_posix(),
                "imported_metadata_path": imported_metadata.as_posix(),
                "scene_asset_path": "Assets/Scenes/MarkerlessHeadRegistration.unity",
                "scene_log_path": config.scene_log_path.as_posix(),
            }
        )


class FailingUnityPreparer(UnityPreparer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        raise RuntimeError("Unity scene generation failed")


class MissingSceneArtifactUnityPreparer(UnityPreparer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        imported_asset = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.obj")
        imported_metadata = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.metadata.json")
        imported_asset.parent.mkdir(parents=True, exist_ok=True)
        imported_asset.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
        imported_metadata.write_text('{"unit":"m","coordinate_frame":"MODEL"}\n', encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "unity_asset_path": "Assets/HeadModels/SubjectHead.obj",
                "imported_asset_path": imported_asset.as_posix(),
                "imported_metadata_path": imported_metadata.as_posix(),
                "scene_asset_path": config.scene_asset_path,
                "scene_log_path": config.scene_log_path.as_posix(),
            }
        )


class EmptySceneLogUnityPreparer(UnityPreparer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        imported_asset = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.obj")
        imported_metadata = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.metadata.json")
        scene_asset = config.unity_project_path / Path(config.scene_asset_path)
        imported_asset.parent.mkdir(parents=True, exist_ok=True)
        scene_asset.parent.mkdir(parents=True, exist_ok=True)
        imported_asset.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
        imported_metadata.write_text('{"unit":"m","coordinate_frame":"MODEL"}\n', encoding="utf-8")
        scene_asset.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        config.scene_log_path.write_text("", encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "unity_asset_path": "Assets/HeadModels/SubjectHead.obj",
                "imported_asset_path": imported_asset.as_posix(),
                "imported_metadata_path": imported_metadata.as_posix(),
                "scene_asset_path": config.scene_asset_path,
                "scene_log_path": config.scene_log_path.as_posix(),
            }
        )


class MismatchedSceneLogUnityPreparer(UnityPreparer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        imported_asset = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.obj")
        imported_metadata = config.unity_project_path / Path("Assets/HeadModels/SubjectHead.metadata.json")
        scene_asset = config.unity_project_path / Path(config.scene_asset_path)
        other_log = config.scene_log_path.parent / "old-scene.log"
        imported_asset.parent.mkdir(parents=True, exist_ok=True)
        scene_asset.parent.mkdir(parents=True, exist_ok=True)
        imported_asset.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
        imported_metadata.write_text('{"unit":"m","coordinate_frame":"MODEL"}\n', encoding="utf-8")
        scene_asset.write_text("%YAML 1.1\n--- !u!29 &1\nOcclusionCullingSettings:\n", encoding="utf-8")
        other_log.write_text("old scene generated\n", encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "unity_asset_path": "Assets/HeadModels/SubjectHead.obj",
                "imported_asset_path": imported_asset.as_posix(),
                "imported_metadata_path": imported_metadata.as_posix(),
                "scene_asset_path": config.scene_asset_path,
                "scene_log_path": other_log.as_posix(),
            }
        )


class UnityBuilder:
    def __init__(self) -> None:
        self.calls: list[object] = []

    def __call__(self, config: object) -> object:
        self.calls.append(config)
        config.build_output_path.mkdir(parents=True)
        solution = config.build_output_path / "MarkerlessHeadRegistration.sln"
        manifest = config.build_output_path / "Package.appxmanifest"
        solution.write_text("Microsoft Visual Studio Solution File\n", encoding="utf-8")
        manifest.write_text("<Package />\n", encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "build_output_path": config.build_output_path.as_posix(),
                "solution_path": solution.as_posix(),
                "appx_manifest_path": manifest.as_posix(),
                "log_path": config.log_path.as_posix(),
            }
        )


class MissingBuildEvidenceBuilder(UnityBuilder):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(returncode=0)


class UnityPackager:
    def __init__(self) -> None:
        self.calls: list[object] = []

    def __call__(self, config: object) -> object:
        self.calls.append(config)
        config.package_output_path.mkdir(parents=True)
        package_path = config.package_output_path / "MarkerlessHeadRegistration.appxbundle"
        package_path.write_bytes(b"appx")
        return SimpleNamespace(
            to_dict=lambda: {
                "solution_path": config.solution_path.as_posix(),
                "appx_manifest_path": config.appx_manifest_path.as_posix(),
                "package_output_path": config.package_output_path.as_posix(),
                "package_path": package_path.as_posix(),
                "log_path": config.log_path.as_posix(),
            }
        )


class MissingPackageEvidencePackager(UnityPackager):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(returncode=0)


class DeviceDeployer:
    def __init__(self) -> None:
        self.calls: list[object] = []

    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(
            to_dict=lambda: {
                "portal_url": config.portal_url,
                "package_path": config.package_path.as_posix(),
                "package_family_name": config.package_family_name,
                "package_full_name": "DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64__abc",
                "app_id": config.app_id,
                "process_image_name": config.process_image_name,
                "process_id": 4812,
                "installed": True,
                "launched": True,
                "running": True,
            }
        )


class MissingDeviceDeployEvidenceDeployer(DeviceDeployer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(returncode=0)


class MismatchedDevicePackageFullNameDeployer(DeviceDeployer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(
            to_dict=lambda: {
                "portal_url": config.portal_url,
                "package_path": config.package_path.as_posix(),
                "package_family_name": config.package_family_name,
                "package_full_name": "Other.Package_1.0.0.0_arm64__abc",
                "app_id": config.app_id,
                "process_image_name": config.process_image_name,
                "process_id": 4812,
                "installed": True,
                "launched": True,
                "running": True,
            }
        )


class FamilyShapedDevicePackageFullNameDeployer(DeviceDeployer):
    def __call__(self, config: object) -> object:
        self.calls.append(config)
        return SimpleNamespace(
            to_dict=lambda: {
                "portal_url": config.portal_url,
                "package_path": config.package_path.as_posix(),
                "package_family_name": config.package_family_name,
                "package_full_name": config.package_family_name,
                "app_id": config.app_id,
                "process_image_name": config.process_image_name,
                "process_id": 4812,
                "installed": True,
                "launched": True,
                "running": True,
            }
        )


def field_report() -> dict[str, object]:
    return {
        "session_id": "outdoor-001",
        "started_at": "2026-06-01T11:50:00+08:00",
        "ended_at": "2026-06-01T12:00:00+08:00",
        "recording_manifest": "recording_manifest.json",
        "registered_transform_count": 3,
        "failure_event_count": 1,
        "failure_codes": ["LOW_ROI_CONFIDENCE"],
        "initial_pose": {
            "record_count": 3,
            "mode_counts": {"PnP": 3},
            "manual_coarse_alignment_count": 0,
            "manual_records": [],
        },
        "latency": {
            "record_count": 3,
            "capture_to_result_ms_avg": 95.0,
            "capture_to_result_ms_max": 97.0,
        },
        "quality": {
            "min_roi_confidence": 0.88,
            "min_valid_depth_points": 1800,
            "min_icp_fitness": 0.61,
            "max_transform_age_ms": 120,
            "min_consecutive_pass_frames": 3,
        },
        "errors": {
            "max_pnp_reprojection_error_px": 4.2,
            "max_icp_inlier_rmse_m": 0.012,
        },
        "media": {"screenshots": ["media/overlay.png"], "recordings": []},
    }


def field_report_with_recording() -> dict[str, object]:
    report = field_report()
    report["media"] = {"screenshots": ["media/overlay.png"], "recordings": ["media/session.mp4"]}
    return report


class FieldRunner:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        report_output = Path(str(kwargs["report_output_path"]))
        session_manifest = write_field_session_evidence(report_output.parent.parent)
        report = field_report()
        start_sequence_id = int(kwargs["sequence_id"])
        report_output.write_text(json.dumps(report), encoding="utf-8")
        return SimpleNamespace(
            to_dict=lambda: {
                "status": "FrameSequenceSent",
                "evidence_mode": "FieldSession",
                "start_sequence_id": start_sequence_id,
                "completed_frame_count": 3,
                "unity_bytes_sent": 2048,
                "latency_ms": 97.0,
                "frame_results": [
                    {"sequence_id": start_sequence_id, "unity_bytes_sent": 680, "latency_ms": 97.0},
                    {"sequence_id": start_sequence_id + 1, "unity_bytes_sent": 684, "latency_ms": 92.0},
                    {"sequence_id": start_sequence_id + 2, "unity_bytes_sent": 684, "latency_ms": 90.0},
                ],
                "session_manifest": str(session_manifest),
                "report_output": str(report_output),
                "report": report,
            }
        )


class FieldRunnerWithRecording(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        session_manifest = write_field_session_evidence(report_output.parent.parent, include_recording=True)
        report = field_report_with_recording()
        report_output.write_text(json.dumps(report), encoding="utf-8")
        payload["session_manifest"] = str(session_manifest)
        payload["report"] = report
        return SimpleNamespace(to_dict=lambda: payload)


class MissingSessionManifestRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload.pop("session_manifest")
        return SimpleNamespace(to_dict=lambda: payload)


class MissingSessionManifestFileRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["session_manifest"] = str(Path(str(kwargs["report_output_path"])).parent / "missing-session.json")
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedSessionManifestReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["latency"]["capture_to_result_ms_avg"] = 96.0
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class StaleSessionManifestDirectoryRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        stale_manifest = write_field_session_evidence(report_output.parent.parent / "old-session")
        payload["session_manifest"] = str(stale_manifest)
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedRecordingManifestRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        session_root = report_output.parent.parent / "session-output"
        stale_manifest_ref = "stale_recording_manifest.json"
        write_recording_manifest(session_root, manifest_name=stale_manifest_ref, session_id="stale-recording")
        session_path = session_root / "session.json"
        session = json.loads(session_path.read_text(encoding="utf-8"))
        session["recording_manifest"] = stale_manifest_ref
        session_path.write_text(json.dumps(session), encoding="utf-8")
        payload["report"]["recording_manifest"] = stale_manifest_ref
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedRecordingManifestSessionIdRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        manifest_path = report_output.parent.parent / "session-output" / "recording_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["session_id"] = "old-recording-session"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class InsufficientRecordingFrameCountRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        manifest_path = report_output.parent.parent / "session-output" / "recording_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["streams"]["rgb"]["frame_count"] = 1
        manifest["streams"]["depth"]["frame_count"] = 1
        manifest["streams"]["pose"]["frame_count"] = 1
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedRecordingDepthModeRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        manifest_path = report_output.parent.parent / "session-output" / "recording_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["device"]["depth_modes"] = ["LONG_THROW"]
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedSessionIdRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        _rewrite_session_metadata(
            Path(str(kwargs["report_output_path"])),
            payload,
            {"session_id": "old-outdoor-session"},
        )
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedStartedAtRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        _rewrite_session_metadata(
            Path(str(kwargs["report_output_path"])),
            payload,
            {"started_at": "2026-05-31T09:00:00+08:00"},
        )
        return SimpleNamespace(to_dict=lambda: payload)


class MismatchedEndedAtRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        _rewrite_session_metadata(
            Path(str(kwargs["report_output_path"])),
            payload,
            {"ended_at": "2026-05-31T09:30:00+08:00"},
        )
        return SimpleNamespace(to_dict=lambda: payload)


class MissingReportFileRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        Path(str(kwargs["report_output_path"])).unlink()
        return SimpleNamespace(to_dict=lambda: payload)


class EmptyMediaReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["media"] = {"screenshots": [], "recordings": []}
        return SimpleNamespace(to_dict=lambda: payload)


class MissingQualityReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"].pop("quality")
        payload["report"].pop("errors")
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class LowQualityReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["quality"]["min_icp_fitness"] = 0.44
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class LatencyCountMismatchReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["latency"]["record_count"] = 2
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class FailureCodeMismatchReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["failure_codes"] = []
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class RegisteredCountBelowGateReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["registered_transform_count"] = 2
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class RegisteredCountExceedsCompletedFramesReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["registered_transform_count"] = 4
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class MissingFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload.pop("frame_results")
        return SimpleNamespace(to_dict=lambda: payload)


class WrongStatusFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["status"] = "FrameSent"
        return SimpleNamespace(to_dict=lambda: payload)


class WrongEvidenceModeFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["evidence_mode"] = "UnitBoundary"
        return SimpleNamespace(to_dict=lambda: payload)


class WrongStartSequenceFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["start_sequence_id"] += 1
        return SimpleNamespace(to_dict=lambda: payload)


class FrameResultsCountMismatchRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["frame_results"] = payload["frame_results"][:-1]
        return SimpleNamespace(to_dict=lambda: payload)


class NonContiguousFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["frame_results"][1]["sequence_id"] = 45
        return SimpleNamespace(to_dict=lambda: payload)


class NonPositiveFrameBytesRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["frame_results"][1]["unity_bytes_sent"] = 0
        payload["unity_bytes_sent"] = sum(item["unity_bytes_sent"] for item in payload["frame_results"])
        return SimpleNamespace(to_dict=lambda: payload)


class UnityBytesMismatchFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["unity_bytes_sent"] = 1
        return SimpleNamespace(to_dict=lambda: payload)


class LatencyMismatchFrameResultsRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["latency_ms"] = 1.0
        return SimpleNamespace(to_dict=lambda: payload)


class StaleReportFileRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(
            json.dumps(
                {
                    "registered_transform_count": 99,
                    "failure_event_count": 1,
                    "latency": {"record_count": 3},
                    "media": {"screenshots": ["media/overlay.png"], "recordings": []},
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(to_dict=lambda: payload)


class ExtraFieldReportFileRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        file_report = dict(payload["report"])
        file_report["stale_extra_field"] = "old-session-evidence"
        report_output.write_text(json.dumps(file_report), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class WrongMediaReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        write_png(report_output.parent.parent / "session-output" / "media" / "old-overlay.png")
        payload["report"]["media"] = {"screenshots": ["media/old-overlay.png"], "recordings": []}
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class ExtraMediaReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        report_output = Path(str(kwargs["report_output_path"]))
        write_png(report_output.parent.parent / "session-output" / "media" / "old-overlay.png")
        payload["report"]["media"] = {
            "screenshots": ["media/overlay.png", "media/old-overlay.png"],
            "recordings": [],
        }
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class StaleSessionMediaReportRunner(FieldRunner):
    def __call__(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        payload = FieldRunner().__call__(**kwargs).to_dict()
        payload["report"]["media"] = {"screenshots": ["old/session/media/overlay.png"], "recordings": []}
        report_output = Path(str(kwargs["report_output_path"]))
        report_output.write_text(json.dumps(payload["report"]), encoding="utf-8")
        return SimpleNamespace(to_dict=lambda: payload)


class FieldAcceptanceWorkflowTests(unittest.TestCase):
    def test_prereq_block_stops_before_unity_and_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            prereqs = PrereqRunner(
                {
                    "ok": False,
                    "checked": [],
                    "missing": [
                        {
                            "key": "tool.unity",
                            "ok": False,
                            "message": "Unity Editor with UWP/HoloLens Build Support is required",
                        }
                    ],
                }
            )
            preparer = UnityPreparer()
            builder = UnityBuilder()
            packager = UnityPackager()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptancePreconditionError, "tool.unity"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=prereqs,
                    unity_preparer=preparer,
                    unity_builder=builder,
                    unity_packager=packager,
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], preparer.calls)
        self.assertEqual([], builder.calls)
        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_workflow_prepares_builds_deploys_and_runs_reported_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            prereqs = PrereqRunner({"ok": True, "checked": [{"key": "tool.unity"}], "missing": []})
            preparer = UnityPreparer()
            builder = UnityBuilder()
            packager = UnityPackager()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            record = workflow.run_field_acceptance(
                workflow.FieldAcceptanceConfig(
                    unity_editor_path=unity,
                    msbuild_path=msbuild,
                    prereq_config_path=config_path,
                    lock_path=lock_path,
                    unity_project_path=project,
                    scene_log_path=build_root / "scene.log",
                    build_output_path=build_root / "HoloLensUwp",
                    build_log_path=build_root / "build.log",
                    package_output_path=build_root / "AppPackages",
                    package_log_path=build_root / "msbuild-package.log",
                    device_portal_url="https://192.168.1.10",
                    device_portal_username="operator",
                    device_portal_password="secret",
                    device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                    device_app_id="App",
                    device_process_image_name="MarkerlessHeadRegistration.exe",
                    device_install_poll_count=20,
                    sequence_id=40,
                    frame_count=3,
                    finish_at="2026-06-01T12:00:00+08:00",
                    report_output_path=report_output,
                    screenshot_paths=(screenshot,),
                ),
                prereq_runner=prereqs,
                unity_preparer=preparer,
                unity_builder=builder,
                unity_packager=packager,
                device_deployer=deployer,
                field_runner=field_runner,
            )

        self.assertEqual(1, len(preparer.calls))
        self.assertEqual("Assets/HeadModels/SubjectHead.obj", preparer.calls[0].unity_asset_path)
        self.assertEqual(1, len(builder.calls))
        self.assertEqual(1, len(packager.calls))
        self.assertEqual(1, len(deployer.calls))
        self.assertEqual((build_root / "AppPackages" / "MarkerlessHeadRegistration.appxbundle").as_posix(), deployer.calls[0].package_path.as_posix())
        self.assertEqual("DrMa.MarkerlessHeadRegistration_abc", deployer.calls[0].package_family_name)
        self.assertEqual("App", deployer.calls[0].app_id)
        self.assertEqual("MarkerlessHeadRegistration.exe", deployer.calls[0].process_image_name)
        self.assertEqual(1, len(field_runner.calls))
        self.assertEqual(3, field_runner.calls[0]["frame_count"])
        self.assertEqual("2026-06-01T12:00:00+08:00", field_runner.calls[0]["finish_at"])
        self.assertEqual([screenshot], list(field_runner.calls[0]["screenshot_paths"]))
        payload = record.to_dict()
        self.assertEqual("FrameSequenceSent", payload["field_session"]["status"])
        self.assertEqual((build_root / "HoloLensUwp" / "MarkerlessHeadRegistration.sln").as_posix(), payload["unity_client"]["build"]["solution_path"])
        self.assertEqual((build_root / "AppPackages" / "MarkerlessHeadRegistration.appxbundle").as_posix(), payload["unity_client"]["package"]["package_path"])
        self.assertIs(True, payload["hololens_device"]["deploy"]["launched"])
        self.assertIs(True, payload["hololens_device"]["deploy"]["running"])
        self.assertEqual(3, payload["field_session"]["report"]["registered_transform_count"])
        self.assertEqual(str(report_output), field_runner.calls[0]["report_output_path"])

    def test_session_manifest_is_required_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "session_manifest"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MissingSessionManifestRunner(),
                )

    def test_session_manifest_file_must_exist_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "session_manifest file"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MissingSessionManifestFileRunner(),
                )

    def test_session_manifest_must_match_returned_report_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "session_manifest report"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedSessionManifestReportRunner(),
                )

    def test_session_manifest_must_match_configured_session_output_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "session_manifest"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    StaleSessionManifestDirectoryRunner(),
                )

    def test_recording_manifest_must_match_prereq_config_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "recording_manifest"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedRecordingManifestRunner(),
                )

    def test_recording_manifest_session_id_must_match_prereq_config_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "recording_manifest.*session_id"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedRecordingManifestSessionIdRunner(),
                )

    def test_recording_manifest_frame_counts_must_cover_completed_frames_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "recording_manifest.*frame_count"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    InsufficientRecordingFrameCountRunner(),
                )

    def test_recording_manifest_depth_mode_must_match_prereq_config_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "recording_manifest.*depth mode"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedRecordingDepthModeRunner(),
                )

    def test_session_id_must_match_prereq_config_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "session_id"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedSessionIdRunner(),
                )

    def test_started_at_must_match_prereq_config_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "started_at"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedStartedAtRunner(),
                )

    def test_ended_at_must_match_requested_finish_time_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "ended_at"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    MismatchedEndedAtRunner(),
                )

    def test_report_output_file_rejects_extra_fields_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "report output file"):
                run_acceptance_with_runner(
                    workflow,
                    Path(temp_dir),
                    ExtraFieldReportFileRunner(),
                )

    def test_workflow_reads_device_deploy_settings_from_prereq_config(self) -> None:
        workflow = load_workflow()
        old_password = os.environ.get("HL2_DEVICE_PORTAL_PASSWORD")
        os.environ["HL2_DEVICE_PORTAL_PASSWORD"] = "secret"
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                config_path = write_prereq_config(root, include_device_portal=True)
                lock_path = root / "upstream.lock.json"
                lock_path.write_text("{}", encoding="utf-8")
                unity = root / "Unity.exe"
                unity.write_text("editor", encoding="utf-8")
                msbuild = root / "MSBuild.exe"
                msbuild.write_text("msbuild", encoding="utf-8")
                project = write_unity_project(root / "UnityClient")
                build_root = root / "Build"
                build_root.mkdir()
                report_output = root / "reports" / "field-report.json"
                report_output.parent.mkdir()
                screenshot = root / "session-output" / "media" / "overlay.png"
                screenshot.parent.mkdir()
                write_png(screenshot)
                deployer = DeviceDeployer()

                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=msbuild,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        sequence_id=40,
                        frame_count=3,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [{"key": "tool.unity"}], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=deployer,
                    field_runner=FieldRunner(),
                )
        finally:
            if old_password is None:
                os.environ.pop("HL2_DEVICE_PORTAL_PASSWORD", None)
            else:
                os.environ["HL2_DEVICE_PORTAL_PASSWORD"] = old_password

        self.assertEqual(1, len(deployer.calls))
        self.assertEqual("https://192.168.1.100", deployer.calls[0].portal_url)
        self.assertEqual("operator", deployer.calls[0].username)
        self.assertEqual("secret", deployer.calls[0].password)
        self.assertEqual("DrMa.MarkerlessHeadRegistration_abc", deployer.calls[0].package_family_name)
        self.assertEqual("App", deployer.calls[0].app_id)
        self.assertEqual("MarkerlessHeadRegistration.exe", deployer.calls[0].process_image_name)

    def test_device_cli_and_prereq_config_conflict_stops_before_deploy(self) -> None:
        workflow = load_workflow()
        old_password = os.environ.get("HL2_DEVICE_PORTAL_PASSWORD")
        os.environ["HL2_DEVICE_PORTAL_PASSWORD"] = "secret"
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                config_path = write_prereq_config(root, include_device_portal=True)
                lock_path = root / "upstream.lock.json"
                lock_path.write_text("{}", encoding="utf-8")
                unity = root / "Unity.exe"
                unity.write_text("editor", encoding="utf-8")
                msbuild = root / "MSBuild.exe"
                msbuild.write_text("msbuild", encoding="utf-8")
                project = write_unity_project(root / "UnityClient")
                build_root = root / "Build"
                build_root.mkdir()
                report_output = root / "reports" / "field-report.json"
                report_output.parent.mkdir()
                screenshot = root / "session-output" / "media" / "overlay.png"
                screenshot.parent.mkdir()
                write_png(screenshot)
                deployer = DeviceDeployer()

                with self.assertRaisesRegex(workflow.FieldAcceptancePreconditionError, "device_portal.url conflicts"):
                    workflow.run_field_acceptance(
                        workflow.FieldAcceptanceConfig(
                            unity_editor_path=unity,
                            msbuild_path=msbuild,
                            prereq_config_path=config_path,
                            lock_path=lock_path,
                            unity_project_path=project,
                            scene_log_path=build_root / "scene.log",
                            build_output_path=build_root / "HoloLensUwp",
                            build_log_path=build_root / "build.log",
                            package_output_path=build_root / "AppPackages",
                            package_log_path=build_root / "msbuild-package.log",
                            device_portal_url="https://192.168.1.101",
                            finish_at="2026-06-01T12:00:00+08:00",
                            report_output_path=report_output,
                            screenshot_paths=(screenshot,),
                        ),
                        prereq_runner=PrereqRunner({"ok": True, "checked": [{"key": "tool.unity"}], "missing": []}),
                        unity_preparer=UnityPreparer(),
                        unity_builder=UnityBuilder(),
                        unity_packager=UnityPackager(),
                        device_deployer=deployer,
                        field_runner=FieldRunner(),
                    )
        finally:
            if old_password is None:
                os.environ.pop("HL2_DEVICE_PORTAL_PASSWORD", None)
            else:
                os.environ["HL2_DEVICE_PORTAL_PASSWORD"] = old_password

        self.assertEqual([], deployer.calls)

    def test_missing_finish_time_for_report_stops_before_prereq_check(self) -> None:
        workflow = load_workflow()
        prereqs = PrereqRunner({"ok": True, "checked": [], "missing": []})
        preparer = UnityPreparer()

        with self.assertRaisesRegex(workflow.FieldAcceptanceError, "finish_at"):
            workflow.run_field_acceptance(
                workflow.FieldAcceptanceConfig(
                    unity_editor_path=Path("Unity.exe"),
                    prereq_config_path=Path("prereqs.local.json"),
                    lock_path=Path("upstream.lock.json"),
                    report_output_path=Path("report.json"),
                ),
                prereq_runner=prereqs,
                unity_preparer=preparer,
            )

        self.assertEqual([], prereqs.calls)
        self.assertEqual([], preparer.calls)

    def test_unity_prepare_failure_stops_before_build_and_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            builder = UnityBuilder()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            with self.assertRaisesRegex(RuntimeError, "Unity scene generation failed"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=FailingUnityPreparer(),
                    unity_builder=builder,
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], builder.calls)
        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_unity_prepare_evidence_requires_generated_scene_before_build(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            builder = UnityBuilder()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "UnityClient preparation scene asset"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=MissingSceneArtifactUnityPreparer(),
                    unity_builder=builder,
                    unity_packager=UnityPackager(),
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], builder.calls)
        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_unity_prepare_evidence_requires_non_empty_scene_log_before_build(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            builder = UnityBuilder()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "scene log must be non-empty"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=EmptySceneLogUnityPreparer(),
                    unity_builder=builder,
                    unity_packager=UnityPackager(),
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], builder.calls)
        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_unity_prepare_evidence_scene_log_must_match_requested_path_before_build(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            builder = UnityBuilder()
            deployer = DeviceDeployer()
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested scene log path"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=MismatchedSceneLogUnityPreparer(),
                    unity_builder=builder,
                    unity_packager=UnityPackager(),
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], builder.calls)
        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_missing_unity_build_evidence_stops_before_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            field_runner = FieldRunner()
            deployer = DeviceDeployer()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "Unity build evidence"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=MissingBuildEvidenceBuilder(),
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_missing_unity_package_evidence_stops_before_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            field_runner = FieldRunner()
            deployer = DeviceDeployer()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "Unity package evidence"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=msbuild,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=MissingPackageEvidencePackager(),
                    device_deployer=deployer,
                    field_runner=field_runner,
                )

        self.assertEqual([], deployer.calls)
        self.assertEqual([], field_runner.calls)

    def test_missing_device_deploy_evidence_stops_before_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "HoloLens device deploy evidence"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=msbuild,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=MissingDeviceDeployEvidenceDeployer(),
                    field_runner=field_runner,
                )

        self.assertEqual([], field_runner.calls)

    def test_device_deploy_package_full_name_must_match_family_before_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "PackageFullName"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=msbuild,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=MismatchedDevicePackageFullNameDeployer(),
                    field_runner=field_runner,
                )

        self.assertEqual([], field_runner.calls)

    def test_device_deploy_package_full_name_must_be_full_identity_before_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            msbuild = root / "MSBuild.exe"
            msbuild.write_text("msbuild", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)
            field_runner = FieldRunner()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "PackageFullName"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=msbuild,
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=FamilyShapedDevicePackageFullNameDeployer(),
                    field_runner=field_runner,
                )

        self.assertEqual([], field_runner.calls)

    def test_missing_report_file_is_rejected_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "report output file"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=MissingReportFileRunner(),
                )

    def test_stale_report_file_is_rejected_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "report output file"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=StaleReportFileRunner(),
                )

    def test_empty_report_media_is_rejected_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "media evidence"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=EmptyMediaReportRunner(),
                )

    def test_report_quality_metrics_are_required_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "quality evidence"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=MissingQualityReportRunner(),
                )

    def test_report_quality_threshold_failure_is_rejected_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "min_icp_fitness"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=LowQualityReportRunner(),
                )

    def test_report_latency_count_must_match_completed_frames_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "latency\\.record_count"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=LatencyCountMismatchReportRunner(),
                )

    def test_report_failure_codes_must_match_failure_events_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "failure_codes"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=FailureCodeMismatchReportRunner(),
                )

    def test_report_registered_count_must_meet_consecutive_gate_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "registered_transform_count"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=RegisteredCountBelowGateReportRunner(),
                )

    def test_report_registered_count_cannot_exceed_completed_frames_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "registered_transform_count"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=RegisteredCountExceedsCompletedFramesReportRunner(),
                )

    def test_frame_results_are_required_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "frame_results"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=MissingFrameResultsRunner(),
                )

    def test_frame_results_require_frame_sequence_status_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "FrameSequenceSent"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=WrongStatusFrameResultsRunner(),
                )

    def test_frame_results_require_field_session_evidence_mode_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "evidence_mode"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=WrongEvidenceModeFrameResultsRunner(),
                )

    def test_frame_results_start_sequence_must_match_request_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "start_sequence_id"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=WrongStartSequenceFrameResultsRunner(),
                )

    def test_frame_results_count_must_match_completed_frames_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "frame_results count"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=FrameResultsCountMismatchRunner(),
                )

    def test_frame_results_sequence_ids_must_be_contiguous_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "sequence_id"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=NonContiguousFrameResultsRunner(),
                )

    def test_frame_results_require_positive_unity_bytes_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "unity_bytes_sent"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=NonPositiveFrameBytesRunner(),
                )

    def test_frame_results_must_match_unity_bytes_sent_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "unity_bytes_sent"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=UnityBytesMismatchFrameResultsRunner(),
                )

    def test_frame_results_must_match_latency_summary_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            write_png(screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "latency_ms"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        sequence_id=40,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=LatencyMismatchFrameResultsRunner(),
                )

    def test_report_media_must_match_requested_screenshot_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            screenshot.write_text("not-a-real-png", encoding="utf-8")

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=WrongMediaReportRunner(),
                )

    def test_report_media_rejects_extra_unrequested_screenshot_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()
            screenshot = root / "session-output" / "media" / "overlay.png"
            screenshot.parent.mkdir()
            screenshot.write_text("not-a-real-png", encoding="utf-8")

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "unrequested media"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(screenshot,),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=ExtraMediaReportRunner(),
                )

    def test_report_media_rejects_longer_stale_path_with_same_filename_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = write_prereq_config(root)
            lock_path = root / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            unity = root / "Unity.exe"
            unity.write_text("editor", encoding="utf-8")
            project = write_unity_project(root / "UnityClient")
            build_root = root / "Build"
            build_root.mkdir()
            report_output = root / "reports" / "field-report.json"
            report_output.parent.mkdir()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media"):
                workflow.run_field_acceptance(
                    workflow.FieldAcceptanceConfig(
                        unity_editor_path=unity,
                        msbuild_path=root / "MSBuild.exe",
                        prereq_config_path=config_path,
                        lock_path=lock_path,
                        unity_project_path=project,
                        scene_log_path=build_root / "scene.log",
                        build_output_path=build_root / "HoloLensUwp",
                        build_log_path=build_root / "build.log",
                        package_output_path=build_root / "AppPackages",
                        package_log_path=build_root / "msbuild-package.log",
                        device_portal_url="https://192.168.1.10",
                        device_portal_username="operator",
                        device_portal_password="secret",
                        device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        device_app_id="App",
                        device_process_image_name="MarkerlessHeadRegistration.exe",
                        device_install_poll_count=20,
                        finish_at="2026-06-01T12:00:00+08:00",
                        report_output_path=report_output,
                        screenshot_paths=(Path("media") / "overlay.png",),
                    ),
                    prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
                    unity_preparer=UnityPreparer(),
                    unity_builder=UnityBuilder(),
                    unity_packager=UnityPackager(),
                    device_deployer=DeviceDeployer(),
                    field_runner=StaleSessionMediaReportRunner(),
                )

    def test_requested_screenshot_file_must_exist_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            missing_screenshot = root / "media" / "overlay.png"
            missing_screenshot.parent.mkdir()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media file"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunner(),
                    screenshot_paths=(missing_screenshot,),
                )

    def test_requested_screenshot_must_be_same_file_as_report_media_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            outside_session_screenshot = root / "media" / "overlay.png"
            outside_session_screenshot.parent.mkdir()
            write_png(outside_session_screenshot)

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunner(),
                    screenshot_paths=(outside_session_screenshot,),
                )

    def test_requested_screenshot_signature_must_be_valid_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            screenshot = root / "media" / "overlay.png"
            screenshot.parent.mkdir()
            screenshot.write_bytes(b"not-a-real-png")

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media.*signature"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunner(),
                    screenshot_paths=(screenshot,),
                )

    def test_requested_screenshot_suffix_must_be_supported_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            screenshot = root / "media" / "overlay.gif"
            screenshot.parent.mkdir()
            screenshot.write_bytes(b"GIF89a")

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "file type"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunner(),
                    screenshot_paths=(screenshot,),
                )

    def test_requested_recording_file_must_exist_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            screenshot = root / "session-output" / "media" / "overlay.png"
            missing_recording = root / "media" / "session.mp4"
            missing_recording.parent.mkdir()

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media file"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunnerWithRecording(),
                    screenshot_paths=(screenshot,),
                    recording_paths=(missing_recording,),
                )

    def test_requested_media_rejects_invalid_jpeg_mov_and_mkv_signatures_after_field_session(self) -> None:
        workflow = load_workflow()
        cases = (
            ("jpeg", "screenshots", "overlay.jpg", b"not-a-jpeg"),
            ("mov", "recordings", "session.mov", b"not-a-mov"),
            ("mkv", "recordings", "session.mkv", b"not-a-mkv"),
        )
        for case_name, kind, filename, content in cases:
            with self.subTest(case_name=case_name):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    requested_media = root / "media" / filename
                    requested_media.parent.mkdir()
                    requested_media.write_bytes(content)
                    if kind == "screenshots":
                        screenshot_paths = (requested_media,)
                        recording_paths: tuple[Path, ...] = ()
                        runner = FieldRunner()
                    else:
                        screenshot_paths = (root / "session-output" / "media" / "overlay.png",)
                        recording_paths = (requested_media,)
                        runner = FieldRunnerWithRecording()

                    with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media.*signature"):
                        run_acceptance_with_media_paths(
                            workflow,
                            root,
                            runner,
                            screenshot_paths=screenshot_paths,
                            recording_paths=recording_paths,
                        )

    def test_requested_recording_signature_must_be_valid_after_field_session(self) -> None:
        workflow = load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            screenshot = root / "session-output" / "media" / "overlay.png"
            recording = root / "media" / "session.mp4"
            recording.parent.mkdir()
            recording.write_bytes(b"not-a-real-mp4")

            with self.assertRaisesRegex(workflow.FieldAcceptanceError, "requested media.*signature"):
                run_acceptance_with_media_paths(
                    workflow,
                    root,
                    FieldRunnerWithRecording(),
                    screenshot_paths=(screenshot,),
                    recording_paths=(recording,),
                )

    def test_cli_reports_json_error_for_missing_prereqs(self) -> None:
        workflow = load_workflow()
        buffer = io.StringIO()

        exit_code = workflow.main(
            [
                "--unity-editor",
                "missing-Unity.exe",
                "--config",
                "missing-prereqs.local.json",
                "--lock",
                "missing-upstream.lock.json",
                "--finish-at",
                "2026-06-01T12:00:00+08:00",
                "--report-output",
                "reports/field-report.json",
                "--screenshot",
                "media/overlay.png",
            ],
            output=buffer,
        )

        payload = json.loads(buffer.getvalue())
        self.assertEqual(2, exit_code)
        self.assertIs(False, payload["ok"])
        self.assertIn("error", payload)


def run_acceptance_with_runner(workflow: object, root: Path, field_runner: object) -> object:
    screenshot = root / "session-output" / "media" / "overlay.png"
    return run_acceptance_with_media_paths(
        workflow,
        root,
        field_runner,
        screenshot_paths=(screenshot,),
    )


def run_acceptance_with_media_paths(
    workflow: object,
    root: Path,
    field_runner: object,
    *,
    screenshot_paths: tuple[Path, ...],
    recording_paths: tuple[Path, ...] = (),
) -> object:
    config_path = write_prereq_config(root)
    lock_path = root / "upstream.lock.json"
    lock_path.write_text("{}", encoding="utf-8")
    unity = root / "Unity.exe"
    unity.write_text("editor", encoding="utf-8")
    project = write_unity_project(root / "UnityClient")
    build_root = root / "Build"
    build_root.mkdir()
    report_output = root / "reports" / "field-report.json"
    report_output.parent.mkdir()

    return workflow.run_field_acceptance(
        workflow.FieldAcceptanceConfig(
            unity_editor_path=unity,
            msbuild_path=root / "MSBuild.exe",
            prereq_config_path=config_path,
            lock_path=lock_path,
            unity_project_path=project,
            scene_log_path=build_root / "scene.log",
            build_output_path=build_root / "HoloLensUwp",
            build_log_path=build_root / "build.log",
            package_output_path=build_root / "AppPackages",
            package_log_path=build_root / "msbuild-package.log",
            device_portal_url="https://192.168.1.10",
            device_portal_username="operator",
            device_portal_password="secret",
            device_package_family_name="DrMa.MarkerlessHeadRegistration_abc",
            device_app_id="App",
            device_process_image_name="MarkerlessHeadRegistration.exe",
            device_install_poll_count=20,
            sequence_id=40,
            frame_count=3,
            finish_at="2026-06-01T12:00:00+08:00",
            report_output_path=report_output,
            screenshot_paths=screenshot_paths,
            recording_paths=recording_paths,
        ),
        prereq_runner=PrereqRunner({"ok": True, "checked": [], "missing": []}),
        unity_preparer=UnityPreparer(),
        unity_builder=UnityBuilder(),
        unity_packager=UnityPackager(),
        device_deployer=DeviceDeployer(),
        field_runner=field_runner,
    )


def _rewrite_session_metadata(report_output: Path, payload: dict[str, object], values: dict[str, str]) -> None:
    session_path = report_output.parent.parent / "session-output" / "session.json"
    session = json.loads(session_path.read_text(encoding="utf-8"))
    session.update(values)
    session_path.write_text(json.dumps(session), encoding="utf-8")
    report = payload["report"]
    assert isinstance(report, dict)
    report.update(values)
    report_output.write_text(json.dumps(report), encoding="utf-8")


def write_field_session_evidence(root: Path, *, include_recording: bool = False) -> Path:
    session_root = root / "session-output"
    (session_root / "logs").mkdir(parents=True, exist_ok=True)
    write_recording_manifest(session_root)
    _write_jsonl(session_root / "logs" / "initial_pose.jsonl", initial_pose_records())
    _write_jsonl(session_root / "logs" / "transforms.jsonl", registered_results())
    _write_jsonl(
        session_root / "logs" / "latency.jsonl",
        [
            {"timestamp_ms": 1000.0, "capture_to_result_ms": 93.0},
            {"timestamp_ms": 1100.0, "capture_to_result_ms": 95.0},
            {"timestamp_ms": 1200.0, "capture_to_result_ms": 97.0},
        ],
    )
    _write_jsonl(
        session_root / "logs" / "failures.jsonl",
        [
            {
                "code": "LOW_ROI_CONFIDENCE",
                "severity": "Warning",
                "message": "ROI confidence dropped below the review threshold before recovery.",
                "timestamp_ms": 1300,
                "details": {"frame_index": 1},
            }
        ],
    )
    media_root = session_root / "media"
    media_root.mkdir(parents=True, exist_ok=True)
    write_png(media_root / "overlay.png")
    if include_recording:
        write_mp4(media_root / "session.mp4")
    session = {
        "session_id": "outdoor-001",
        "started_at": "2026-06-01T11:50:00+08:00",
        "ended_at": "2026-06-01T12:00:00+08:00",
        "recording_manifest": "recording_manifest.json",
        "initial_pose_log": "logs/initial_pose.jsonl",
        "transform_log": "logs/transforms.jsonl",
        "latency_log": "logs/latency.jsonl",
        "failure_log": "logs/failures.jsonl",
        "media": {
            "screenshots": ["media/overlay.png"],
            "recordings": ["media/session.mp4"] if include_recording else [],
        },
    }
    session_path = session_root / "session.json"
    session_path.write_text(json.dumps(session), encoding="utf-8")
    return session_path


def initial_pose_records() -> list[dict[str, object]]:
    return [
        {
            "status": "InitialPoseAccepted",
            "mode": "PnP",
            "source_frame": "MODEL",
            "target_frame": "W_PC",
            "matrix4x4": [
                [1.0, 0.0, 0.0, 0.01 * index],
                [0.0, 1.0, 0.0, 0.02],
                [0.0, 0.0, 1.0, 0.03],
                [0.0, 0.0, 0.0, 1.0],
            ],
            "timestamp_ms": 990 + index * 100,
            "landmark_count": 8,
            "reprojection_error_px": 3.8 + (0.1 * index),
            "marker_points_used": False,
            "operator_id": None,
            "manual_reason": None,
        }
        for index in range(3)
    ]


def write_recording_manifest(
    session_root: Path,
    *,
    manifest_name: str = "recording_manifest.json",
    session_id: str = "outdoor-001",
) -> Path:
    manifest = {
        "session_id": session_id,
        "capture_type": "real_hololens2",
        "markerless": True,
        "uses_marker_points": False,
        "device": {
            "model": "HoloLens 2",
            "research_mode": True,
            "developer_mode": True,
            "depth_modes": ["AHAT"],
        },
        "environment": {
            "location_type": "outdoor",
            "distance_m": 1.0,
            "illumination": "overcast daylight",
            "occlusion": "none",
            "subject_posture": "standing",
        },
        "streams": {
            "rgb": {"path": "rgb/index.json", "frame_count": 120},
            "depth": {"path": "depth/index.json", "frame_count": 120, "unit": "m"},
            "pose": {"path": "pose/index.json", "frame_count": 120},
        },
        "head_model": {
            "path": "models/subject_head.ply",
            "unit": "m",
            "orientation": "RAS",
        },
        "evidence": {
            "operator": "research-tech",
            "recorded_at": "2026-06-01T11:45:00+08:00",
        },
    }
    for stream in manifest["streams"].values():
        stream_path = session_root / str(stream["path"])
        stream_path.parent.mkdir(parents=True, exist_ok=True)
        stream_path.write_text("[]", encoding="utf-8")
    model_path = session_root / "models" / "subject_head.ply"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text("ply\n", encoding="utf-8")
    manifest_path = session_root / manifest_name
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


def registered_results() -> list[dict[str, object]]:
    quality_rows = [
        quality(roi_confidence=0.88, valid_depth_points=1800, pnp_error=3.8, fitness=0.61, rmse=0.011, age=110, passes=3),
        quality(roi_confidence=0.90, valid_depth_points=1850, pnp_error=4.2, fitness=0.63, rmse=0.012, age=120, passes=4),
        quality(roi_confidence=0.91, valid_depth_points=1900, pnp_error=3.6, fitness=0.64, rmse=0.010, age=100, passes=5),
    ]
    return [
        {
            "status": "Registered",
            "transform": {
                "source_frame": "MODEL",
                "target_frame": "W_PC",
                "purpose": "CONTROL",
                "matrix4x4": [
                    [1.0, 0.0, 0.0, 0.01 * index],
                    [0.0, 1.0, 0.0, 0.02],
                    [0.0, 0.0, 1.0, 0.03],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                "timestamp_ms": 1000 + index * 100,
                "quality": row,
            },
            "quality": row,
            "failure": None,
        }
        for index, row in enumerate(quality_rows)
    ]


def quality(
    *,
    roi_confidence: float,
    valid_depth_points: int,
    pnp_error: float,
    fitness: float,
    rmse: float,
    age: int,
    passes: int,
) -> dict[str, object]:
    return {
        "roi_confidence": roi_confidence,
        "valid_depth_points": valid_depth_points,
        "pnp_reprojection_error_px": pnp_error,
        "icp_fitness": fitness,
        "icp_inlier_rmse_m": rmse,
        "transform_age_ms": age,
        "consecutive_pass_frames": passes,
    }


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text(
        "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def write_prereq_config(root: Path, *, include_device_portal: bool = False) -> Path:
    asset = root / "models" / "subject_head.obj"
    asset.parent.mkdir()
    asset.write_text("o SubjectHead\nv 0 0 0\nv 0 1 0\nv 1 0 0\nf 1 2 3\n", encoding="utf-8")
    metadata = root / "models" / "subject_head.metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "asset_path": str(asset),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    session_dir = root / "session-output"
    session_dir.mkdir()
    recording_manifest = write_recording_manifest(session_dir)
    config = {
        "assets": {
            "head_model_path": str(asset),
            "head_model_metadata_path": str(metadata),
        },
        "streams": {
            "depth_mode": "AHAT",
        },
        "session": {
            "session_id": "outdoor-001",
            "started_at": "2026-06-01T11:50:00+08:00",
            "output_dir": str(root / "session-output"),
        },
        "test_data": {
            "outdoor_recording_manifest": str(recording_manifest),
        },
        "manual_initial_pose_transport": {
            "pc_host": "192.168.1.10",
            "pc_port": 38110,
            "connect_timeout_s": 0.5,
        },
    }
    if include_device_portal:
        config["device_portal"] = {
            "url": "https://192.168.1.100",
            "username": "operator",
            "password_env": "HL2_DEVICE_PORTAL_PASSWORD",
            "package_family_name": "DrMa.MarkerlessHeadRegistration_abc",
            "app_id": "App",
            "process_image_name": "MarkerlessHeadRegistration.exe",
            "install_poll_count": 20,
        }
    config_path = root / "prereqs.local.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config_path


def write_unity_project(project: Path) -> Path:
    (project / "ProjectSettings").mkdir(parents=True)
    (project / "Packages").mkdir()
    (project / "Assets" / "Editor").mkdir(parents=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2020.3.46f1\n",
        encoding="utf-8",
    )
    (project / "Packages" / "manifest.json").write_text('{"dependencies": {}}\n', encoding="utf-8")
    (project / "Assets" / "Editor" / "HoloLensSceneBuilder.cs").write_text(
        "public static class HoloLensSceneBuilder {}\n",
        encoding="utf-8",
    )
    (project / "Assets" / "Editor" / "HoloLensUwpBuild.cs").write_text(
        "public static class HoloLensUwpBuild {}\n",
        encoding="utf-8",
    )
    return project


if __name__ == "__main__":
    unittest.main()


