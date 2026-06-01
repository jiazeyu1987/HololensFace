from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ADAPTER_PATH = Path(__file__).resolve().parents[2] / "RegistrationService" / "unity_display_adapter.py"
SPEC = importlib.util.spec_from_file_location("unity_display_adapter", ADAPTER_PATH)
unity_display_adapter = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules["unity_display_adapter"] = unity_display_adapter
SPEC.loader.exec_module(unity_display_adapter)


def passing_quality() -> object:
    return unity_display_adapter.contracts.QualityMetrics(
        roi_confidence=0.86,
        valid_depth_points=1700,
        pnp_reprojection_error_px=5.0,
        icp_fitness=0.58,
        icp_inlier_rmse_m=0.014,
        transform_age_ms=140,
        consecutive_pass_frames=3,
    )


def control_matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.10],
        [0.0, 1.0, 0.0, 0.20],
        [0.0, 0.0, 1.0, 0.30],
        [0.0, 0.0, 0.0, 1.0],
    ]


def world_to_hololens_matrix() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 1.00],
        [0.0, 1.0, 0.0, 2.00],
        [0.0, 0.0, 1.0, 3.00],
        [0.0, 0.0, 0.0, 1.0],
    ]


def registered_control_result(**overrides: object) -> object:
    quality = overrides.pop("quality", passing_quality())
    transform = unity_display_adapter.contracts.TransformRecord(
        source_frame=overrides.pop("source_frame", "MODEL"),
        target_frame=overrides.pop("target_frame", "W_PC"),
        purpose=overrides.pop("purpose", "CONTROL"),
        matrix4x4=overrides.pop("matrix4x4", control_matrix()),
        timestamp_ms=overrides.pop("timestamp_ms", 2400),
        quality=quality,
    )
    return unity_display_adapter.contracts.RegistrationResult(
        status=overrides.pop("status", "Registered"),
        transform=transform if overrides.pop("include_transform", True) else None,
        quality=quality,
        failure=overrides.pop("failure", None),
    )


class UnityDisplayAdapterTests(unittest.TestCase):
    def test_adapter_composes_control_result_into_model_to_hololens_display_result(self) -> None:
        result = unity_display_adapter.build_unity_display_result(
            registered_control_result(),
            w_pc_to_w_hl_matrix4x4=world_to_hololens_matrix(),
            display_timestamp_ms=2500,
        )

        self.assertEqual("Registered", result.status)
        self.assertEqual("MODEL", result.transform.source_frame)
        self.assertEqual("W_HL", result.transform.target_frame)
        self.assertEqual("DISPLAY", result.transform.purpose)
        self.assertEqual([1.0, 0.0, 0.0, 1.10], result.transform.matrix4x4[0])
        self.assertEqual([0.0, 1.0, 0.0, 2.20], result.transform.matrix4x4[1])
        self.assertEqual([0.0, 0.0, 1.0, 3.30], result.transform.matrix4x4[2])
        result.validate()

    def test_adapter_output_can_be_encoded_for_unity(self) -> None:
        result = unity_display_adapter.build_unity_display_result(
            registered_control_result(),
            w_pc_to_w_hl_matrix4x4=world_to_hololens_matrix(),
            display_timestamp_ms=2500,
        )

        payload = unity_display_adapter.unity_transport.UnityMessageEncoder.encode(
            result,
            sequence_id=2,
            sent_timestamp_ms=2510,
        )

        self.assertTrue(payload.endswith(b"\n"))

    def test_adapter_rejects_non_registered_or_wrong_control_transform(self) -> None:
        cases = (
            {"status": "Warning", "include_transform": False, "message": "Registered"},
            {"source_frame": "W_PC", "message": "MODEL to W_PC"},
            {"target_frame": "W_HL", "purpose": "DISPLAY", "message": "MODEL to W_PC"},
        )
        for case in cases:
            message = str(case.pop("message"))
            with self.subTest(message=message):
                with self.assertRaisesRegex(unity_display_adapter.UnityDisplayAdapterError, message):
                    unity_display_adapter.build_unity_display_result(
                        registered_control_result(**case),
                        w_pc_to_w_hl_matrix4x4=world_to_hololens_matrix(),
                        display_timestamp_ms=2500,
                    )

    def test_adapter_rejects_invalid_world_to_hololens_mapping(self) -> None:
        bad_matrix = world_to_hololens_matrix()
        bad_matrix[3] = [0.1, 0.0, 0.0, 1.0]

        with self.assertRaisesRegex(unity_display_adapter.UnityDisplayAdapterError, "W_PC to W_HL"):
            unity_display_adapter.build_unity_display_result(
                registered_control_result(),
                w_pc_to_w_hl_matrix4x4=bad_matrix,
                display_timestamp_ms=2500,
            )

        with self.assertRaisesRegex(unity_display_adapter.UnityDisplayAdapterError, "timestamp"):
            unity_display_adapter.build_unity_display_result(
                registered_control_result(),
                w_pc_to_w_hl_matrix4x4=world_to_hololens_matrix(),
                display_timestamp_ms=True,
            )


if __name__ == "__main__":
    unittest.main()
