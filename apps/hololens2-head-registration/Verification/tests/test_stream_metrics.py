from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


METRICS_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "stream_metrics.py"
SPEC = importlib.util.spec_from_file_location("stream_metrics", METRICS_PATH)
stream_metrics = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["stream_metrics"] = stream_metrics
SPEC.loader.exec_module(stream_metrics)


class StreamMetricsTests(unittest.TestCase):
    def test_metrics_report_records_frequency_latency_drop_rate_and_depth_mode(self) -> None:
        recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="ahat-depth")
        for index, timestamp_ms, received_ms in (
            (0, 1000, 1018),
            (1, 1033, 1054),
            (3, 1099, 1122),
            (4, 1132, 1156),
        ):
            recorder.add(
                stream_metrics.FrameTimingRecord(
                    frame_index=index,
                    capture_timestamp_ms=timestamp_ms,
                    received_timestamp_ms=received_ms,
                    depth_mode="AHAT",
                )
            )

        report = recorder.report()

        self.assertEqual("field-001", report["session_id"])
        self.assertEqual("ahat-depth", report["stream_id"])
        self.assertEqual("AHAT", report["depth_mode"])
        self.assertEqual(4, report["frame_count"])
        self.assertEqual(1, report["dropped_frame_count"])
        self.assertAlmostEqual(0.2, report["drop_rate"], places=6)
        self.assertAlmostEqual(22.7272727, report["fps"], places=6)
        self.assertEqual(24.0, report["latency_ms_p95"])

    def test_metrics_rejects_out_of_order_frames_and_depth_mode_changes(self) -> None:
        recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="ahat-depth")
        recorder.add(
            stream_metrics.FrameTimingRecord(
                frame_index=3,
                capture_timestamp_ms=1000,
                received_timestamp_ms=1010,
                depth_mode="AHAT",
            )
        )

        with self.assertRaisesRegex(stream_metrics.StreamMetricsError, "frame_index must increase"):
            recorder.add(
                stream_metrics.FrameTimingRecord(
                    frame_index=2,
                    capture_timestamp_ms=1033,
                    received_timestamp_ms=1040,
                    depth_mode="AHAT",
                )
            )

        with self.assertRaisesRegex(stream_metrics.StreamMetricsError, "depth_mode cannot change"):
            recorder.add(
                stream_metrics.FrameTimingRecord(
                    frame_index=4,
                    capture_timestamp_ms=1033,
                    received_timestamp_ms=1040,
                    depth_mode="LONG_THROW",
                )
            )

    def test_metrics_rejects_invalid_latency_and_depth_mode(self) -> None:
        with self.assertRaisesRegex(stream_metrics.StreamMetricsError, "received_timestamp_ms"):
            stream_metrics.FrameTimingRecord(
                frame_index=0,
                capture_timestamp_ms=1000,
                received_timestamp_ms=999,
                depth_mode="AHAT",
            ).validate()

        with self.assertRaisesRegex(stream_metrics.StreamMetricsError, "depth_mode"):
            stream_metrics.FrameTimingRecord(
                frame_index=0,
                capture_timestamp_ms=1000,
                received_timestamp_ms=1001,
                depth_mode="DEPTH",
            ).validate()

    def test_metrics_requires_at_least_two_frames_before_report(self) -> None:
        recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="ahat-depth")
        recorder.add(
            stream_metrics.FrameTimingRecord(
                frame_index=0,
                capture_timestamp_ms=1000,
                received_timestamp_ms=1001,
                depth_mode="AHAT",
            )
        )

        with self.assertRaisesRegex(stream_metrics.StreamMetricsError, "at least two frames"):
            recorder.report()

    def test_metrics_export_writes_json_report(self) -> None:
        recorder = stream_metrics.StreamMetricsRecorder(session_id="field-001", stream_id="ahat-depth")
        recorder.add(
            stream_metrics.FrameTimingRecord(0, 1000, 1010, "AHAT")
        )
        recorder.add(
            stream_metrics.FrameTimingRecord(1, 1033, 1043, "AHAT")
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "stream_metrics.json"
            report = recorder.write_json(output)
            stored = json.loads(output.read_text(encoding="utf-8"))

        self.assertEqual(report, stored)
        self.assertEqual("field-001", stored["session_id"])


if __name__ == "__main__":
    unittest.main()
