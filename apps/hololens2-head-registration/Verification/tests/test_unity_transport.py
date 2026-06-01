from __future__ import annotations

import importlib.util
import json
import math
import socket
import sys
import threading
import unittest
from pathlib import Path


TRANSPORT_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "unity_transport.py"
SPEC = importlib.util.spec_from_file_location("unity_transport", TRANSPORT_PATH)
unity_transport = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["unity_transport"] = unity_transport
SPEC.loader.exec_module(unity_transport)


def passing_quality() -> object:
    return unity_transport.contracts.QualityMetrics(
        roi_confidence=0.86,
        valid_depth_points=1700,
        pnp_reprojection_error_px=5.0,
        icp_fitness=0.58,
        icp_inlier_rmse_m=0.014,
        transform_age_ms=140,
        consecutive_pass_frames=3,
    )


def identity_matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.01],
        [0.0, 1.0, 0.0, 0.02],
        [0.0, 0.0, 1.0, 0.95],
        [0.0, 0.0, 0.0, 1.0],
    ]


def display_result(timestamp_ms: int = 2000) -> object:
    quality = passing_quality()
    transform = unity_transport.contracts.TransformRecord(
        source_frame="MODEL",
        target_frame="W_HL",
        purpose="DISPLAY",
        matrix4x4=identity_matrix(),
        timestamp_ms=timestamp_ms,
        quality=quality,
    )
    return unity_transport.contracts.RegistrationResult(
        status="Registered",
        transform=transform,
        quality=quality,
        failure=None,
    )


class UnityServer:
    def __enter__(self) -> "UnityServer":
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(1)
        self.host, self.port = self._server.getsockname()
        self.received = b""
        self._thread = threading.Thread(target=self._accept_once, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._thread.join(timeout=2.0)
        self._server.close()

    def _accept_once(self) -> None:
        conn, _addr = self._server.accept()
        with conn:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                self.received += chunk


class UnityTransportTests(unittest.TestCase):
    def test_encoder_writes_newline_delimited_unity_message(self) -> None:
        payload = unity_transport.UnityMessageEncoder.encode(
            display_result(),
            sequence_id=12,
            sent_timestamp_ms=2100,
        )

        self.assertTrue(payload.endswith(b"\n"))
        decoded = json.loads(payload.decode("utf-8"))
        self.assertEqual("RegistrationResult", decoded["message_type"])
        self.assertEqual(12, decoded["sequence_id"])
        self.assertEqual("Registered", decoded["result"]["status"])

    def test_encoder_preserves_epoch_millisecond_timestamps_for_unity_int64_fields(self) -> None:
        epoch_ms = 1_780_000_000_123
        payload = unity_transport.UnityMessageEncoder.encode(
            display_result(timestamp_ms=epoch_ms),
            sequence_id=12,
            sent_timestamp_ms=epoch_ms,
        )

        decoded = json.loads(payload.decode("utf-8"))

        self.assertEqual(epoch_ms, decoded["sent_timestamp_ms"])
        self.assertEqual(epoch_ms, decoded["result"]["transform"]["timestamp_ms"])

    def test_encoder_preserves_failure_epoch_millisecond_timestamp_for_unity_int64_fields(self) -> None:
        epoch_ms = 1_780_000_000_456
        result = unity_transport.contracts.RegistrationResult(
            status="Fault",
            transform=None,
            quality=passing_quality(),
            failure=unity_transport.contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Fault",
                message="Device stream disconnected",
                timestamp_ms=epoch_ms,
            ),
        )

        payload = unity_transport.UnityMessageEncoder.encode(
            result,
            sequence_id=12,
            sent_timestamp_ms=epoch_ms,
        )
        decoded = json.loads(payload.decode("utf-8"))

        self.assertEqual(epoch_ms, decoded["sent_timestamp_ms"])
        self.assertEqual(epoch_ms, decoded["result"]["failure"]["timestamp_ms"])

    def test_encoder_rejects_boolean_epoch_millisecond_evidence_before_unity_json(self) -> None:
        result = unity_transport.contracts.RegistrationResult(
            status="Fault",
            transform=None,
            quality=passing_quality(),
            failure=unity_transport.contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Fault",
                message="Device stream disconnected",
                timestamp_ms=False,
            ),
        )

        with self.assertRaisesRegex(unity_transport.UnityTransportError, "Failure timestamp"):
            unity_transport.UnityMessageEncoder.encode(result, sequence_id=12, sent_timestamp_ms=2100)
        with self.assertRaisesRegex(unity_transport.UnityTransportError, "Unity sent_timestamp_ms"):
            unity_transport.UnityMessageEncoder.encode(display_result(), sequence_id=12, sent_timestamp_ms=True)

    def test_encoder_flattens_matrix_for_unity_json_utility(self) -> None:
        payload = unity_transport.UnityMessageEncoder.encode(
            display_result(),
            sequence_id=12,
            sent_timestamp_ms=2100,
        )

        decoded = json.loads(payload.decode("utf-8"))
        values = decoded["result"]["transform"]["matrix4x4"]

        self.assertEqual(16, len(values))
        self.assertEqual([1.0, 0.0, 0.0, 0.01], values[0:4])

    def test_encoder_rejects_nonfinite_failure_quality_before_json_output(self) -> None:
        result = unity_transport.contracts.RegistrationResult(
            status="Fault",
            transform=None,
            quality=unity_transport.contracts.QualityMetrics(
                roi_confidence=math.nan,
                valid_depth_points=0,
                pnp_reprojection_error_px=math.inf,
                icp_fitness=0.0,
                icp_inlier_rmse_m=math.inf,
                transform_age_ms=0,
                consecutive_pass_frames=0,
            ),
            failure=unity_transport.contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Fault",
                message="Device stream disconnected",
                timestamp_ms=2200,
            ),
        )

        with self.assertRaisesRegex(unity_transport.UnityTransportError, "quality evidence"):
            unity_transport.UnityMessageEncoder.encode(result, sequence_id=12, sent_timestamp_ms=2100)

    def test_encoder_outputs_strict_json_for_failure_state_with_finite_low_quality(self) -> None:
        result = unity_transport.contracts.RegistrationResult(
            status="Fault",
            transform=None,
            quality=unity_transport.contracts.QualityMetrics(
                roi_confidence=0.0,
                valid_depth_points=0,
                pnp_reprojection_error_px=999.0,
                icp_fitness=0.0,
                icp_inlier_rmse_m=999.0,
                transform_age_ms=999999,
                consecutive_pass_frames=0,
            ),
            failure=unity_transport.contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Fault",
                message="Device stream disconnected",
                timestamp_ms=2200,
            ),
        )

        payload = unity_transport.UnityMessageEncoder.encode(result, sequence_id=12, sent_timestamp_ms=2100)
        text = payload.decode("utf-8")

        self.assertNotIn("NaN", text)
        self.assertNotIn("Infinity", text)
        decoded = json.loads(text)
        self.assertEqual("Fault", decoded["result"]["status"])
        self.assertEqual("DEVICE_DISCONNECTED", decoded["result"]["failure"]["code"])

    def test_encoder_rejects_control_transform_payload(self) -> None:
        quality = passing_quality()
        transform = unity_transport.contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=2000,
            quality=quality,
        )
        result = unity_transport.contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=quality,
            failure=None,
        )

        with self.assertRaisesRegex(unity_transport.UnityTransportError, "Unity overlay requires"):
            unity_transport.UnityMessageEncoder.encode(result, sequence_id=13, sent_timestamp_ms=2100)

    def test_encoder_rejects_world_mapping_as_registered_overlay(self) -> None:
        quality = passing_quality()
        transform = unity_transport.contracts.TransformRecord(
            source_frame="W_PC",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=2000,
            quality=quality,
        )
        result = unity_transport.contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=quality,
            failure=None,
        )

        with self.assertRaisesRegex(unity_transport.UnityTransportError, "MODEL to W_HL"):
            unity_transport.UnityMessageEncoder.encode(result, sequence_id=13, sent_timestamp_ms=2100)

    def test_encoder_rejects_boolean_display_matrix_values(self) -> None:
        quality = passing_quality()
        matrix = identity_matrix()
        matrix[0][0] = True
        transform = unity_transport.contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=matrix,
            timestamp_ms=2000,
            quality=quality,
        )
        result = unity_transport.contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=quality,
            failure=None,
        )

        with self.assertRaisesRegex(unity_transport.UnityTransportError, "numeric"):
            unity_transport.UnityMessageEncoder.encode(result, sequence_id=13, sent_timestamp_ms=2100)

    def test_sender_requires_valid_connection_config(self) -> None:
        for config in (
            unity_transport.UnityConnectionConfig(host="", port=9000, connect_timeout_s=1.0),
            unity_transport.UnityConnectionConfig(host="127.0.0.1", port=0, connect_timeout_s=1.0),
            unity_transport.UnityConnectionConfig(host="127.0.0.1", port=9000, connect_timeout_s=0.0),
        ):
            with self.subTest(config=config):
                with self.assertRaises(unity_transport.UnityTransportError):
                    unity_transport.UnityTcpSender(config)

    def test_sender_writes_payload_to_tcp_receiver(self) -> None:
        with UnityServer() as server:
            sender = unity_transport.UnityTcpSender(
                unity_transport.UnityConnectionConfig(
                    host=server.host,
                    port=server.port,
                    connect_timeout_s=2.0,
                )
            )

            sent_bytes = sender.send(display_result(), sequence_id=14, sent_timestamp_ms=2200)

        self.assertGreater(sent_bytes, 0)
        decoded = json.loads(server.received.decode("utf-8").strip())
        self.assertEqual(14, decoded["sequence_id"])
        self.assertEqual("DISPLAY", decoded["result"]["transform"]["purpose"])

    def test_sender_reports_connection_failure(self) -> None:
        blocked_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocked_socket.bind(("127.0.0.1", 0))
        host, port = blocked_socket.getsockname()
        blocked_socket.close()
        sender = unity_transport.UnityTcpSender(
            unity_transport.UnityConnectionConfig(host=host, port=port, connect_timeout_s=0.2)
        )

        with self.assertRaises(unity_transport.UnityTransportError):
            sender.send(display_result(), sequence_id=15, sent_timestamp_ms=2300)


if __name__ == "__main__":
    unittest.main()
