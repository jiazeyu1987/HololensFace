"""Frame timing metrics for real HoloLens 2 stream evidence."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


ALLOWED_DEPTH_MODES = {"AHAT", "LONG_THROW"}


class StreamMetricsError(ValueError):
    """Raised when stream timing evidence is incomplete or invalid."""


@dataclass(frozen=True)
class FrameTimingRecord:
    frame_index: int
    capture_timestamp_ms: int
    received_timestamp_ms: int
    depth_mode: str

    def validate(self) -> None:
        _require_non_negative_integer(self.frame_index, "frame_index")
        _require_non_negative_integer(self.capture_timestamp_ms, "capture_timestamp_ms")
        _require_non_negative_integer(self.received_timestamp_ms, "received_timestamp_ms")
        if self.received_timestamp_ms < self.capture_timestamp_ms:
            raise StreamMetricsError("received_timestamp_ms must be greater than or equal to capture_timestamp_ms")
        if self.depth_mode not in ALLOWED_DEPTH_MODES:
            raise StreamMetricsError("depth_mode must be AHAT or LONG_THROW")

    @property
    def latency_ms(self) -> int:
        self.validate()
        return self.received_timestamp_ms - self.capture_timestamp_ms


class StreamMetricsRecorder:
    def __init__(self, *, session_id: str, stream_id: str) -> None:
        if not session_id:
            raise StreamMetricsError("session_id is required")
        if not stream_id:
            raise StreamMetricsError("stream_id is required")
        self.session_id = session_id
        self.stream_id = stream_id
        self._records: list[FrameTimingRecord] = []
        self._depth_mode: str | None = None

    def add(self, record: FrameTimingRecord) -> None:
        record.validate()
        if self._records and record.frame_index <= self._records[-1].frame_index:
            raise StreamMetricsError("frame_index must increase")
        if self._records and record.capture_timestamp_ms <= self._records[-1].capture_timestamp_ms:
            raise StreamMetricsError("capture_timestamp_ms must increase")
        if self._depth_mode is None:
            self._depth_mode = record.depth_mode
        elif record.depth_mode != self._depth_mode:
            raise StreamMetricsError("depth_mode cannot change within one stream metrics report")
        self._records.append(record)

    def report(self) -> dict[str, Any]:
        if len(self._records) < 2:
            raise StreamMetricsError("at least two frames are required for stream metrics")
        first = self._records[0]
        last = self._records[-1]
        elapsed_ms = last.capture_timestamp_ms - first.capture_timestamp_ms
        if elapsed_ms <= 0:
            raise StreamMetricsError("capture timestamp span must be positive")
        expected_frames = last.frame_index - first.frame_index + 1
        dropped = expected_frames - len(self._records)
        if dropped < 0:
            raise StreamMetricsError("dropped frame count cannot be negative")
        latencies = [record.latency_ms for record in self._records]
        return {
            "session_id": self.session_id,
            "stream_id": self.stream_id,
            "depth_mode": self._depth_mode,
            "frame_count": len(self._records),
            "first_frame_index": first.frame_index,
            "last_frame_index": last.frame_index,
            "duration_ms": elapsed_ms,
            "fps": (len(self._records) - 1) * 1000.0 / elapsed_ms,
            "dropped_frame_count": dropped,
            "drop_rate": dropped / expected_frames,
            "latency_ms_min": min(latencies),
            "latency_ms_max": max(latencies),
            "latency_ms_avg": sum(latencies) / len(latencies),
            "latency_ms_p95": _percentile_nearest_rank(latencies, 95),
        }

    def write_json(self, output_path: Path) -> dict[str, Any]:
        if not output_path.parent.is_dir():
            raise StreamMetricsError(f"output directory is missing: {output_path.parent}")
        report = self.report()
        output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report


def _percentile_nearest_rank(values: list[int], percentile: int) -> float:
    if not values:
        raise StreamMetricsError("percentile requires values")
    if percentile < 1 or percentile > 100:
        raise StreamMetricsError("percentile must be in range 1..100")
    ordered = sorted(values)
    rank = math.ceil(percentile / 100.0 * len(ordered))
    return float(ordered[rank - 1])


def _require_non_negative_integer(value: object, name: str) -> None:
    if not isinstance(value, int):
        raise StreamMetricsError(f"{name} must be an integer")
    if value < 0:
        raise StreamMetricsError(f"{name} must be non-negative")
