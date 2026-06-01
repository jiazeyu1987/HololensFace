from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path


CONTRACTS_PATH = Path(__file__).resolve().parents[2] / "SharedContracts" / "contracts.py"
SPEC = importlib.util.spec_from_file_location("contracts", CONTRACTS_PATH)
contracts = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["contracts"] = contracts
SPEC.loader.exec_module(contracts)


def passing_quality() -> object:
    return contracts.QualityMetrics(
        roi_confidence=0.8,
        valid_depth_points=1600,
        pnp_reprojection_error_px=7.0,
        icp_fitness=0.5,
        icp_inlier_rmse_m=0.015,
        transform_age_ms=250,
        consecutive_pass_frames=3,
    )


def boolean_quality() -> object:
    return contracts.QualityMetrics(
        roi_confidence=True,
        valid_depth_points=True,
        pnp_reprojection_error_px=False,
        icp_fitness=True,
        icp_inlier_rmse_m=False,
        transform_age_ms=True,
        consecutive_pass_frames=True,
    )


def identity_matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


class SharedContractTests(unittest.TestCase):
    def test_frame_packet_requires_known_stream_type_and_frame(self) -> None:
        packet = contracts.FramePacket(
            stream_id="ahat-depth",
            frame_type="DEPTH",
            frame_index=12,
            timestamp_ms=1000,
            source_frame="DEPTH_CAMERA",
        )

        packet.validate()

        bad_packet = contracts.FramePacket(
            stream_id="",
            frame_type="VIDEO",
            frame_index=-1,
            timestamp_ms=-1,
            source_frame="UNKNOWN",
        )

        with self.assertRaises(contracts.ContractError):
            bad_packet.validate()

    def test_depth_frame_requires_real_depth_mode_meter_unit_and_data_path(self) -> None:
        packet = contracts.FramePacket(
            stream_id="ahat-depth",
            frame_type="DEPTH",
            frame_index=12,
            timestamp_ms=1000,
            source_frame="DEPTH_CAMERA",
        )
        frame = contracts.DepthFrame(
            packet=packet,
            depth_mode="AHAT",
            width=512,
            height=512,
            unit="m",
            data_path="recordings/session001/depth_000012.bin",
        )

        frame.validate()

        bad_frame = contracts.DepthFrame(
            packet=packet,
            depth_mode="SIMULATED",
            width=0,
            height=512,
            unit="mm",
            data_path="",
        )

        with self.assertRaisesRegex(contracts.ContractError, "depth mode"):
            bad_frame.validate()

    def test_pose_stamped_requires_known_frame_meter_position_and_quaternion(self) -> None:
        pose = contracts.PoseStamped(
            frame="W_PC",
            position_m=[0.1, 0.2, 0.3],
            rotation_xyzw=[0.0, 0.0, 0.0, 1.0],
            timestamp_ms=1000,
            quality="Tracked",
        )

        pose.validate()

        bad_pose = contracts.PoseStamped(
            frame="W_HL",
            position_m=[0.0, 0.0],
            rotation_xyzw=[0.0, 0.0, 0.0, 0.0],
            timestamp_ms=-1,
            quality="Unknown",
        )

        with self.assertRaises(contracts.ContractError):
            bad_pose.validate()

    def test_registered_result_requires_transform_and_passing_quality(self) -> None:
        quality = passing_quality()
        result = contracts.RegistrationResult(
            status="Registered",
            transform=None,
            quality=quality,
            failure=None,
        )

        with self.assertRaisesRegex(contracts.ContractError, "Registered result requires a transform"):
            result.validate()

    def test_quality_gate_blocks_low_confidence_and_stale_transform(self) -> None:
        quality = contracts.QualityMetrics(
            roi_confidence=0.7,
            valid_depth_points=1600,
            pnp_reprojection_error_px=7.0,
            icp_fitness=0.5,
            icp_inlier_rmse_m=0.015,
            transform_age_ms=350,
            consecutive_pass_frames=3,
        )

        failures = contracts.evaluate_quality(quality)

        self.assertIn("ROI_CONFIDENCE_LOW", failures)
        self.assertIn("TRANSFORM_STALE", failures)

    def test_control_transform_cannot_use_hololens_frame_as_control_target(self) -> None:
        quality = passing_quality()
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=quality,
        )

        with self.assertRaisesRegex(contracts.ContractError, "W_HL is display-only"):
            transform.validate()

    def test_display_transform_to_hololens_is_allowed_when_marked_display(self) -> None:
        transform = contracts.TransformRecord(
            source_frame="W_PC",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=passing_quality(),
        )

        transform.validate()

    def test_fault_result_requires_failure_state(self) -> None:
        quality = contracts.QualityMetrics(
            roi_confidence=0.0,
            valid_depth_points=0,
            pnp_reprojection_error_px=math.inf,
            icp_fitness=0.0,
            icp_inlier_rmse_m=math.inf,
            transform_age_ms=10**9,
            consecutive_pass_frames=0,
        )

        for status in ("Warning", "Paused", "Fault"):
            result = contracts.RegistrationResult(
                status=status,
                transform=None,
                quality=quality,
                failure=None,
            )

            with self.subTest(status=status):
                with self.assertRaisesRegex(contracts.ContractError, "Failure state is required"):
                    result.validate()

    def test_unity_display_message_accepts_only_display_transform_for_registered_overlay(self) -> None:
        quality = passing_quality()
        epoch_ms = 1_780_000_000_123
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=epoch_ms,
            quality=quality,
        )
        result = contracts.RegistrationResult(status="Registered", transform=transform, quality=quality, failure=None)
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=7,
            sent_timestamp_ms=epoch_ms,
            result=result,
        )

        data = message.to_dict()

        self.assertEqual("RegistrationResult", data["message_type"])
        self.assertEqual("Registered", data["result"]["status"])
        self.assertEqual("DISPLAY", data["result"]["transform"]["purpose"])
        self.assertEqual(epoch_ms, data["sent_timestamp_ms"])
        self.assertEqual(epoch_ms, data["result"]["transform"]["timestamp_ms"])

    def test_unity_display_message_rejects_control_transform_for_overlay(self) -> None:
        quality = passing_quality()
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=1234,
            quality=quality,
        )
        result = contracts.RegistrationResult(status="Registered", transform=transform, quality=quality, failure=None)
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=8,
            sent_timestamp_ms=1300,
            result=result,
        )

        with self.assertRaisesRegex(contracts.ContractError, "Unity overlay requires a MODEL to W_HL display transform"):
            message.to_dict()

    def test_unity_display_message_rejects_world_mapping_as_registered_overlay(self) -> None:
        quality = passing_quality()
        transform = contracts.TransformRecord(
            source_frame="W_PC",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=1234,
            quality=quality,
        )
        result = contracts.RegistrationResult(status="Registered", transform=transform, quality=quality, failure=None)
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=8,
            sent_timestamp_ms=1300,
            result=result,
        )

        with self.assertRaisesRegex(contracts.ContractError, "MODEL to W_HL"):
            message.to_dict()

    def test_unity_display_message_rejects_stale_transform(self) -> None:
        quality = contracts.QualityMetrics(
            roi_confidence=0.9,
            valid_depth_points=1800,
            pnp_reprojection_error_px=4.0,
            icp_fitness=0.7,
            icp_inlier_rmse_m=0.01,
            transform_age_ms=301,
            consecutive_pass_frames=3,
        )
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=1234,
            quality=quality,
        )
        result = contracts.RegistrationResult(status="Registered", transform=transform, quality=quality, failure=None)
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=9,
            sent_timestamp_ms=1300,
            result=result,
        )

        with self.assertRaisesRegex(contracts.ContractError, "TRANSFORM_STALE"):
            message.to_dict()

    def test_unity_display_message_requires_failure_for_non_registered_overlay(self) -> None:
        quality = passing_quality()
        epoch_ms = 1_780_000_000_456
        result = contracts.RegistrationResult(
            status="Paused",
            transform=None,
            quality=quality,
            failure=contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Paused",
                message="HoloLens stream disconnected",
                timestamp_ms=epoch_ms,
            ),
        )
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=10,
            sent_timestamp_ms=epoch_ms,
            result=result,
        )

        data = message.to_dict()

        self.assertEqual("Paused", data["result"]["status"])
        self.assertEqual("DEVICE_DISCONNECTED", data["result"]["failure"]["code"])
        self.assertEqual(epoch_ms, data["sent_timestamp_ms"])
        self.assertEqual(epoch_ms, data["result"]["failure"]["timestamp_ms"])

    def test_unity_wire_timestamps_reject_boolean_values(self) -> None:
        quality = passing_quality()
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=True,
            quality=quality,
        )
        result_with_bool_transform_timestamp = contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=quality,
            failure=None,
        )
        message_with_bool_sent_timestamp = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=11,
            sent_timestamp_ms=True,
            result=contracts.RegistrationResult(
                status="Paused",
                transform=None,
                quality=quality,
                failure=contracts.FailureState(
                    code="DEVICE_DISCONNECTED",
                    severity="Paused",
                    message="HoloLens stream disconnected",
                    timestamp_ms=1400,
                ),
            ),
        )
        result_with_bool_failure_timestamp = contracts.RegistrationResult(
            status="Fault",
            transform=None,
            quality=quality,
            failure=contracts.FailureState(
                code="DEVICE_DISCONNECTED",
                severity="Fault",
                message="HoloLens stream disconnected",
                timestamp_ms=False,
            ),
        )

        with self.assertRaisesRegex(contracts.ContractError, "Transform timestamp"):
            result_with_bool_transform_timestamp.validate()
        with self.assertRaisesRegex(contracts.ContractError, "Unity sent_timestamp_ms"):
            message_with_bool_sent_timestamp.to_dict()
        with self.assertRaisesRegex(contracts.ContractError, "Failure timestamp"):
            result_with_bool_failure_timestamp.validate()

    def test_non_registered_unity_message_rejects_nonfinite_quality_evidence(self) -> None:
        for status in ("Warning", "Paused", "Fault"):
            with self.subTest(status=status):
                result = contracts.RegistrationResult(
                    status=status,
                    transform=None,
                    quality=contracts.QualityMetrics(
                        roi_confidence=math.nan,
                        valid_depth_points=0,
                        pnp_reprojection_error_px=math.inf,
                        icp_fitness=0.0,
                        icp_inlier_rmse_m=math.inf,
                        transform_age_ms=0,
                        consecutive_pass_frames=0,
                    ),
                    failure=contracts.FailureState(
                        code="DEVICE_DISCONNECTED",
                        severity=status,
                        message="Device stream disconnected",
                        timestamp_ms=1400,
                    ),
                )

                with self.assertRaisesRegex(contracts.ContractError, "quality evidence"):
                    result.validate()

    def test_registered_result_with_unknown_frame_fails(self) -> None:
        transform = contracts.TransformRecord(
            source_frame="UNKNOWN",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=passing_quality(),
        )
        result = contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=passing_quality(),
            failure=None,
        )

        with self.assertRaisesRegex(contracts.ContractError, "Unknown coordinate frame"):
            result.validate()

    def test_control_transform_cannot_use_hololens_frame_as_control_source(self) -> None:
        transform = contracts.TransformRecord(
            source_frame="W_HL",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=passing_quality(),
        )

        with self.assertRaisesRegex(contracts.ContractError, "W_HL is display-only"):
            transform.validate()

    def test_quality_gate_rejects_nan_and_infinite_values(self) -> None:
        quality = contracts.QualityMetrics(
            roi_confidence=math.nan,
            valid_depth_points=math.inf,
            pnp_reprojection_error_px=7.0,
            icp_fitness=0.5,
            icp_inlier_rmse_m=math.inf,
            transform_age_ms=math.nan,
            consecutive_pass_frames=-math.inf,
        )

        failures = contracts.evaluate_quality(quality)

        self.assertIn("ROI_CONFIDENCE_NONFINITE", failures)
        self.assertIn("DEPTH_POINTS_NONFINITE", failures)
        self.assertIn("ICP_RMSE_NONFINITE", failures)
        self.assertIn("TRANSFORM_AGE_NONFINITE", failures)
        self.assertIn("CONSECUTIVE_FRAMES_NONFINITE", failures)

    def test_quality_gate_rejects_non_integer_count_fields(self) -> None:
        quality = contracts.QualityMetrics(
            roi_confidence=0.8,
            valid_depth_points=1600.5,
            pnp_reprojection_error_px=7.0,
            icp_fitness=0.5,
            icp_inlier_rmse_m=0.015,
            transform_age_ms=250.25,
            consecutive_pass_frames=3.5,
        )

        failures = contracts.evaluate_quality(quality)

        self.assertIn("DEPTH_POINTS_NOT_INTEGER", failures)
        self.assertIn("TRANSFORM_AGE_NOT_INTEGER", failures)
        self.assertIn("CONSECUTIVE_FRAMES_NOT_INTEGER", failures)

    def test_quality_gate_rejects_boolean_numeric_evidence(self) -> None:
        quality = boolean_quality()

        failures = contracts.evaluate_quality(quality)

        self.assertIn("ROI_CONFIDENCE_NOT_NUMERIC", failures)
        self.assertIn("DEPTH_POINTS_NOT_NUMERIC", failures)
        self.assertIn("PNP_REPROJECTION_NOT_NUMERIC", failures)
        self.assertIn("ICP_FITNESS_NOT_NUMERIC", failures)
        self.assertIn("ICP_RMSE_NOT_NUMERIC", failures)
        self.assertIn("TRANSFORM_AGE_NOT_NUMERIC", failures)
        self.assertIn("CONSECUTIVE_FRAMES_NOT_NUMERIC", failures)

    def test_transform_record_rejects_boolean_quality_evidence(self) -> None:
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=boolean_quality(),
        )

        with self.assertRaisesRegex(contracts.ContractError, "quality gate failed"):
            transform.validate()

    def test_registered_result_rejects_boolean_quality_evidence(self) -> None:
        cases = (
            (boolean_quality(), passing_quality()),
            (passing_quality(), boolean_quality()),
        )
        for result_quality, transform_quality in cases:
            with self.subTest(result_quality=result_quality, transform_quality=transform_quality):
                transform = contracts.TransformRecord(
                    source_frame="MODEL",
                    target_frame="W_PC",
                    purpose="CONTROL",
                    matrix4x4=identity_matrix(),
                    timestamp_ms=1000,
                    quality=transform_quality,
                )
                result = contracts.RegistrationResult(
                    status="Registered",
                    transform=transform,
                    quality=result_quality,
                    failure=None,
                )

                with self.assertRaisesRegex(contracts.ContractError, "quality gate failed"):
                    result.validate()

    def test_unity_display_message_rejects_boolean_quality_evidence(self) -> None:
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=identity_matrix(),
            timestamp_ms=1000,
            quality=boolean_quality(),
        )
        result = contracts.RegistrationResult(
            status="Registered",
            transform=transform,
            quality=passing_quality(),
            failure=None,
        )
        message = contracts.UnityDisplayMessage(
            message_type="RegistrationResult",
            sequence_id=16,
            sent_timestamp_ms=1100,
            result=result,
        )

        with self.assertRaisesRegex(contracts.ContractError, "quality gate failed"):
            message.to_dict()

    def test_transform_matrix_rejects_nan_and_infinite_values(self) -> None:
        matrix = identity_matrix()
        matrix[0][3] = math.nan
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_PC",
            purpose="CONTROL",
            matrix4x4=matrix,
            timestamp_ms=1000,
            quality=passing_quality(),
        )

        with self.assertRaisesRegex(contracts.ContractError, "finite"):
            transform.validate()

    def test_transform_matrix_rejects_boolean_values(self) -> None:
        matrix = identity_matrix()
        matrix[0][0] = True
        transform = contracts.TransformRecord(
            source_frame="MODEL",
            target_frame="W_HL",
            purpose="DISPLAY",
            matrix4x4=matrix,
            timestamp_ms=1000,
            quality=passing_quality(),
        )

        with self.assertRaisesRegex(contracts.ContractError, "numeric"):
            transform.validate()

    def test_contracts_do_not_expose_default_passing_quality_constructor(self) -> None:
        self.assertFalse(hasattr(contracts.QualityMetrics, "passing"))


if __name__ == "__main__":
    unittest.main()
