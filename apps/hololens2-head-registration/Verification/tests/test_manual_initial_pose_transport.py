from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import socket
import sys
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TRANSPORT_PATH = ROOT / "RegistrationService" / "manual_initial_pose_transport.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


manual_transport = load_module("manual_initial_pose_transport", TRANSPORT_PATH)


def manual_pose_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "mode": "ManualCoarseAlignment",
        "source_frame": "MODEL",
        "target_frame": "W_PC",
        "matrix4x4": [
            [1.0, 0.0, 0.0, 0.03],
            [0.0, 1.0, 0.0, 0.04],
            [0.0, 0.0, 1.0, 0.95],
            [0.0, 0.0, 0.0, 1.0],
        ],
        "timestamp_ms": 2400,
        "landmark_count": 0,
        "reprojection_error_px": 4.0,
        "marker_points_used": False,
        "operator_id": "operator-01",
        "manual_reason": "PnP landmarks not reliable in outdoor glare",
    }
    payload.update(overrides)
    return payload


def unused_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        return int(server.getsockname()[1])


def send_line_when_ready(port: int, payload: bytes) -> None:
    deadline = time.monotonic() + 2.0
    while True:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1) as client:
                client.sendall(payload)
                return
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


class ManualInitialPoseTransportTests(unittest.TestCase):
    def test_receiver_accepts_unity_manual_pose_json_line(self) -> None:
        port = unused_tcp_port()
        receiver = manual_transport.ManualInitialPoseTcpReceiver(
            manual_transport.ManualInitialPoseReceiverConfig(
                listen_host="127.0.0.1",
                port=port,
                receive_timeout_s=1.0,
                max_payload_bytes=4096,
            )
        )
        payload = json.dumps(manual_pose_payload()).encode("utf-8") + b"\n"

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(receiver.receive_once)
            send_line_when_ready(port, payload)
            record = future.result(timeout=2.0)

        self.assertEqual("ManualCoarseAlignment", record.mode)
        self.assertEqual("MODEL", record.source_frame)
        self.assertEqual("W_PC", record.target_frame)
        self.assertEqual("operator-01", record.operator_id)
        self.assertFalse(record.marker_points_used)
        self.assertEqual(4.0, record.reprojection_error_px)

    def test_payload_decoder_rejects_non_manual_marker_and_bad_frame_evidence(self) -> None:
        cases = (
            (manual_pose_payload(mode="PnP"), "ManualCoarseAlignment"),
            (manual_pose_payload(target_frame="W_HL"), "W_PC"),
            (manual_pose_payload(marker_points_used=True), "marker"),
            (manual_pose_payload(reprojection_error_px=None), "reprojection_error_px"),
            (manual_pose_payload(reprojection_error_px=True), "reprojection_error_px"),
            (manual_pose_payload(matrix4x4=[[1.0]]), "matrix4x4"),
        )
        for payload, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, message):
                    manual_transport.manual_initial_pose_record_from_json(json.dumps(payload))

    def test_payload_decoder_rejects_invalid_json_and_nonfinite_tokens(self) -> None:
        cases = (
            ("", "payload"),
            ("[]", "object"),
            ("{not-json", "JSON"),
            (
                json.dumps(manual_pose_payload()).replace('"reprojection_error_px": 4.0', '"reprojection_error_px": NaN'),
                "JSON",
            ),
        )
        for payload, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, message):
                    manual_transport.manual_initial_pose_record_from_json(payload)

    def test_payload_decoder_rejects_missing_required_fields(self) -> None:
        required_keys = (
            "source_frame",
            "target_frame",
            "matrix4x4",
            "timestamp_ms",
            "landmark_count",
            "reprojection_error_px",
            "marker_points_used",
            "operator_id",
            "manual_reason",
        )
        for missing_key in required_keys:
            with self.subTest(missing_key=missing_key):
                payload = manual_pose_payload()
                payload.pop(missing_key)
                with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, missing_key):
                    manual_transport.manual_initial_pose_record_from_json(json.dumps(payload))

    def test_receiver_rejects_unterminated_oversized_and_invalid_utf8_tcp_payload(self) -> None:
        port = unused_tcp_port()
        receiver = manual_transport.ManualInitialPoseTcpReceiver(
            manual_transport.ManualInitialPoseReceiverConfig(
                listen_host="127.0.0.1",
                port=port,
                receive_timeout_s=1.0,
                max_payload_bytes=4096,
            )
        )
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(receiver.receive_once)
            send_line_when_ready(port, json.dumps(manual_pose_payload()).encode("utf-8"))
            with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, "newline"):
                future.result(timeout=2.0)

        port = unused_tcp_port()
        receiver = manual_transport.ManualInitialPoseTcpReceiver(
            manual_transport.ManualInitialPoseReceiverConfig(
                listen_host="127.0.0.1",
                port=port,
                receive_timeout_s=1.0,
                max_payload_bytes=32,
            )
        )
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(receiver.receive_once)
            send_line_when_ready(port, json.dumps(manual_pose_payload()).encode("utf-8") + b"\n")
            with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, "max_payload_bytes"):
                future.result(timeout=2.0)

        port = unused_tcp_port()
        receiver = manual_transport.ManualInitialPoseTcpReceiver(
            manual_transport.ManualInitialPoseReceiverConfig(
                listen_host="127.0.0.1",
                port=port,
                receive_timeout_s=1.0,
                max_payload_bytes=4096,
            )
        )
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(receiver.receive_once)
            send_line_when_ready(port, b"\xff\xfe\n")
            with self.assertRaisesRegex(manual_transport.ManualInitialPoseTransportError, "UTF-8"):
                future.result(timeout=2.0)

    def test_config_requires_explicit_listener_endpoint_and_limits(self) -> None:
        cases = (
            {"listen_host": "", "port": 38110, "receive_timeout_s": 1.0, "max_payload_bytes": 4096},
            {"listen_host": "127.0.0.1", "port": True, "receive_timeout_s": 1.0, "max_payload_bytes": 4096},
            {"listen_host": "127.0.0.1", "port": 0, "receive_timeout_s": 1.0, "max_payload_bytes": 4096},
            {"listen_host": "127.0.0.1", "port": 38110, "receive_timeout_s": 0.0, "max_payload_bytes": 4096},
            {"listen_host": "127.0.0.1", "port": 38110, "receive_timeout_s": 1.0, "max_payload_bytes": 0},
        )
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(manual_transport.ManualInitialPoseTransportError):
                    manual_transport.ManualInitialPoseTcpReceiver(
                        manual_transport.ManualInitialPoseReceiverConfig(**kwargs)
                    )


if __name__ == "__main__":
    unittest.main()
