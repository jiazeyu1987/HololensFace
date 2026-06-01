"""PC-side startup skeleton for markerless head registration.

This service stops before streaming until the real HoloLens 2 prerequisites pass.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
import time
from typing import Protocol


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_PATH = ROOT / "SharedContracts" / "contracts.py"
PREREQ_PATH = ROOT / "Verification" / "check_prereqs.py"
FIELD_SESSION_SOURCE_TOKEN = object()


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


contracts = _load_module("head_registration_contracts", CONTRACTS_PATH)
check_prereqs = _load_module("head_registration_check_prereqs", PREREQ_PATH)


class PrereqRunner(Protocol):
    def run(self) -> dict:
        ...


class DefaultPrereqRunner:
    def run(self) -> dict:
        return check_prereqs.run_checks(
            Path("apps/hololens2-head-registration/Verification/prereqs.local.json")
        )


@dataclass(frozen=True)
class ServiceStatus:
    state: str
    streaming: bool
    registration_result: object | None
    failure: object | None
    stream_plan: object | None = None
    stream_runtime: object | None = None


class StartupBlocked(RuntimeError):
    def __init__(self, failure: object) -> None:
        super().__init__(getattr(failure, "message", "Startup blocked"))
        self.failure = failure


class StreamConnectionBlocked(RuntimeError):
    def __init__(self, failure: object) -> None:
        super().__init__(getattr(failure, "message", "Stream connection blocked"))
        self.failure = failure


class RegistrationNotReady(RuntimeError):
    pass


class RegistrationService:
    def __init__(self, prereq_runner: PrereqRunner | None = None) -> None:
        self.prereq_runner = prereq_runner or DefaultPrereqRunner()
        self._field_session_source_token = FIELD_SESSION_SOURCE_TOKEN
        self.state = "Created"
        self._registration_result: object | None = None
        self._stream_session: object | None = None
        self._stream_plan: object | None = None
        self._stream_runtime: object | None = None

    def start(self) -> ServiceStatus:
        report = self.prereq_runner.run()
        if not report.get("ok"):
            missing = report.get("missing", [])
            missing_keys = [item.get("key", "unknown") for item in missing if isinstance(item, dict)]
            failure = contracts.FailureState(
                code="PREREQUISITES_MISSING",
                severity="Fault",
                message="Registration service prerequisites are missing",
                timestamp_ms=_timestamp_ms(),
                details={"missing_keys": missing_keys},
            )
            failure.validate()
            self.state = "Blocked"
            raise StartupBlocked(failure)

        self.state = "PrerequisitesReady"
        return ServiceStatus(
            state=self.state,
            streaming=False,
            registration_result=None,
            failure=None,
        )

    def connect_streams(self, stream_session: object) -> ServiceStatus:
        if self.state != "PrerequisitesReady":
            failure = _failure(
                code="STREAM_PREREQUISITES_NOT_READY",
                message="Registration service prerequisites must pass before stream connection",
                details={"state": self.state},
            )
            raise StreamConnectionBlocked(failure)
        try:
            plan = stream_session.configure()
            runtime = stream_session.start()
        except Exception as exc:
            failure = _failure(
                code="STREAM_CONNECTION_FAILED",
                message=f"Registration stream connection failed: {exc}",
                details={"state": self.state},
            )
            self.state = "StreamFault"
            raise StreamConnectionBlocked(failure) from exc

        self._stream_session = stream_session
        self._stream_plan = plan
        self._stream_runtime = runtime
        self.state = "Streaming"
        return ServiceStatus(
            state=self.state,
            streaming=True,
            registration_result=None,
            failure=None,
            stream_plan=plan,
            stream_runtime=runtime,
        )

    def stop_streams(self) -> ServiceStatus:
        if self.state != "Streaming" or self._stream_session is None:
            failure = _failure(
                code="STREAM_NOT_STARTED",
                message="Registration stream is not started",
                details={"state": self.state},
            )
            raise StreamConnectionBlocked(failure)
        try:
            runtime = self._stream_session.stop()
        except Exception as exc:
            failure = _failure(
                code="STREAM_STOP_FAILED",
                message=f"Registration stream stop failed: {exc}",
                details={"state": self.state},
            )
            self.state = "StreamFault"
            raise StreamConnectionBlocked(failure) from exc

        self._stream_session = None
        self._stream_runtime = runtime
        self.state = "PrerequisitesReady"
        return ServiceStatus(
            state=self.state,
            streaming=False,
            registration_result=None,
            failure=None,
            stream_plan=self._stream_plan,
            stream_runtime=runtime,
        )

    def current_registration(self) -> object:
        if self._registration_result is None:
            raise RegistrationNotReady("No registration result is available before a real HoloLens stream is connected")
        return self._registration_result

    @property
    def field_session_source_token(self) -> object:
        return self._field_session_source_token


def _failure(code: str, message: str, details: dict) -> object:
    failure = contracts.FailureState(
        code=code,
        severity="Fault",
        message=message,
        timestamp_ms=_timestamp_ms(),
        details=details,
    )
    failure.validate()
    return failure


def _timestamp_ms() -> int:
    return int(time.time() * 1000)
