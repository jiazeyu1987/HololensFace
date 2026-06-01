from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
INPUTS_PATH = ROOT / "RegistrationService" / "field_session_inputs.py"
HL2SS_STREAM_PATH = ROOT / "RegistrationService" / "hl2ss_stream.py"
PIPELINE_TEST_PATH = Path(__file__).resolve().with_name("test_registration_pipeline.py")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


field_session_inputs = load_module("field_session_inputs", INPUTS_PATH)
hl2ss_stream = load_module("field_input_hl2ss_stream", HL2SS_STREAM_PATH)
pipeline_helpers = load_module("field_input_pipeline_helpers", PIPELINE_TEST_PATH)
field_session_inputs.attach_hl2ss_stream_module(hl2ss_stream)


class DepthPayload:
    def __init__(self, depth: object) -> None:
        self.depth = depth


class LandmarkProvider:
    field_session_source_token = field_session_inputs.FIELD_MARKERLESS_LANDMARK_SOURCE_TOKEN

    def __init__(self, *, marker_points_used: bool = False) -> None:
        self.marker_points_used = marker_points_used
        self.calls: list[tuple[object, object]] = []

    def detect_markerless_landmarks(self, frame_bgr: object, rgb_frame: object) -> object:
        self.calls.append((frame_bgr, rgb_frame))
        return field_session_inputs.MarkerlessLandmarkEvidence(
            model_points_m=pipeline_helpers.pnp_helpers.model_points(),
            image_points_px=pipeline_helpers.pnp_helpers.image_points(),
            marker_points_used=self.marker_points_used,
        )


class ExplodingLandmarkProvider(LandmarkProvider):
    def detect_markerless_landmarks(self, frame_bgr: object, rgb_frame: object) -> object:
        raise AssertionError("manual initial pose path must not call landmark provider")


class SpatialInputModule:
    def __init__(self, spatial_input: object) -> None:
        self.spatial_input = spatial_input
        self.payloads: list[object] = []

    def unpack_si(self, payload: object) -> object:
        self.payloads.append(payload)
        return self.spatial_input


class SpatialInput:
    def __init__(self, *, valid_head_pose: bool = True) -> None:
        self.valid_head_pose = valid_head_pose

    def is_valid_head_pose(self) -> bool:
        return self.valid_head_pose

    def get_head_pose(self) -> object:
        return HeadPose()


class HeadPose:
    position = [0.1, 0.2, 0.3]
    forward = [0.0, 0.0, -1.0]
    up = [0.0, 1.0, 0.0]


def depth_grid(width: int = 80, height: int = 80) -> list[list[float]]:
    return [[1.0 for _ in range(width)] for _ in range(height)]


def rgb_frame() -> object:
    return np.zeros((80, 80, 3), dtype=np.uint8)


def camera_pose() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 0.1],
        [0.0, 1.0, 0.0, 0.2],
        [0.0, 0.0, 1.0, 0.3],
        [0.0, 0.0, 0.0, 1.0],
    ]


def hl2ss_frames(**overrides: object) -> tuple[object, ...]:
    hl2ss_stream = field_session_inputs.hl2ss_stream
    contracts = hl2ss_stream.contracts
    rgb_payload = overrides.get("rgb_payload", rgb_frame())
    depth_payload = overrides.get("depth_payload", DepthPayload(depth_grid()))
    pose_payload = overrides.get("pose_payload", b"spatial-input")
    return (
        hl2ss_stream.HL2SSFrameRecord(
            port=3810,
            role="RGB",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="PERSONAL_VIDEO",
                frame_type="RGB",
                frame_index=10,
                timestamp_ms=2400,
                source_frame="RGB_CAMERA",
            ),
            raw_timestamp=24_000_000,
            raw_payload=rgb_payload,
            raw_pose=overrides.get("rgb_pose", camera_pose()),
        ),
        hl2ss_stream.HL2SSFrameRecord(
            port=3804,
            role="DEPTH",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="RM_DEPTH_AHAT",
                frame_type="DEPTH",
                frame_index=10,
                timestamp_ms=2402,
                source_frame="DEPTH_CAMERA",
            ),
            raw_timestamp=24_020_000,
            raw_payload=depth_payload,
            raw_pose=overrides.get("depth_pose", camera_pose()),
        ),
        hl2ss_stream.HL2SSFrameRecord(
            port=3812,
            role="POSE",
            frame_stamp=10,
            packet=contracts.FramePacket(
                stream_id="SPATIAL_INPUT",
                frame_type="POSE",
                frame_index=10,
                timestamp_ms=2404,
                source_frame="W_HL",
            ),
            raw_timestamp=24_040_000,
            raw_payload=pose_payload,
            raw_pose=None,
        ),
    )


def write_model_asset(root: Path) -> tuple[Path, Path]:
    asset = root / "head.obj"
    asset.write_text("\n".join(f"v {index / 1000.0} 0.0 0.0" for index in range(1500)), encoding="utf-8")
    metadata = root / "head.metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "asset_path": str(asset),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    return asset, metadata


def builder_config(root: Path, **overrides: object) -> object:
    asset, metadata = write_model_asset(root)
    values = {
        "depth_intrinsics": field_session_inputs.point_cloud.CameraIntrinsics(
            width=80,
            height=80,
            fx=40.0,
            fy=40.0,
            cx=39.5,
            cy=39.5,
        ),
        "depth_scale_to_m": 1.0,
        "detector_net": pipeline_helpers.detector_helpers.FakeDnnNet(
            pipeline_helpers.detector_helpers.detection_rows((0.91, 0.25, 0.25, 0.75, 0.75))
        ),
        "detector_config": pipeline_helpers.detector_config(),
        "head_model_asset_path": asset,
        "head_model_metadata_path": metadata,
        "landmark_provider": LandmarkProvider(),
        "camera_matrix": pipeline_helpers.pnp_helpers.camera_matrix(),
        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
        "marker_points_used": False,
        "transform_age_ms": 120,
        "consecutive_pass_frames": 3,
        "min_depth_points": 1500,
        "min_model_vertices": 1500,
        "max_correspondence_distance_m": 0.05,
        "max_iteration": 40,
        "open3d_module": pipeline_helpers.open3d_helpers.Open3dModuleDouble(),
    }
    values.update(overrides)
    return field_session_inputs.HoloLensFrameInputBuilderConfig(**values)


def manual_initial_pose() -> object:
    return field_session_inputs.registration_pipeline.solve_pnp.initial_pose.InitialPoseEvidence(
        mode="ManualCoarseAlignment",
        source_frame="MODEL",
        target_frame="W_PC",
        matrix4x4=[
            [1.0, 0.0, 0.0, 0.03],
            [0.0, 1.0, 0.0, 0.04],
            [0.0, 0.0, 1.0, 0.95],
            [0.0, 0.0, 0.0, 1.0],
        ],
        timestamp_ms=2400,
        landmark_count=0,
        reprojection_error_px=4.0,
        marker_points_used=False,
        operator_id="operator-01",
        manual_reason="PnP landmarks not reliable in outdoor glare",
    )


def display_mapping() -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, 1.0],
        [0.0, 1.0, 0.0, 2.0],
        [0.0, 0.0, 1.0, 3.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


class FieldSessionInputTests(unittest.TestCase):
    def test_frame_builder_converts_hl2ss_rgb_depth_pose_to_pipeline_input(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            landmark_provider = LandmarkProvider()
            builder = field_session_inputs.HoloLensFrameInputBuilder(
                builder_config(root, landmark_provider=landmark_provider)
            )

            pipeline_input = builder.build(hl2ss_frames())
            result = field_session_inputs.registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertIs(
            field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN,
            builder.field_session_source_token,
        )
        self.assertEqual("Registered", result.registration_result.status)
        self.assertEqual("W_PC", result.registration_result.transform.target_frame)
        self.assertEqual(1, len(landmark_provider.calls))
        self.assertEqual(2400, pipeline_input.timestamp_ms)
        self.assertFalse(pipeline_input.marker_points_used)

    def test_frame_builder_accepts_explicit_manual_initial_pose_without_landmark_provider(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            builder = field_session_inputs.HoloLensFrameInputBuilder(
                builder_config(
                    root,
                    landmark_provider=None,
                    manual_initial_pose=manual_initial_pose(),
                )
            )

            pipeline_input = builder.build(hl2ss_frames())
            result = field_session_inputs.registration_pipeline.run_markerless_registration_pipeline(pipeline_input)

        self.assertEqual("ManualCoarseAlignment", result.initial_pose.mode)
        self.assertEqual("operator-01", result.initial_pose.operator_id)
        self.assertEqual([], pipeline_input.landmark_model_points_m)
        self.assertEqual([], pipeline_input.landmark_image_points_px)
        self.assertFalse(pipeline_input.marker_points_used)

    def test_frame_builder_manual_initial_pose_path_does_not_call_landmark_provider(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            builder = field_session_inputs.HoloLensFrameInputBuilder(
                builder_config(
                    root,
                    landmark_provider=ExplodingLandmarkProvider(),
                    manual_initial_pose=manual_initial_pose(),
                )
            )

            pipeline_input = builder.build(hl2ss_frames())

        self.assertEqual("ManualCoarseAlignment", pipeline_input.manual_initial_pose.mode)

    def test_frame_builder_rejects_missing_roles_and_unpolled_frame_objects(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            builder = field_session_inputs.HoloLensFrameInputBuilder(builder_config(Path(temp_dir)))
            frames = hl2ss_frames()

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "RGB"):
                builder.build(frames[1:])

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "tuple"):
                builder.build(list(frames))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "HL2SSFrameRecord"):
                builder.build((object(),) + frames[1:])

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "duplicate RGB"):
                builder.build((frames[0], frames[0], frames[1], frames[2]))

    def test_frame_builder_rejects_invalid_payloads_and_marker_landmarks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            builder = field_session_inputs.HoloLensFrameInputBuilder(builder_config(root))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "RGB payload"):
                builder.build(hl2ss_frames(rgb_payload=np.zeros((80, 80), dtype=np.uint8)))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "uint8"):
                builder.build(hl2ss_frames(rgb_payload=np.zeros((80, 80, 3), dtype=np.float32)))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "dimensions"):
                builder.build(hl2ss_frames(rgb_payload=np.zeros((40, 80, 3), dtype=np.uint8)))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "2D"):
                builder.build(hl2ss_frames(depth_payload=DepthPayload(np.zeros((80, 80, 1), dtype=np.float32))))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "depth payload"):
                builder.build(hl2ss_frames(depth_payload=DepthPayload([[True for _ in range(80)] for _ in range(80)])))

            invalid_pose = [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 0.0],
            ]
            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "RGB pose"):
                builder.build(hl2ss_frames(rgb_pose=invalid_pose))

            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "DEPTH pose"):
                builder.build(hl2ss_frames(depth_pose=invalid_pose))

            marker_builder = field_session_inputs.HoloLensFrameInputBuilder(
                builder_config(root, landmark_provider=LandmarkProvider(marker_points_used=True))
            )
            with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "marker"):
                marker_builder.build(hl2ss_frames())

    def test_display_mapping_provider_requires_live_spatial_input_and_returns_explicit_mapping(self) -> None:
        spatial_input = SpatialInput(valid_head_pose=True)
        module = SpatialInputModule(spatial_input)
        provider = field_session_inputs.HoloLensDisplayMappingProvider(
            w_pc_to_w_hl_matrix4x4=display_mapping(),
            spatial_input_module=module,
        )

        result = provider.current_w_pc_to_w_hl_matrix4x4(hl2ss_frames(pose_payload=b"pose-evidence"))

        self.assertEqual(display_mapping(), result)
        self.assertEqual([b"pose-evidence"], module.payloads)
        self.assertIs(
            field_session_inputs.hl2ss_stream.FIELD_HL2SS_STREAM_SOURCE_TOKEN,
            provider.field_session_source_token,
        )

    def test_display_mapping_provider_rejects_missing_or_invalid_spatial_input(self) -> None:
        provider = field_session_inputs.HoloLensDisplayMappingProvider(
            w_pc_to_w_hl_matrix4x4=display_mapping(),
            spatial_input_module=SpatialInputModule(SpatialInput(valid_head_pose=False)),
        )

        with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "head pose"):
            provider.current_w_pc_to_w_hl_matrix4x4(hl2ss_frames())

        valid_provider = field_session_inputs.HoloLensDisplayMappingProvider(
            w_pc_to_w_hl_matrix4x4=display_mapping(),
            spatial_input_module=SpatialInputModule(SpatialInput(valid_head_pose=True)),
        )
        with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "POSE"):
            valid_provider.current_w_pc_to_w_hl_matrix4x4(hl2ss_frames()[:2])

        bad_mapping = display_mapping()
        bad_mapping[0][0] = True
        with self.assertRaisesRegex(field_session_inputs.FieldSessionInputError, "mapping"):
            field_session_inputs.HoloLensDisplayMappingProvider(
                w_pc_to_w_hl_matrix4x4=bad_mapping,
                spatial_input_module=SpatialInputModule(SpatialInput(valid_head_pose=True)),
            )


if __name__ == "__main__":
    unittest.main()
