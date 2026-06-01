from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


SERVICE_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "service.py"
SPEC = importlib.util.spec_from_file_location("registration_service", SERVICE_PATH)
service = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["registration_service"] = service
SPEC.loader.exec_module(service)


class FakePrereqRunner:
    def __init__(self, report: dict) -> None:
        self.report = report

    def run(self) -> dict:
        return self.report


class FakeStreamSession:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.plan = {"ports": ["rgb", "depth", "pose"], "streaming": False}
        self.runtime = {"sink_ports": [3810, 3805, 3812], "streaming": True}

    def configure(self):
        self.calls.append("configure")
        return self.plan

    def start(self):
        self.calls.append("start")
        return self.runtime

    def stop(self):
        self.calls.append("stop")
        return {"streaming": False}


class FailingStreamSession(FakeStreamSession):
    def start(self):
        self.calls.append("start")
        raise RuntimeError("device refused stream")


class StopFailingStreamSession(FakeStreamSession):
    def stop(self):
        self.calls.append("stop")
        raise RuntimeError("device did not release stream")


class RegistrationServiceStartupTests(unittest.TestCase):
    def test_start_blocks_when_prerequisites_are_missing(self) -> None:
        runner = FakePrereqRunner(
            {
                "ok": False,
                "missing": [
                    {"key": "tool.unity", "message": "Unity required"},
                    {"key": "config.file", "message": "local config required"},
                ],
            }
        )
        app = service.RegistrationService(prereq_runner=runner)

        with self.assertRaises(service.StartupBlocked) as caught:
            app.start()

        failure = caught.exception.failure
        self.assertEqual("Fault", failure.severity)
        self.assertEqual("PREREQUISITES_MISSING", failure.code)
        self.assertIn("tool.unity", failure.details["missing_keys"])
        self.assertEqual("Blocked", app.state)

    def test_start_does_not_claim_streaming_when_prerequisites_pass(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        app = service.RegistrationService(prereq_runner=runner)

        status = app.start()

        self.assertEqual("PrerequisitesReady", status.state)
        self.assertFalse(status.streaming)
        self.assertIsNone(status.registration_result)

    def test_registered_result_cannot_be_emitted_before_streaming_pipeline(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        app = service.RegistrationService(prereq_runner=runner)
        app.start()

        with self.assertRaisesRegex(service.RegistrationNotReady, "real HoloLens stream"):
            app.current_registration()

    def test_connect_streams_requires_prerequisites_ready(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        app = service.RegistrationService(prereq_runner=runner)

        with self.assertRaises(service.StreamConnectionBlocked) as caught:
            app.connect_streams(FakeStreamSession())

        failure = caught.exception.failure
        self.assertEqual("STREAM_PREREQUISITES_NOT_READY", failure.code)
        self.assertEqual("Fault", failure.severity)
        self.assertEqual("Created", app.state)

    def test_connect_streams_starts_real_stream_boundary_without_registration_result(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        stream = FakeStreamSession()
        app = service.RegistrationService(prereq_runner=runner)
        app.start()

        status = app.connect_streams(stream)

        self.assertEqual("Streaming", status.state)
        self.assertTrue(status.streaming)
        self.assertIsNone(status.registration_result)
        self.assertEqual(["configure", "start"], stream.calls)
        self.assertEqual("Streaming", app.state)

        with self.assertRaisesRegex(service.RegistrationNotReady, "registration result"):
            app.current_registration()

    def test_connect_streams_reports_explicit_failure_when_stream_start_fails(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        stream = FailingStreamSession()
        app = service.RegistrationService(prereq_runner=runner)
        app.start()

        with self.assertRaises(service.StreamConnectionBlocked) as caught:
            app.connect_streams(stream)

        failure = caught.exception.failure
        self.assertEqual("STREAM_CONNECTION_FAILED", failure.code)
        self.assertEqual("Fault", failure.severity)
        self.assertIn("device refused stream", failure.message)
        self.assertEqual("StreamFault", app.state)

    def test_stop_streams_requires_started_stream_and_clears_streaming_state(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        stream = FakeStreamSession()
        app = service.RegistrationService(prereq_runner=runner)
        app.start()

        with self.assertRaises(service.StreamConnectionBlocked):
            app.stop_streams()

        app.connect_streams(stream)
        status = app.stop_streams()

        self.assertEqual("PrerequisitesReady", status.state)
        self.assertFalse(status.streaming)
        self.assertEqual(["configure", "start", "stop"], stream.calls)

    def test_stop_streams_reports_explicit_failure_when_stream_stop_fails(self) -> None:
        runner = FakePrereqRunner({"ok": True, "missing": []})
        stream = StopFailingStreamSession()
        app = service.RegistrationService(prereq_runner=runner)
        app.start()
        app.connect_streams(stream)

        with self.assertRaises(service.StreamConnectionBlocked) as caught:
            app.stop_streams()

        failure = caught.exception.failure
        self.assertEqual("STREAM_STOP_FAILED", failure.code)
        self.assertEqual("Fault", failure.severity)
        self.assertIn("device did not release stream", failure.message)
        self.assertEqual("StreamFault", app.state)
        self.assertEqual(["configure", "start", "stop"], stream.calls)


if __name__ == "__main__":
    unittest.main()
