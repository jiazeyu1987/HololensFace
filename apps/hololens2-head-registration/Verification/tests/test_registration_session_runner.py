from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = ROOT / "RegistrationService" / "session_runner.py"
PIPELINE_TEST_PATH = Path(__file__).resolve().with_name("test_registration_pipeline.py")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


session_runner = load_module("registration_session_runner", RUNNER_PATH)
pipeline_helpers = load_module("session_runner_pipeline_helpers", PIPELINE_TEST_PATH)


class PassingPrereqRunner:
    def run(self) -> dict:
        return {"ok": True, "missing": []}


class StreamConfig:
    depth_mode = "AHAT"


class StreamSession:
    def __init__(self, frames: tuple[object, ...]) -> None:
        self.config = StreamConfig()
        self.frames = frames
        self.calls: list[str] = []

    def configure(self) -> dict:
        self.calls.append("configure")
        return {"streaming": False}

    def start(self) -> dict:
        self.calls.append("start")
        return {"streaming": True}

    def poll_most_recent(self) -> tuple[object, ...]:
        self.calls.append("poll")
        return self.frames

    def stop(self) -> dict:
        self.calls.append("stop")
        return {"streaming": False}


class StopFailingStreamSession(StreamSession):
    def stop(self) -> dict:
        self.calls.append("stop")
        raise RuntimeError("device stream did not close")


class FrameInputBuilder:
    def __init__(self, pipeline_input: object) -> None:
        self.pipeline_input = pipeline_input
        self.frames_seen: tuple[object, ...] | None = None

    def build(self, frames: tuple[object, ...]) -> object:
        self.frames_seen = frames
        return self.pipeline_input


class FailingFrameInputBuilder:
    def build(self, frames: tuple[object, ...]) -> object:
        raise RuntimeError("RGB/depth frame conversion failed")


class SequenceFrameInputBuilder:
    def __init__(self, pipeline_inputs: list[object]) -> None:
        self.pipeline_inputs = pipeline_inputs
        self.frames_seen: list[tuple[object, ...]] = []

    def build(self, frames: tuple[object, ...]) -> object:
        self.frames_seen.append(frames)
        if not self.pipeline_inputs:
            raise RuntimeError("RGB/depth frame conversion failed on sequence frame")
        next_input = self.pipeline_inputs.pop(0)
        if isinstance(next_input, Exception):
            raise next_input
        return next_input


class DisplayMappingProvider:
    def __init__(self, matrix: list[list[float]] | None = None) -> None:
        self.matrix = matrix or [
            [1.0, 0.0, 0.0, 1.0],
            [0.0, 1.0, 0.0, 2.0],
            [0.0, 0.0, 1.0, 3.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
        self.frames_seen: tuple[object, ...] | None = None

    def current_w_pc_to_w_hl_matrix4x4(self, frames: tuple[object, ...]) -> list[list[float]]:
        self.frames_seen = frames
        return self.matrix


class FieldFrameInputBuilder(FrameInputBuilder):
    field_session_source_token = session_runner.field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN


class FieldDisplayMappingProvider(DisplayMappingProvider):
    field_session_source_token = session_runner.field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN


class FieldLandmarkProvider:
    field_session_source_token = session_runner.field_session_inputs.FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN

    def detect_markerless_landmarks(self, frame_bgr: object, rgb_frame: object) -> object:
        return session_runner.field_session_inputs.MarkerlessLandmarkEvidence(
            model_points_m=pipeline_helpers.pnp_helpers.model_points(),
            image_points_px=pipeline_helpers.pnp_helpers.image_points(),
            marker_points_used=False,
        )


class SpatialInputModule:
    def unpack_si(self, payload: object) -> object:
        return SpatialInput()


class FieldModuleBundle:
    def __init__(self, hl2ss_module: object) -> None:
        self.hl2ss = hl2ss_module
        self.hl2ss_mp = object()


class SpatialInput:
    def is_valid_head_pose(self) -> bool:
        return True

    def get_head_pose(self) -> object:
        return HeadPose()


class HeadPose:
    position = [0.0, 0.0, 0.0]
    forward = [0.0, 0.0, -1.0]
    up = [0.0, 1.0, 0.0]


class UnitySender:
    def __init__(self) -> None:
        self.sent: list[tuple[object, int, int]] = []

    def send(self, result: object, *, sequence_id: int, sent_timestamp_ms: int) -> int:
        result.validate()
        self.sent.append((result, sequence_id, sent_timestamp_ms))
        return 512


class EvidenceWriter:
    def __init__(self) -> None:
        self.initial_poses: list[object] = []
        self.registration_results: list[object] = []
        self.latencies: list[tuple[float, float]] = []
        self.failures: list[object] = []

    def append_initial_pose(self, pose: object) -> None:
        self.initial_poses.append(pose)

    def append_registration_result(self, result: object) -> None:
        self.registration_results.append(result)

    def append_latency(self, timestamp_ms: float, capture_to_result_ms: float) -> None:
        self.latencies.append((timestamp_ms, capture_to_result_ms))

    def append_failure(self, failure: object) -> None:
        self.failures.append(failure)


class DepthMetricsRecorder:
    def __init__(self) -> None:
        self.records: list[object] = []

    def add(self, record: object) -> None:
        self.records.append(record)


class Clock:
    def __init__(self, values: list[int]) -> None:
        self.values = values

    def __call__(self) -> int:
        if not self.values:
            raise AssertionError("clock exhausted")
        return self.values.pop(0)


def hl2ss_frames() -> tuple[object, ...]:
    contracts = session_runner.hl2ss_stream.contracts
    hl2ss_stream = session_runner.hl2ss_stream
    return (
        hl2ss_stream.HL2SSFrameRecord(
            port=3810,
            role="RGB",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="PERSONAL_VIDEO",
                frame_type="RGB",
                frame_index=10,
                timestamp_ms=1000,
                source_frame="RGB_CAMERA",
            ),
            raw_timestamp=10_000_000,
            raw_payload=b"rgb",
            raw_pose=[
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
        ),
        hl2ss_stream.HL2SSFrameRecord(
            port=3804,
            role="DEPTH",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="RM_DEPTH_AHAT",
                frame_type="DEPTH",
                frame_index=10,
                timestamp_ms=1002,
                source_frame="DEPTH_CAMERA",
            ),
            raw_timestamp=10_020_000,
            raw_payload=b"depth",
            raw_pose=[
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
        ),
        hl2ss_stream.HL2SSFrameRecord(
            port=3812,
            role="POSE",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="SPATIAL_INPUT",
                frame_type="POSE",
                frame_index=10,
                timestamp_ms=1004,
                source_frame="W_HL",
            ),
            raw_timestamp=10_040_000,
            raw_payload=b"pose",
            raw_pose=None,
        ),
    )


def field_hl2ss_frames() -> tuple[object, ...]:
    frames = hl2ss_frames()
    rgb = np.zeros((80, 80, 3), dtype=np.uint8)
    depth = DepthPayload([[1.0 for _ in range(80)] for _ in range(80)])
    return (
        replace_frame_payload(frames[0], rgb),
        replace_frame_payload(frames[1], depth),
        replace_frame_payload(frames[2], b"pose"),
    )


class DepthPayload:
    def __init__(self, depth: object) -> None:
        self.depth = depth


def replace_frame_payload(frame: object, payload: object) -> object:
    return session_runner.hl2ss_stream.HL2SSFrameRecord(
        port=frame.port,
        role=frame.role,
        frame_stamp=frame.frame_stamp,
        packet=frame.packet,
        raw_timestamp=frame.raw_timestamp,
        raw_payload=payload,
        raw_pose=frame.raw_pose,
    )


class RegistrationSessionRunnerTests(unittest.TestCase):
    def test_runner_polls_one_frame_runs_pipeline_sends_unity_and_writes_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frames = hl2ss_frames()
            stream = StreamSession(frames)
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            builder = FrameInputBuilder(pipeline_helpers.valid_input(root))
            mapping = DisplayMappingProvider()
            depth_metrics = DepthMetricsRecorder()

            result = session_runner.run_single_frame_registration_session(
                service_app=service,
                stream_session=stream,
                frame_input_builder=builder,
                display_mapping_provider=mapping,
                unity_sender=sender,
                evidence_writer=writer,
                depth_metrics_recorder=depth_metrics,
                sequence_id=7,
                evidence_mode="UnitBoundary",
                clock_ms=Clock([1000, 1010, 1095, 1100]),
            )

        self.assertEqual("RegisteredFrameSent", result.status)
        self.assertEqual("UnitBoundary", result.evidence_mode)
        self.assertEqual(["configure", "start", "poll", "stop"], stream.calls)
        self.assertEqual(frames, builder.frames_seen)
        self.assertEqual(frames, mapping.frames_seen)
        self.assertEqual(1, len(writer.initial_poses))
        self.assertEqual("PnP", writer.initial_poses[0].mode)
        self.assertEqual("Registered", writer.registration_results[0].status)
        self.assertEqual((1095.0, 95.0), writer.latencies[0])
        self.assertEqual(1, len(depth_metrics.records))
        self.assertEqual(1, len(sender.sent))
        display_result, sequence_id, sent_timestamp_ms = sender.sent[0]
        self.assertEqual(7, sequence_id)
        self.assertEqual(1100, sent_timestamp_ms)
        self.assertEqual("W_HL", display_result.transform.target_frame)
        self.assertEqual(512, result.unity_bytes_sent)
        self.assertEqual("PrerequisitesReady", service.state)

    def test_runner_rejects_missing_boundaries_before_stream_start(self) -> None:
        stream = StreamSession(hl2ss_frames())
        service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())

        with self.assertRaisesRegex(session_runner.RegistrationSessionError, "unity_sender"):
            session_runner.run_single_frame_registration_session(
                service_app=service,
                stream_session=stream,
                frame_input_builder=FrameInputBuilder(object()),
                display_mapping_provider=DisplayMappingProvider(),
                unity_sender=None,
                evidence_writer=EvidenceWriter(),
                depth_metrics_recorder=DepthMetricsRecorder(),
                sequence_id=1,
                evidence_mode="UnitBoundary",
                clock_ms=Clock([1000]),
            )

        self.assertEqual([], stream.calls)
        self.assertEqual("Created", service.state)

    def test_runner_field_session_rejects_unit_boundaries_before_stream_start(self) -> None:
        stream = StreamSession(hl2ss_frames())
        service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())

        with self.assertRaisesRegex(session_runner.RegistrationSessionError, "FieldSession"):
            session_runner.run_single_frame_registration_session(
                service_app=service,
                stream_session=stream,
                frame_input_builder=FrameInputBuilder(object()),
                display_mapping_provider=DisplayMappingProvider(),
                unity_sender=UnitySender(),
                evidence_writer=EvidenceWriter(),
                depth_metrics_recorder=DepthMetricsRecorder(),
                sequence_id=1,
                evidence_mode="FieldSession",
                clock_ms=Clock([1000]),
            )

        self.assertEqual([], stream.calls)
        self.assertEqual("Created", service.state)

    def test_runner_field_session_builder_accepts_frames_from_runner_stream_module(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                _service_app,
                _stream,
                _unity_sender,
                _evidence_writer,
                frame_input_builder,
                display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))

            pipeline_input = frame_input_builder.build(field_hl2ss_frames())
            mapping = display_mapping_provider.current_w_pc_to_w_hl_matrix4x4(field_hl2ss_frames())

        self.assertEqual(1000, pipeline_input.timestamp_ms)
        self.assertEqual("m", pipeline_input.depth_unit)
        self.assertEqual([1.0, 0.0, 0.0, 1.0], mapping[0])

    def test_runner_field_session_rejects_missing_frame_builder_field_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                frame_input_builder,
                display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "frame input builder"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=FrameInputBuilder(object()),
                    display_mapping_provider=display_mapping_provider,
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_field_session_rejects_token_bearing_non_production_builder(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                _frame_input_builder,
                display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "HoloLensFrameInputBuilder"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=FieldFrameInputBuilder(object()),
                    display_mapping_provider=display_mapping_provider,
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_field_session_rejects_missing_display_mapping_field_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                frame_input_builder,
                _display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "display mapping"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=frame_input_builder,
                    display_mapping_provider=DisplayMappingProvider(),
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_field_session_rejects_token_bearing_non_production_display_provider(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                frame_input_builder,
                _display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "HoloLensDisplayMappingProvider"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=frame_input_builder,
                    display_mapping_provider=FieldDisplayMappingProvider(),
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_field_session_rejects_wrapped_unit_open3d_boundary_before_stream_start(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                frame_input_builder,
                display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))
            display_module = SpatialInputModule()
            stream.modules = FieldModuleBundle(display_module)
            display_mapping_provider.spatial_input_module = display_module

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "Open3D boundary"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=frame_input_builder,
                    display_mapping_provider=display_mapping_provider,
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_field_session_rejects_wrapped_unit_spatial_input_before_stream_start(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            (
                service_app,
                stream,
                unity_sender,
                evidence_writer,
                frame_input_builder,
                display_mapping_provider,
            ) = field_boundaries(Path(temp_dir))
            stream.modules = FieldModuleBundle(SpatialInputModule())

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "Spatial Input module"):
                session_runner.run_single_frame_registration_session(
                    service_app=service_app,
                    stream_session=stream,
                    frame_input_builder=frame_input_builder,
                    display_mapping_provider=display_mapping_provider,
                    unity_sender=unity_sender,
                    evidence_writer=evidence_writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=1,
                    evidence_mode="FieldSession",
                    clock_ms=Clock([1000]),
                )

        self.assertFalse(stream.is_streaming)

    def test_runner_records_failure_and_stops_stream_when_pipeline_input_fails(self) -> None:
        frames = hl2ss_frames()
        stream = StreamSession(frames)
        service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
        writer = EvidenceWriter()
        sender = UnitySender()

        with self.assertRaisesRegex(session_runner.RegistrationSessionError, "frame conversion"):
            session_runner.run_single_frame_registration_session(
                service_app=service,
                stream_session=stream,
                frame_input_builder=FailingFrameInputBuilder(),
                display_mapping_provider=DisplayMappingProvider(),
                unity_sender=sender,
                evidence_writer=writer,
                depth_metrics_recorder=DepthMetricsRecorder(),
                sequence_id=2,
                evidence_mode="UnitBoundary",
                clock_ms=Clock([1000, 1010, 1015]),
            )

        self.assertEqual(["configure", "start", "poll", "stop"], stream.calls)
        self.assertEqual(1, len(sender.sent))
        fault_result, sequence_id, sent_timestamp_ms = sender.sent[0]
        self.assertEqual("Fault", fault_result.status)
        self.assertIsNone(fault_result.transform)
        self.assertEqual(2, sequence_id)
        self.assertEqual(1015, sent_timestamp_ms)
        self.assertEqual("SESSION_RUN_FAILED", writer.failures[0].code)
        self.assertEqual("Fault", writer.failures[0].severity)
        self.assertEqual("PrerequisitesReady", service.state)

    def test_runner_records_fault_and_stops_stream_when_pipeline_quality_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            stream = StreamSession(hl2ss_frames())
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            low_quality_input = pipeline_helpers.valid_input(
                root,
                open3d_module=pipeline_helpers.open3d_helpers.Open3dModuleDouble(fitness=0.40),
            )

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "ICP"):
                session_runner.run_single_frame_registration_session(
                    service_app=service,
                    stream_session=stream,
                    frame_input_builder=FrameInputBuilder(low_quality_input),
                    display_mapping_provider=DisplayMappingProvider(),
                    unity_sender=sender,
                    evidence_writer=writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=6,
                    evidence_mode="UnitBoundary",
                    clock_ms=Clock([1000, 1010, 1030]),
                )

        self.assertEqual(["configure", "start", "poll", "stop"], stream.calls)
        self.assertEqual([], writer.registration_results)
        self.assertEqual("SESSION_RUN_FAILED", writer.failures[0].code)
        self.assertEqual(1, len(sender.sent))
        self.assertEqual("Fault", sender.sent[0][0].status)

    def test_runner_records_failure_when_unity_display_mapping_is_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frames = hl2ss_frames()
            stream = StreamSession(frames)
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            bad_mapping = [
                [True, 0.0, 0.0, 1.0],
                [0.0, 1.0, 0.0, 2.0],
                [0.0, 0.0, 1.0, 3.0],
                [0.0, 0.0, 0.0, 1.0],
            ]

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "Unity display"):
                session_runner.run_single_frame_registration_session(
                    service_app=service,
                    stream_session=stream,
                    frame_input_builder=FrameInputBuilder(pipeline_helpers.valid_input(root)),
                    display_mapping_provider=DisplayMappingProvider(bad_mapping),
                    unity_sender=sender,
                    evidence_writer=writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=3,
                    evidence_mode="UnitBoundary",
                    clock_ms=Clock([1000, 1010, 1095, 1100]),
                )

        self.assertEqual(1, len(sender.sent))
        self.assertEqual("Fault", sender.sent[0][0].status)
        self.assertEqual("SESSION_RUN_FAILED", writer.failures[0].code)
        self.assertEqual(["configure", "start", "poll", "stop"], stream.calls)

    def test_runner_records_failure_when_stream_stop_fails_after_unity_send(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            stream = StopFailingStreamSession(hl2ss_frames())
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "stream stop failed"):
                session_runner.run_single_frame_registration_session(
                    service_app=service,
                    stream_session=stream,
                    frame_input_builder=FrameInputBuilder(pipeline_helpers.valid_input(root)),
                    display_mapping_provider=DisplayMappingProvider(),
                    unity_sender=sender,
                    evidence_writer=writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    sequence_id=4,
                    evidence_mode="UnitBoundary",
                    clock_ms=Clock([1000, 1010, 1095, 1100, 1110]),
                )

        self.assertEqual(2, len(sender.sent))
        self.assertEqual("Registered", sender.sent[0][0].status)
        self.assertEqual("Fault", sender.sent[1][0].status)
        self.assertEqual(5, sender.sent[1][1])
        self.assertEqual("SESSION_RUN_FAILED", writer.failures[0].code)
        self.assertIn("stream stop failed", writer.failures[0].message)
        self.assertEqual(["configure", "start", "poll", "stop"], stream.calls)

    def test_sequence_runner_keeps_stream_connected_across_multiple_frames(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frames = hl2ss_frames()
            stream = StreamSession(frames)
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            builder = FrameInputBuilder(pipeline_helpers.valid_input(root))
            mapping = DisplayMappingProvider()
            depth_metrics = DepthMetricsRecorder()

            result = session_runner.run_registration_frame_sequence(
                service_app=service,
                stream_session=stream,
                frame_input_builder=builder,
                display_mapping_provider=mapping,
                unity_sender=sender,
                evidence_writer=writer,
                depth_metrics_recorder=depth_metrics,
                start_sequence_id=20,
                frame_count=2,
                evidence_mode="UnitBoundary",
                clock_ms=Clock([1000, 1010, 1095, 1100, 1200, 1210, 1290, 1300]),
            )

        self.assertEqual("FrameSequenceSent", result.status)
        self.assertEqual("UnitBoundary", result.evidence_mode)
        self.assertEqual(20, result.start_sequence_id)
        self.assertEqual(2, result.completed_frame_count)
        self.assertEqual(["configure", "start", "poll", "poll", "stop"], stream.calls)
        self.assertEqual(2, len(result.frame_results))
        self.assertEqual([20, 21], [item.sequence_id for item in result.frame_results])
        self.assertEqual([512, 512], [item.unity_bytes_sent for item in result.frame_results])
        self.assertEqual([95.0, 90.0], [item.latency_ms for item in result.frame_results])
        self.assertEqual(["PnP", "PnP"], [pose.mode for pose in writer.initial_poses])
        self.assertEqual(2, len(writer.registration_results))
        self.assertEqual(2, len(writer.latencies))
        self.assertEqual(2, len(depth_metrics.records))
        self.assertEqual(2, len(sender.sent))
        self.assertEqual("PrerequisitesReady", service.state)

    def test_sequence_runner_rejects_zero_frame_count_before_stream_start(self) -> None:
        stream = StreamSession(hl2ss_frames())
        service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())

        with self.assertRaisesRegex(session_runner.RegistrationSessionError, "frame_count"):
            session_runner.run_registration_frame_sequence(
                service_app=service,
                stream_session=stream,
                frame_input_builder=FrameInputBuilder(object()),
                display_mapping_provider=DisplayMappingProvider(),
                unity_sender=UnitySender(),
                evidence_writer=EvidenceWriter(),
                depth_metrics_recorder=DepthMetricsRecorder(),
                start_sequence_id=1,
                frame_count=0,
                evidence_mode="UnitBoundary",
                clock_ms=Clock([1000]),
            )

        self.assertEqual([], stream.calls)
        self.assertEqual("Created", service.state)

    def test_sequence_runner_records_frame_sequence_fault_when_later_frame_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frames = hl2ss_frames()
            stream = StreamSession(frames)
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            builder = SequenceFrameInputBuilder(
                [
                    pipeline_helpers.valid_input(root),
                    RuntimeError("RGB/depth frame conversion failed on sequence frame"),
                ]
            )

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "sequence frame"):
                session_runner.run_registration_frame_sequence(
                    service_app=service,
                    stream_session=stream,
                    frame_input_builder=builder,
                    display_mapping_provider=DisplayMappingProvider(),
                    unity_sender=sender,
                    evidence_writer=writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    start_sequence_id=30,
                    frame_count=2,
                    evidence_mode="UnitBoundary",
                    clock_ms=Clock([1000, 1010, 1095, 1100, 1200, 1210, 1215]),
                )

        self.assertEqual(["configure", "start", "poll", "poll", "stop"], stream.calls)
        self.assertEqual(2, len(builder.frames_seen))
        self.assertEqual(1, len(writer.registration_results))
        self.assertEqual(1, len(writer.latencies))
        self.assertEqual(2, len(sender.sent))
        self.assertEqual("Registered", sender.sent[0][0].status)
        self.assertEqual(30, sender.sent[0][1])
        self.assertEqual("Fault", sender.sent[1][0].status)
        self.assertEqual(31, sender.sent[1][1])
        self.assertEqual("SESSION_RUN_FAILED", writer.failures[0].code)
        self.assertEqual("frame_sequence", writer.failures[0].details["runner"])

    def test_sequence_runner_uses_next_sequence_id_when_frame_and_stop_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            stream = StopFailingStreamSession(hl2ss_frames())
            service = session_runner.service.RegistrationService(prereq_runner=PassingPrereqRunner())
            writer = EvidenceWriter()
            sender = UnitySender()
            builder = SequenceFrameInputBuilder(
                [
                    pipeline_helpers.valid_input(root),
                    RuntimeError("RGB/depth frame conversion failed on sequence frame"),
                ]
            )

            with self.assertRaisesRegex(session_runner.RegistrationSessionError, "stream stop failed"):
                session_runner.run_registration_frame_sequence(
                    service_app=service,
                    stream_session=stream,
                    frame_input_builder=builder,
                    display_mapping_provider=DisplayMappingProvider(),
                    unity_sender=sender,
                    evidence_writer=writer,
                    depth_metrics_recorder=DepthMetricsRecorder(),
                    start_sequence_id=30,
                    frame_count=2,
                    evidence_mode="UnitBoundary",
                    clock_ms=Clock([1000, 1010, 1095, 1100, 1200, 1210, 1215, 1220]),
                )

        self.assertEqual(["configure", "start", "poll", "poll", "stop"], stream.calls)
        self.assertEqual(["Registered", "Fault", "Fault"], [item[0].status for item in sender.sent])
        self.assertEqual([30, 31, 32], [item[1] for item in sender.sent])
        self.assertEqual(["frame_sequence", "frame_sequence"], [failure.details["runner"] for failure in writer.failures])


def field_boundaries(root: Path) -> tuple[object, object, object, object, object, object]:
    upstream_root = root / "upstream"
    config = session_runner.hl2ss_stream.HoloLensStreamConfig(
        host="127.0.0.1",
        upstream_root=upstream_root,
        depth_mode="AHAT",
    )
    stream = session_runner.hl2ss_stream.HL2SSStreamSession(config=config)
    service_app = session_runner.service.RegistrationService()
    unity_sender = session_runner.unity_display_adapter.unity_transport.UnityTcpSender(
        session_runner.unity_display_adapter.unity_transport.UnityConnectionConfig(
            host="127.0.0.1",
            port=1,
            connect_timeout_s=0.1,
        )
    )
    recording_manifest = root / "recording_manifest.json"
    recording_manifest.write_text("{}", encoding="utf-8")
    evidence_writer = session_runner.session_evidence.SessionEvidenceWriter.start(
        session_dir=root,
        session_id="field-gate",
        started_at="2026-06-01T06:50:00+08:00",
        recording_manifest=recording_manifest,
    )
    asset, metadata = pipeline_helpers.write_model_asset(root)
    frame_input_builder = session_runner.field_session_inputs.HoloLensFrameInputBuilder(
        session_runner.field_session_inputs.HoloLensFrameInputBuilderConfig(
            depth_intrinsics=session_runner.field_session_inputs.point_cloud.CameraIntrinsics(
                width=80,
                height=80,
                fx=40.0,
                fy=40.0,
                cx=39.5,
                cy=39.5,
            ),
            depth_scale_to_m=1.0,
            detector_net=pipeline_helpers.detector_helpers.FakeDnnNet(
                pipeline_helpers.detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75))
            ),
            detector_config=pipeline_helpers.detector_config(),
            head_model_asset_path=asset,
            head_model_metadata_path=metadata,
            landmark_provider=FieldLandmarkProvider(),
            camera_matrix=pipeline_helpers.pnp_helpers.camera_matrix(),
            distortion_coefficients=[0.0, 0.0, 0.0, 0.0, 0.0],
            marker_points_used=False,
            transform_age_ms=120,
            consecutive_pass_frames=3,
            min_depth_points=1500,
            min_model_vertices=1500,
            max_correspondence_distance_m=0.05,
            max_iteration=40,
            open3d_module=pipeline_helpers.open3d_helpers.Open3dModuleDouble(),
        )
    )
    display_mapping_provider = session_runner.field_session_inputs.HoloLensDisplayMappingProvider(
        w_pc_to_w_hl_matrix4x4=[
            [1.0, 0.0, 0.0, 1.0],
            [0.0, 1.0, 0.0, 2.0],
            [0.0, 0.0, 1.0, 3.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        spatial_input_module=SpatialInputModule(),
    )
    return (
        service_app,
        stream,
        unity_sender,
        evidence_writer,
        frame_input_builder,
        display_mapping_provider,
    )


if __name__ == "__main__":
    unittest.main()
