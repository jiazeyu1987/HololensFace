from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


STREAM_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "hl2ss_stream.py"
METRICS_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "stream_metrics.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


hl2ss_stream = load_module("hl2ss_stream", STREAM_PATH)
stream_metrics = load_module("stream_metrics_for_hl2ss_test", METRICS_PATH)


class _RecordingProducer:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def configure_pv(self, *args) -> None:
        self.calls.append(("pv",) + args)

    def configure_rm_depth_ahat(self, *args) -> None:
        self.calls.append(("ahat",) + args)

    def configure_rm_depth_longthrow(self, *args) -> None:
        self.calls.append(("long_throw",) + args)

    def configure_si(self, *args) -> None:
        self.calls.append(("si",) + args)

    def initialize(self, *args) -> None:
        self.calls.append(("initialize",) + args)

    def start(self, *args) -> None:
        self.calls.append(("start",) + args)

    def stop(self, *args) -> None:
        self.calls.append(("stop",) + args)


VALID_POSE = [
    [1.0, 0.0, 0.0, 0.0],
    [0.0, 1.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, 0.0],
    [0.0, 0.0, 0.0, 1.0],
]


class _Packet:
    def __init__(self, timestamp: int, payload: object = b"frame", pose: object | None = VALID_POSE) -> None:
        self.timestamp = timestamp
        self.payload = payload
        self.pose = pose


class _RecordingSink:
    def __init__(self, response: int, port: int) -> None:
        self.response = response
        self.port = port
        self.detached = False
        self.frame = (response, _Packet(timestamp=12_340_000 + response * 10_000))

    def get_attach_response(self) -> int:
        return self.response

    def detach(self) -> None:
        self.detached = True

    def get_most_recent_frame(self):
        return self.frame


class _RecordingConsumer:
    def __init__(self) -> None:
        self.create_calls: list[tuple] = []
        self.sinks: list[_RecordingSink] = []

    def create_sink(self, *args) -> _RecordingSink:
        self.create_calls.append(args)
        sink = _RecordingSink(response=100 + len(self.sinks), port=args[1])
        self.sinks.append(sink)
        return sink


class _HL2SSConstants:
    class StreamPort:
        PERSONAL_VIDEO = 3810
        RM_DEPTH_AHAT = 3804
        RM_DEPTH_LONGTHROW = 3805
        SPATIAL_INPUT = 3812

    class ChunkSize:
        PERSONAL_VIDEO = 4096
        RM_DEPTH_AHAT = 4096
        RM_DEPTH_LONGTHROW = 4096
        SPATIAL_INPUT = 1024

    class StreamMode:
        MODE_1 = 1

    class VideoProfile:
        H265_MAIN = 3

    class PngFilterMode:
        Paeth = 5

    class Parameters_RM_DEPTH_AHAT:
        WIDTH = 512
        HEIGHT = 512
        FPS = 45

    class Parameters_RM_DEPTH_LONGTHROW:
        WIDTH = 320
        HEIGHT = 288
        FPS = 5


class _ProducerModule:
    def __init__(self, producer: _RecordingProducer) -> None:
        self.created = producer
        self.created_consumer = _RecordingConsumer()

    def producer(self) -> _RecordingProducer:
        return self.created

    def consumer(self) -> _RecordingConsumer:
        return self.created_consumer


class HL2SSStreamTests(unittest.TestCase):
    def write_viewer_root(self, root: Path, marker: str = "selected") -> None:
        viewer = root / "viewer"
        viewer.mkdir()
        (viewer / "hl2ss.py").write_text(
            f"SOURCE_MARKER = {marker!r}\n",
            encoding="utf-8",
        )
        (viewer / "hl2ss_mp.py").write_text(
            "import hl2ss\nSOURCE_MARKER = hl2ss.SOURCE_MARKER\n",
            encoding="utf-8",
        )

    def test_stream_config_requires_real_device_and_explicit_stream_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)

            with self.assertRaises(TypeError):
                hl2ss_stream.HoloLensStreamConfig(host="192.168.1.100", upstream_root=root)

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "host"):
                hl2ss_stream.HoloLensStreamConfig(
                    host="",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ).validate()

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "depth_mode"):
                hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="DEPTH",
                ).validate()

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "buffer_elements"):
                hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                    buffer_elements=True,
                ).validate()

    def test_stream_config_from_prereq_file_requires_explicit_depth_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {"ip": "192.168.1.100"},
                        "upstream": {"hl2ss_depth_registration_path": str(root)},
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "streams.depth_mode"):
                hl2ss_stream.stream_config_from_prereq_config(config_path)

    def test_stream_config_from_prereq_file_uses_explicit_stream_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            config_path = root / "prereqs.json"
            config_path.write_text(
                json.dumps(
                    {
                        "hololens": {"ip": "192.168.1.100"},
                        "upstream": {"hl2ss_depth_registration_path": str(root)},
                        "streams": {
                            "depth_mode": "AHAT",
                            "rgb_source": "PV",
                            "buffer_elements": 12,
                            "pv": {
                                "width": 896,
                                "height": 504,
                                "framerate": 15,
                                "bitrate": 1234567,
                            },
                            "ahat_bitrate": 7654321,
                            "decoded_format": "bgr24",
                        },
                    }
                ),
                encoding="utf-8",
            )

            config = hl2ss_stream.stream_config_from_prereq_config(config_path)

        self.assertEqual("192.168.1.100", config.host)
        self.assertEqual("AHAT", config.depth_mode)
        self.assertEqual("PV", config.rgb_source)
        self.assertEqual(12, config.buffer_elements)
        self.assertEqual(896, config.pv_width)
        self.assertEqual(504, config.pv_height)
        self.assertEqual(15, config.pv_framerate)
        self.assertEqual(1234567, config.pv_bitrate)
        self.assertEqual(7654321, config.ahat_bitrate)
        self.assertEqual("bgr24", config.decoded_format)

    def test_load_modules_rejects_missing_upstream_viewer(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "viewer"):
                hl2ss_stream.load_hl2ss_modules(Path(temp_dir))

    def test_load_modules_uses_selected_viewer_even_after_prior_hl2ss_import(self) -> None:
        with tempfile.TemporaryDirectory() as stale_dir, tempfile.TemporaryDirectory() as selected_dir:
            stale_root = Path(stale_dir)
            selected_root = Path(selected_dir)
            self.write_viewer_root(stale_root, marker="stale")
            self.write_viewer_root(selected_root, marker="selected")

            hl2ss_stream.load_hl2ss_modules(stale_root)
            modules = hl2ss_stream.load_hl2ss_modules(selected_root)

        self.assertEqual("selected", modules.hl2ss.SOURCE_MARKER)
        self.assertEqual("selected", modules.hl2ss_mp.SOURCE_MARKER)
        self.assertEqual(
            str((selected_root / "viewer" / "hl2ss.py").resolve()),
            str(Path(modules.hl2ss.__file__).resolve()),
        )

    def test_configure_pv_long_throw_and_spatial_input_without_frame_claims(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = _RecordingProducer()
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=_ProducerModule(producer),
            )
            config = hl2ss_stream.HoloLensStreamConfig(
                host="192.168.1.100",
                upstream_root=root,
                depth_mode="LONG_THROW",
            )

            plan = hl2ss_stream.HL2SSStreamSession(config=config, modules=modules).configure()

        self.assertFalse(plan.streaming)
        self.assertEqual(("RGB", "DEPTH", "POSE"), tuple(port.role for port in plan.ports))
        self.assertEqual(("pv", True, "192.168.1.100", 3810, 4096, 1, 1280, 720, 30, 3, 5000000, "bgr24"), producer.calls[0])
        self.assertEqual(("long_throw", True, "192.168.1.100", 3805, 4096, 1, 5), producer.calls[1])
        self.assertEqual(("si", "192.168.1.100", 3812, 1024), producer.calls[2])

    def test_configure_ahat_depth_uses_ahat_port_and_profile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = _RecordingProducer()
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=_ProducerModule(producer),
            )
            config = hl2ss_stream.HoloLensStreamConfig(
                host="192.168.1.100",
                upstream_root=root,
                depth_mode="AHAT",
            )

            plan = hl2ss_stream.HL2SSStreamSession(config=config, modules=modules).configure()

        depth_port = [port for port in plan.ports if port.role == "DEPTH"][0]
        self.assertEqual("RM_DEPTH_AHAT", depth_port.name)
        self.assertEqual(45, depth_port.expected_fps)
        self.assertEqual(("ahat", True, "192.168.1.100", 3804, 4096, 1, 3, 8000000), producer.calls[1])

    def test_start_requires_configure_then_initializes_ports_and_attaches_sinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = _RecordingProducer()
            producer_module = _ProducerModule(producer)
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=producer_module,
            )
            config = hl2ss_stream.HoloLensStreamConfig(
                host="192.168.1.100",
                upstream_root=root,
                depth_mode="LONG_THROW",
            )
            session = hl2ss_stream.HL2SSStreamSession(
                config=config,
                modules=modules,
                manager_factory=lambda: "manager",
            )

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "configure"):
                session.start()

            plan = session.configure()
            runtime = session.start()

            self.assertTrue(runtime.streaming)
            self.assertEqual(tuple(port.port for port in plan.ports), tuple(runtime.sink_ports))
            self.assertEqual({3810: 100, 3805: 101, 3812: 102}, runtime.attach_responses)
            self.assertEqual(
                [
                    ("initialize", 3810, 60),
                    ("start", 3810),
                    ("initialize", 3805, 60),
                    ("start", 3805),
                    ("initialize", 3812, 60),
                    ("start", 3812),
                ],
                producer.calls[3:],
            )
            self.assertEqual(3, len(producer_module.created_consumer.create_calls))

    def test_stop_detaches_sinks_and_stops_started_ports(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = _RecordingProducer()
            producer_module = _ProducerModule(producer)
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=producer_module,
            )
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=modules,
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()

            stopped = session.stop()

            self.assertFalse(stopped.streaming)
            self.assertTrue(all(sink.detached for sink in producer_module.created_consumer.sinks))
            self.assertEqual(
                [("stop", 3812), ("stop", 3805), ("stop", 3810)],
                producer.calls[-3:],
            )

    def test_start_failure_does_not_mark_streaming(self) -> None:
        class StartFailingProducer(_RecordingProducer):
            def start(self, *args) -> None:
                super().start(*args)
                raise RuntimeError("device refused stream")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = StartFailingProducer()
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=_ProducerModule(producer),
            )
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=modules,
                manager_factory=lambda: "manager",
            )
            session.configure()

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "start"):
                session.start()

            self.assertFalse(session.is_streaming)

    def test_start_failure_stops_already_started_ports(self) -> None:
        class SecondPortFailingProducer(_RecordingProducer):
            def start(self, *args) -> None:
                super().start(*args)
                if args[0] == 3805:
                    raise RuntimeError("device refused depth stream")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer = SecondPortFailingProducer()
            modules = hl2ss_stream.HL2SSModuleBundle(
                hl2ss=_HL2SSConstants,
                hl2ss_mp=_ProducerModule(producer),
            )
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=modules,
                manager_factory=lambda: "manager",
            )
            session.configure()

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "start"):
                session.start()

            self.assertFalse(session.is_streaming)
            self.assertEqual(
                [("stop", 3805), ("stop", 3810)],
                producer.calls[-2:],
            )

    def test_poll_most_recent_returns_valid_frame_packets_from_attached_sinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(
                    hl2ss=_HL2SSConstants,
                    hl2ss_mp=producer_module,
                ),
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()

            frames = session.poll_most_recent()

        self.assertEqual(("RGB", "DEPTH", "POSE"), tuple(frame.packet.frame_type for frame in frames))
        self.assertEqual(("RGB_CAMERA", "DEPTH_CAMERA", "W_HL"), tuple(frame.packet.source_frame for frame in frames))
        self.assertEqual((100, 101, 102), tuple(frame.frame_stamp for frame in frames))
        self.assertEqual((100, 101, 102), tuple(frame.packet.frame_index for frame in frames))
        self.assertEqual((1334, 1335, 1336), tuple(frame.packet.timestamp_ms for frame in frames))
        self.assertTrue(all(frame.raw_payload is not None for frame in frames))

    def test_poll_most_recent_requires_streaming_and_rejects_invalid_packets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(hl2ss=_HL2SSConstants, hl2ss_mp=producer_module),
                manager_factory=lambda: "manager",
            )
            session.configure()

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "started"):
                session.poll_most_recent()

            session.start()
            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=True))

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "timestamp"):
                session.poll_most_recent()

    def test_poll_most_recent_rejects_missing_sink_and_invalid_packet_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(hl2ss=_HL2SSConstants, hl2ss_mp=producer_module),
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()

            removed_sink = session._sinks.pop(3810)
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "sink"):
                session.poll_most_recent()
            session._sinks[3810] = removed_sink

            producer_module.created_consumer.sinks[0].frame = (True, _Packet(timestamp=12_340_000))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "frame_stamp"):
                session.poll_most_recent()

            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=12_340_000, payload=None))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "payload"):
                session.poll_most_recent()

            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=12_340_000, payload=b""))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "payload"):
                session.poll_most_recent()

            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=12_340_000, pose=None))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "pose"):
                session.poll_most_recent()

            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=12_340_000, pose="not a matrix"))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "pose"):
                session.poll_most_recent()

            invalid_pose = [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 0.0],
            ]
            producer_module.created_consumer.sinks[0].frame = (0, _Packet(timestamp=12_340_000, pose=invalid_pose))
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "pose"):
                session.poll_most_recent()

    def test_record_depth_timing_from_polled_frames_updates_stream_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(
                    hl2ss=_HL2SSConstants,
                    hl2ss_mp=producer_module,
                ),
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()
            recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="long-throw-depth")
            depth_sink = producer_module.created_consumer.sinks[1]

            depth_sink.frame = (101, _Packet(timestamp=10_000_000))
            first_record = session.record_depth_timing(recorder, received_timestamp_ms=1008)
            depth_sink.frame = (103, _Packet(timestamp=10_100_000))
            second_record = session.record_depth_timing(recorder, received_timestamp_ms=1020)
            report = recorder.report()

        self.assertEqual(101, first_record.frame_index)
        self.assertEqual(103, second_record.frame_index)
        self.assertEqual("LONG_THROW", report["depth_mode"])
        self.assertEqual(2, report["frame_count"])
        self.assertEqual(1, report["dropped_frame_count"])
        self.assertAlmostEqual(1 / 3, report["drop_rate"], places=6)
        self.assertEqual(10, report["latency_ms_max"])

    def test_record_depth_timing_rejects_missing_depth_frame_and_invalid_received_time(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(hl2ss=_HL2SSConstants, hl2ss_mp=producer_module),
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()
            recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="depth")
            frames = tuple(frame for frame in session.poll_most_recent() if frame.packet.frame_type != "DEPTH")

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "DEPTH"):
                hl2ss_stream.record_depth_frame_timing(
                    recorder,
                    frames,
                    depth_mode="LONG_THROW",
                    received_timestamp_ms=1008,
                )

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "received_timestamp_ms"):
                session.record_depth_timing(recorder, received_timestamp_ms=True)

            depth_frames = tuple(frame for frame in session.poll_most_recent() if frame.packet.frame_type == "DEPTH")
            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "DEPTH"):
                hl2ss_stream.record_depth_frame_timing(
                    recorder,
                    depth_frames + depth_frames,
                    depth_mode="LONG_THROW",
                    received_timestamp_ms=2000,
                )

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "depth_mode"):
                hl2ss_stream.record_depth_frame_timing(
                    recorder,
                    depth_frames,
                    depth_mode="SHORT_THROW",
                    received_timestamp_ms=2000,
                )

    def test_record_depth_timing_rejects_unpolled_frame_evidence_and_recorder_failures(self) -> None:
        class FrameLike:
            def __init__(self, packet) -> None:
                self.packet = packet

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.write_viewer_root(root)
            producer_module = _ProducerModule(_RecordingProducer())
            session = hl2ss_stream.HL2SSStreamSession(
                config=hl2ss_stream.HoloLensStreamConfig(
                    host="192.168.1.100",
                    upstream_root=root,
                    depth_mode="LONG_THROW",
                ),
                modules=hl2ss_stream.HL2SSModuleBundle(hl2ss=_HL2SSConstants, hl2ss_mp=producer_module),
                manager_factory=lambda: "manager",
            )
            session.configure()
            session.start()
            depth_frame = tuple(frame for frame in session.poll_most_recent() if frame.packet.frame_type == "DEPTH")[0]
            recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="depth")

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "HL2SSFrameRecord"):
                hl2ss_stream.record_depth_frame_timing(
                    recorder,
                    [FrameLike(depth_frame.packet)],
                    depth_mode="LONG_THROW",
                    received_timestamp_ms=2000,
                )

            with self.assertRaisesRegex(hl2ss_stream.HL2SSStreamError, "stream timing record"):
                hl2ss_stream.record_depth_frame_timing(
                    recorder,
                    [depth_frame],
                    depth_mode="LONG_THROW",
                    received_timestamp_ms=1,
                )


if __name__ == "__main__":
    unittest.main()
