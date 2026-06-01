from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
FIELD_APP_PATH = ROOT / "RegistrationService" / "field_session_app.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


field_session_app = load_module("field_session_app", FIELD_APP_PATH)


class Builder:
    def __init__(self, evidence_mode: str) -> None:
        self.evidence_mode = evidence_mode
        self.calls: list[tuple[Path, Path | None]] = []
        self.evidence_writer = EvidenceWriter()

    def build_field_session_components_from_prereq_config(
        self,
        *,
        config_path: str | Path,
        lock_path: str | Path | None,
    ) -> object:
        self.calls.append((Path(config_path), Path(lock_path) if lock_path is not None else None))
        return SimpleNamespace(
            service_app="service-app",
            stream_session="stream-session",
            frame_input_builder="frame-input-builder",
            display_mapping_provider="display-mapping-provider",
            unity_sender="unity-sender",
            evidence_writer=self.evidence_writer,
            depth_metrics_recorder="depth-metrics-recorder",
            evidence_mode=self.evidence_mode,
        )


class MissingManifestBuilder(Builder):
    def __init__(self, evidence_mode: str) -> None:
        super().__init__(evidence_mode)
        self.evidence_writer = MissingManifestEvidenceWriter()


class EvidenceWriter:
    def __init__(self) -> None:
        self.finish_calls: list[str] = []
        self.media_calls: list[tuple[str, Path]] = []
        self.events: list[tuple[str, object]] = []

    def add_media_reference(self, kind: str, path: str | Path) -> None:
        media_path = Path(path)
        self.media_calls.append((kind, media_path))
        self.events.append(("media", (kind, media_path)))

    def finish(self, ended_at: str) -> Path:
        self.finish_calls.append(ended_at)
        self.events.append(("finish", ended_at))
        return Path("session-output/session.json")


class MissingManifestEvidenceWriter(EvidenceWriter):
    def finish(self, ended_at: str) -> Path:
        self.finish_calls.append(ended_at)
        self.events.append(("finish", ended_at))
        return Path("missing-session-output/session.json")


class ReportWriter:
    def __init__(self) -> None:
        self.calls: list[tuple[Path, Path]] = []

    def write_session_report_file(self, session_path: Path, output_path: Path) -> dict[str, object]:
        self.calls.append((session_path, output_path))
        return {
            "session_id": "field-session-001",
            "registered_transform_count": 2,
            "failure_event_count": 1,
        }


class Runner:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.sequence_calls: list[dict[str, object]] = []

    def run_single_frame_registration_session(self, **kwargs: object) -> object:
        self.calls.append(dict(kwargs))
        return SimpleNamespace(
            status="RegisteredFrameSent",
            evidence_mode=kwargs["evidence_mode"],
            unity_bytes_sent=512,
            latency_ms=95.0,
        )

    def run_registration_frame_sequence(self, **kwargs: object) -> object:
        self.sequence_calls.append(dict(kwargs))
        return SimpleNamespace(
            status="FrameSequenceSent",
            evidence_mode=kwargs["evidence_mode"],
            start_sequence_id=kwargs["start_sequence_id"],
            completed_frame_count=kwargs["frame_count"],
            frame_results=(
                SimpleNamespace(sequence_id=kwargs["start_sequence_id"], unity_bytes_sent=512, latency_ms=95.0),
                SimpleNamespace(sequence_id=kwargs["start_sequence_id"] + 1, unity_bytes_sent=513, latency_ms=90.0),
            ),
        )


class FailingRunner(Runner):
    def run_registration_frame_sequence(self, **kwargs: object) -> object:
        self.sequence_calls.append(dict(kwargs))
        raise RuntimeError("sequence runner failed before report")


class FieldSessionAppTests(unittest.TestCase):
    def test_run_once_builds_components_and_invokes_runner_as_field_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "prereqs.local.json"
            config_path.write_text("{}", encoding="utf-8")
            lock_path = Path(temp_dir) / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            builder = Builder("FieldSession")
            runner = Runner()
            original_builder = field_session_app.field_session_assembly
            original_runner = field_session_app.session_runner
            field_session_app.field_session_assembly = builder
            field_session_app.session_runner = runner
            try:
                record = field_session_app.run_field_session_once_from_config(
                    config_path=config_path,
                    lock_path=lock_path,
                    sequence_id=7,
                    clock_ms=lambda: 1000,
                )
            finally:
                field_session_app.field_session_assembly = original_builder
                field_session_app.session_runner = original_runner

        self.assertEqual([(config_path, lock_path)], builder.calls)
        self.assertEqual("RegisteredFrameSent", record.status)
        self.assertEqual("FieldSession", record.evidence_mode)
        self.assertEqual(512, record.unity_bytes_sent)
        self.assertEqual(95.0, record.latency_ms)
        self.assertEqual(1, len(runner.calls))
        call = runner.calls[0]
        self.assertEqual("service-app", call["service_app"])
        self.assertEqual("stream-session", call["stream_session"])
        self.assertEqual("frame-input-builder", call["frame_input_builder"])
        self.assertEqual("display-mapping-provider", call["display_mapping_provider"])
        self.assertEqual("unity-sender", call["unity_sender"])
        self.assertIs(builder.evidence_writer, call["evidence_writer"])
        self.assertEqual("depth-metrics-recorder", call["depth_metrics_recorder"])
        self.assertEqual(7, call["sequence_id"])
        self.assertEqual("FieldSession", call["evidence_mode"])

    def test_run_sequence_builds_components_and_invokes_connected_runner(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "prereqs.local.json"
            config_path.write_text("{}", encoding="utf-8")
            lock_path = Path(temp_dir) / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            builder = Builder("FieldSession")
            runner = Runner()
            original_builder = field_session_app.field_session_assembly
            original_runner = field_session_app.session_runner
            field_session_app.field_session_assembly = builder
            field_session_app.session_runner = runner
            try:
                record = field_session_app.run_field_session_from_config(
                    config_path=config_path,
                    lock_path=lock_path,
                    sequence_id=20,
                    frame_count=2,
                    clock_ms=lambda: 1000,
                )
            finally:
                field_session_app.field_session_assembly = original_builder
                field_session_app.session_runner = original_runner

        self.assertEqual([], runner.calls)
        self.assertEqual(1, len(runner.sequence_calls))
        call = runner.sequence_calls[0]
        self.assertEqual("service-app", call["service_app"])
        self.assertEqual("stream-session", call["stream_session"])
        self.assertEqual("frame-input-builder", call["frame_input_builder"])
        self.assertEqual("display-mapping-provider", call["display_mapping_provider"])
        self.assertEqual("unity-sender", call["unity_sender"])
        self.assertIs(builder.evidence_writer, call["evidence_writer"])
        self.assertEqual("depth-metrics-recorder", call["depth_metrics_recorder"])
        self.assertEqual(20, call["start_sequence_id"])
        self.assertEqual(2, call["frame_count"])
        self.assertEqual("FieldSession", call["evidence_mode"])
        self.assertEqual("FrameSequenceSent", record.status)
        self.assertEqual("FieldSession", record.evidence_mode)
        self.assertEqual(20, record.start_sequence_id)
        self.assertEqual(2, record.completed_frame_count)
        self.assertEqual(1025, record.unity_bytes_sent)
        self.assertEqual(95.0, record.latency_ms)
        self.assertEqual([20, 21], [item["sequence_id"] for item in record.to_dict()["frame_results"]])

    def test_run_sequence_can_finish_session_and_write_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "prereqs.local.json"
            config_path.write_text("{}", encoding="utf-8")
            lock_path = Path(temp_dir) / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            report_output = Path(temp_dir) / "report.json"
            builder = Builder("FieldSession")
            runner = Runner()
            report_writer = ReportWriter()
            original_builder = field_session_app.field_session_assembly
            original_runner = field_session_app.session_runner
            original_report = field_session_app.session_report
            field_session_app.field_session_assembly = builder
            field_session_app.session_runner = runner
            field_session_app.session_report = report_writer
            try:
                record = field_session_app.run_field_session_from_config(
                    config_path=config_path,
                    lock_path=lock_path,
                    sequence_id=20,
                    frame_count=2,
                    finish_at="2026-06-01T11:15:00+08:00",
                    report_output_path=report_output,
                    clock_ms=lambda: 1000,
                )
            finally:
                field_session_app.field_session_assembly = original_builder
                field_session_app.session_runner = original_runner
                field_session_app.session_report = original_report

        self.assertEqual(["2026-06-01T11:15:00+08:00"], builder.evidence_writer.finish_calls)
        self.assertEqual([(Path("session-output/session.json"), report_output)], report_writer.calls)
        payload = record.to_dict()
        self.assertEqual("session-output/session.json", payload["session_manifest"])
        self.assertEqual(report_output.as_posix(), payload["report_output"])
        self.assertEqual(2, payload["report"]["registered_transform_count"])

    def test_run_sequence_adds_media_references_before_finish_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "prereqs.local.json"
            config_path.write_text("{}", encoding="utf-8")
            lock_path = Path(temp_dir) / "upstream.lock.json"
            lock_path.write_text("{}", encoding="utf-8")
            screenshot = Path(temp_dir) / "overlay.png"
            recording = Path(temp_dir) / "session.mp4"
            report_output = Path(temp_dir) / "report.json"
            builder = Builder("FieldSession")
            runner = Runner()
            report_writer = ReportWriter()
            original_builder = field_session_app.field_session_assembly
            original_runner = field_session_app.session_runner
            original_report = field_session_app.session_report
            field_session_app.field_session_assembly = builder
            field_session_app.session_runner = runner
            field_session_app.session_report = report_writer
            try:
                field_session_app.run_field_session_from_config(
                    config_path=config_path,
                    lock_path=lock_path,
                    sequence_id=20,
                    frame_count=2,
                    finish_at="2026-06-01T11:15:00+08:00",
                    report_output_path=report_output,
                    screenshot_paths=[screenshot],
                    recording_paths=[recording],
                    clock_ms=lambda: 1000,
                )
            finally:
                field_session_app.field_session_assembly = original_builder
                field_session_app.session_runner = original_runner
                field_session_app.session_report = original_report

        self.assertEqual(
            [("screenshots", screenshot), ("recordings", recording)],
            builder.evidence_writer.media_calls,
        )
        self.assertEqual(
            [
                ("media", ("screenshots", screenshot)),
                ("media", ("recordings", recording)),
                ("finish", "2026-06-01T11:15:00+08:00"),
            ],
            builder.evidence_writer.events,
        )

    def test_media_references_require_finish_time_before_component_build(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        try:
            with self.assertRaisesRegex(field_session_app.FieldSessionAppError, "finish_at"):
                field_session_app.run_field_session_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=0,
                    frame_count=2,
                    screenshot_paths=["overlay.png"],
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

        self.assertEqual([], builder.calls)
        self.assertEqual([], runner.calls)
        self.assertEqual([], runner.sequence_calls)

    def test_runner_failure_does_not_finish_or_attach_media(self) -> None:
        builder = Builder("FieldSession")
        runner = FailingRunner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        try:
            with self.assertRaisesRegex(RuntimeError, "sequence runner failed"):
                field_session_app.run_field_session_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=0,
                    frame_count=2,
                    finish_at="2026-06-01T11:15:00+08:00",
                    screenshot_paths=["overlay.png"],
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

        self.assertEqual([], builder.evidence_writer.finish_calls)
        self.assertEqual([], builder.evidence_writer.media_calls)

    def test_finish_without_report_requires_existing_session_manifest(self) -> None:
        builder = MissingManifestBuilder("FieldSession")
        runner = Runner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        try:
            with self.assertRaisesRegex(field_session_app.FieldSessionAppError, "session_manifest file"):
                field_session_app.run_field_session_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=20,
                    frame_count=2,
                    finish_at="2026-06-01T11:15:00+08:00",
                    clock_ms=lambda: 1000,
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

    def test_report_output_requires_finish_time_before_component_build(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        report_writer = ReportWriter()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        original_report = field_session_app.session_report
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        field_session_app.session_report = report_writer
        try:
            with self.assertRaisesRegex(field_session_app.FieldSessionAppError, "finish_at"):
                field_session_app.run_field_session_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=0,
                    frame_count=2,
                    report_output_path="report.json",
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner
            field_session_app.session_report = original_report

        self.assertEqual([], builder.calls)
        self.assertEqual([], runner.calls)
        self.assertEqual([], runner.sequence_calls)
        self.assertEqual([], report_writer.calls)

    def test_run_sequence_rejects_zero_frame_count_before_component_build(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        try:
            with self.assertRaisesRegex(field_session_app.FieldSessionAppError, "frame_count"):
                field_session_app.run_field_session_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=0,
                    frame_count=0,
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

        self.assertEqual([], builder.calls)
        self.assertEqual([], runner.calls)
        self.assertEqual([], runner.sequence_calls)

    def test_cli_frame_count_invokes_sequence_runner_and_reports_frame_results(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        buffer = io.StringIO()
        try:
            exit_code = field_session_app.main(
                [
                    "--config",
                    "prereqs.local.json",
                    "--lock",
                    "upstream.lock.json",
                    "--sequence-id",
                    "20",
                    "--frame-count",
                    "2",
                ],
                output=buffer,
            )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

        payload = json.loads(buffer.getvalue())
        self.assertEqual(0, exit_code)
        self.assertIs(True, payload["ok"])
        self.assertEqual("FrameSequenceSent", payload["run"]["status"])
        self.assertEqual(2, payload["run"]["completed_frame_count"])
        self.assertEqual([20, 21], [item["sequence_id"] for item in payload["run"]["frame_results"]])

    def test_cli_can_finish_session_and_report_output(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        report_writer = ReportWriter()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        original_report = field_session_app.session_report
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        field_session_app.session_report = report_writer
        buffer = io.StringIO()
        try:
            exit_code = field_session_app.main(
                [
                    "--config",
                    "prereqs.local.json",
                    "--lock",
                    "upstream.lock.json",
                    "--sequence-id",
                    "20",
                    "--frame-count",
                    "2",
                    "--finish-at",
                    "2026-06-01T11:15:00+08:00",
                    "--report-output",
                    "report.json",
                ],
                output=buffer,
            )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner
            field_session_app.session_report = original_report

        payload = json.loads(buffer.getvalue())
        self.assertEqual(0, exit_code)
        self.assertIs(True, payload["ok"])
        self.assertEqual("session-output/session.json", payload["run"]["session_manifest"])
        self.assertEqual("report.json", payload["run"]["report_output"])
        self.assertEqual(1, payload["run"]["report"]["failure_event_count"])

    def test_cli_can_attach_media_before_report_export(self) -> None:
        builder = Builder("FieldSession")
        runner = Runner()
        report_writer = ReportWriter()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        original_report = field_session_app.session_report
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        field_session_app.session_report = report_writer
        buffer = io.StringIO()
        try:
            exit_code = field_session_app.main(
                [
                    "--config",
                    "prereqs.local.json",
                    "--lock",
                    "upstream.lock.json",
                    "--sequence-id",
                    "20",
                    "--frame-count",
                    "2",
                    "--finish-at",
                    "2026-06-01T11:15:00+08:00",
                    "--report-output",
                    "report.json",
                    "--screenshot",
                    "overlay.png",
                    "--recording",
                    "session.mp4",
                ],
                output=buffer,
            )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner
            field_session_app.session_report = original_report

        self.assertEqual(0, exit_code)
        self.assertEqual(
            [("screenshots", Path("overlay.png")), ("recordings", Path("session.mp4"))],
            builder.evidence_writer.media_calls,
        )

    def test_run_once_rejects_unit_boundary_components_before_runner(self) -> None:
        builder = Builder("UnitBoundary")
        runner = Runner()
        original_builder = field_session_app.field_session_assembly
        original_runner = field_session_app.session_runner
        field_session_app.field_session_assembly = builder
        field_session_app.session_runner = runner
        try:
            with self.assertRaisesRegex(field_session_app.FieldSessionAppError, "FieldSession"):
                field_session_app.run_field_session_once_from_config(
                    config_path="prereqs.local.json",
                    lock_path=None,
                    sequence_id=0,
                )
        finally:
            field_session_app.field_session_assembly = original_builder
            field_session_app.session_runner = original_runner

        self.assertEqual([], runner.calls)

    def test_cli_reports_json_error_when_prereq_config_is_missing(self) -> None:
        buffer = io.StringIO()

        exit_code = field_session_app.main(
            ["--config", "does-not-exist.json"],
            output=buffer,
        )

        payload = json.loads(buffer.getvalue())
        self.assertEqual(2, exit_code)
        self.assertIs(False, payload["ok"])
        self.assertIn("error", payload)
        self.assertIn("prerequisites", payload["error"])


if __name__ == "__main__":
    unittest.main()
