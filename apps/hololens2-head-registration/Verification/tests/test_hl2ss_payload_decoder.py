from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
DECODER_PATH = ROOT / "RegistrationService" / "hl2ss_payload_decoder.py"
FIELD_INPUT_TEST_PATH = Path(__file__).resolve().with_name("test_field_session_inputs.py")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


hl2ss_payload_decoder = load_module("hl2ss_payload_decoder", DECODER_PATH)
field_input_helpers = load_module("payload_decoder_field_input_helpers", FIELD_INPUT_TEST_PATH)


class PvFrame:
    def __init__(self, image: object, focal_length: object, principal_point: object) -> None:
        self.image = image
        self.focal_length = focal_length
        self.principal_point = principal_point


class DepthPayload:
    def __init__(self, depth: object) -> None:
        self.depth = depth


class HL2SSModuleDouble:
    def __init__(
        self,
        *,
        focal_length: object = (8.0, 9.0),
        principal_point: object = (1.5, 1.0),
        image: object | None = None,
    ) -> None:
        self.focal_length = focal_length
        self.principal_point = principal_point
        self.image = image
        self.payloads: list[object] = []

    def unpack_pv(self, payload: object) -> PvFrame:
        self.payloads.append(payload)
        image = self.image if self.image is not None else payload[:-16]
        return PvFrame(
            image=image,
            focal_length=np.asarray(self.focal_length, dtype=np.float32),
            principal_point=np.asarray(self.principal_point, dtype=np.float32),
        )


class HL2SS3DcvModuleDouble:
    def __init__(self) -> None:
        self.calls: list[tuple[object, object]] = []

    def rm_depth_normalize(self, depth: object, scale: object) -> object:
        self.calls.append((depth, scale))
        return np.asarray(depth, dtype=np.float32) / np.asarray(scale, dtype=np.float32)


class DepthDecoderDouble:
    def __init__(self, result: object) -> None:
        self.result = result
        self.payloads: list[object] = []

    def decode(self, payload: object) -> object:
        self.payloads.append(payload)
        return self.result


class PvImageDecoderDouble:
    def __init__(self, image: object) -> None:
        self.image = image
        self.calls: list[tuple[object, object]] = []

    def decode(self, payload: object, image_format: object) -> object:
        self.calls.append((payload, image_format))
        return self.image


def bgr_image(width: int = 4, height: int = 3) -> np.ndarray:
    return np.arange(width * height * 3, dtype=np.uint8).reshape((height, width, 3))


def pv_payload() -> bytes:
    image = b"encoded-pv-image"
    focal = np.asarray([8.0, 9.0], dtype=np.float32).tobytes()
    principal = np.asarray([1.5, 1.0], dtype=np.float32).tobytes()
    return image + focal + principal


def decoder_config(**overrides: object) -> object:
    values = {
        "hl2ss_module": HL2SSModuleDouble(),
        "hl2ss_3dcv_module": HL2SS3DcvModuleDouble(),
        "pv_payload_mode": "DECODED",
        "depth_payload_mode": "DECODED",
        "depth_mode": "LONG_THROW",
        "pv_width": 4,
        "pv_height": 3,
        "depth_scale": 1000.0,
        "depth_intrinsics": field_input_helpers.field_session_inputs.point_cloud.CameraIntrinsics(
            width=4,
            height=3,
            fx=8.0,
            fy=9.0,
            cx=1.5,
            cy=1.0,
        ),
        "depth_decoder": DepthDecoderDouble(
            DepthPayload(np.full((3, 4), 1000, dtype=np.uint16))
        ),
        "pv_image_decoder": None,
    }
    values.update(overrides)
    return hl2ss_payload_decoder.HoloLensPayloadDecoderConfig(**values)


class HL2SSPayloadDecoderTests(unittest.TestCase):
    def test_decoder_accepts_decoded_hl2ss_objects_without_redecoding(self) -> None:
        hl2ss_module = HL2SSModuleDouble(focal_length=(-8.0, 9.0), principal_point=(1.5, 1.0))
        depth_tools = HL2SS3DcvModuleDouble()
        depth_decoder = DepthDecoderDouble(DepthPayload(np.full((3, 4), 1000, dtype=np.uint16)))
        decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
            decoder_config(
                hl2ss_module=hl2ss_module,
                hl2ss_3dcv_module=depth_tools,
                depth_decoder=depth_decoder,
            )
        )
        frames = field_input_helpers.hl2ss_frames(
            rgb_payload=PvFrame(
                image=bgr_image(),
                focal_length=np.asarray([-8.0, 9.0], dtype=np.float32),
                principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
            ),
            depth_payload=DepthPayload(np.full((3, 4), 1000, dtype=np.uint16)),
        )

        decoded = decoder.decode(rgb_frame=frames[0], depth_frame=frames[1])

        self.assertEqual((3, 4, 3), decoded.frame_bgr.shape)
        self.assertEqual("uint8", str(decoded.frame_bgr.dtype))
        self.assertEqual([[8.0, 0.0, 1.5], [0.0, 9.0, 1.0], [0.0, 0.0, 1.0]], decoded.camera_matrix)
        self.assertEqual(1.0, decoded.depth_m[0][0])
        self.assertEqual([], hl2ss_module.payloads)
        self.assertEqual([], depth_decoder.payloads)
        self.assertEqual(1, len(depth_tools.calls))

    def test_decoder_converts_explicit_raw_pv_and_raw_long_throw_depth(self) -> None:
        pv_image_decoder = PvImageDecoderDouble(bgr_image())
        depth_decoder = DepthDecoderDouble(DepthPayload(np.full((3, 4), 1000, dtype=np.uint16)))
        hl2ss_module = HL2SSModuleDouble(focal_length=(-8.0, 9.0), principal_point=(1.5, 1.0))
        decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
            decoder_config(
                hl2ss_module=hl2ss_module,
                pv_payload_mode="RAW_PACKED",
                depth_payload_mode="RAW_LONG_THROW",
                depth_mode="LONG_THROW",
                pv_image_decoder=pv_image_decoder,
                depth_decoder=depth_decoder,
            )
        )
        frames = field_input_helpers.hl2ss_frames(
            rgb_payload=pv_payload(),
            depth_payload=b"depth-payload",
        )

        decoded = decoder.decode(rgb_frame=frames[0], depth_frame=frames[1])

        self.assertEqual([[8.0, 0.0, 1.5], [0.0, 9.0, 1.0], [0.0, 0.0, 1.0]], decoded.camera_matrix)
        self.assertEqual(1, len(hl2ss_module.payloads))
        self.assertEqual([(b"encoded-pv-image", "bgr24")], pv_image_decoder.calls)
        self.assertEqual([b"depth-payload"], depth_decoder.payloads)

    def test_decoder_accepts_calibration_normalization_scale_grid(self) -> None:
        scale_grid = np.asarray(
            [
                [1000.0, 400.0, 800.0, 1600.0],
                [500.0, 250.0, 125.0, 1000.0],
                [2000.0, 1000.0, 500.0, 250.0],
            ],
            dtype=np.float32,
        )
        depth_grid = np.asarray(
            [
                [1000, 800, 400, 1600],
                [250, 500, 125, 2000],
                [2000, 500, 1000, 750],
            ],
            dtype=np.uint16,
        )
        depth_tools = HL2SS3DcvModuleDouble()
        decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
            decoder_config(depth_scale=scale_grid, hl2ss_3dcv_module=depth_tools)
        )
        frames = field_input_helpers.hl2ss_frames(
            rgb_payload=PvFrame(
                image=bgr_image(),
                focal_length=np.asarray([8.0, 9.0], dtype=np.float32),
                principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
            ),
            depth_payload=DepthPayload(depth_grid),
        )

        decoded = decoder.decode(rgb_frame=frames[0], depth_frame=frames[1])

        self.assertEqual(1.0, decoded.depth_m[0][0])
        self.assertEqual(2.0, decoded.depth_m[0][1])
        self.assertTrue(np.array_equal(scale_grid, depth_tools.calls[0][1]))

    def test_decoder_rejects_missing_upstream_functions(self) -> None:
        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "unpack_pv"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(
                    hl2ss_module=object(),
                    pv_payload_mode="RAW_PACKED",
                    pv_image_decoder=PvImageDecoderDouble(bgr_image()),
                )
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "rm_depth_normalize"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(hl2ss_3dcv_module=object())
            )

    def test_decoder_rejects_invalid_pv_and_depth_evidence(self) -> None:
        decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(decoder_config())
        frames = field_input_helpers.hl2ss_frames(rgb_payload=b"too-short", depth_payload=b"depth")

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "decoded PV"):
            decoder.decode(rgb_frame=frames[0], depth_frame=frames[1])

        bad_focal_decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
            decoder_config(hl2ss_module=HL2SSModuleDouble(focal_length=(0.0, 9.0)))
        )
        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "focal"):
            bad_focal_decoder.decode(
                rgb_frame=field_input_helpers.hl2ss_frames(
                    rgb_payload=PvFrame(
                        image=bgr_image(),
                        focal_length=np.asarray([0.0, 9.0], dtype=np.float32),
                        principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
                    )
                )[0],
                depth_frame=field_input_helpers.hl2ss_frames(
                    depth_payload=DepthPayload(np.full((3, 4), 1000, dtype=np.uint16))
                )[1],
            )

        bad_intrinsics_decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(decoder_config())
        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "float32"):
            bad_intrinsics_decoder.decode(
                rgb_frame=field_input_helpers.hl2ss_frames(
                    rgb_payload=PvFrame(
                        image=bgr_image(),
                        focal_length=[8.0, 9.0],
                        principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
                    )
                )[0],
                depth_frame=field_input_helpers.hl2ss_frames(
                    depth_payload=DepthPayload(np.full((3, 4), 1000, dtype=np.uint16))
                )[1],
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "depth decoder"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(depth_payload_mode="RAW_LONG_THROW", depth_decoder=None)
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "depth decoder"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(depth_payload_mode="RAW_AHAT", depth_mode="AHAT", depth_decoder=None)
            )

        negative_depth_decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(
            decoder_config(
                depth_decoder=DepthDecoderDouble(DepthPayload(np.full((3, 4), -1, dtype=np.int16)))
            )
        )
        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "depth values"):
            negative_depth_decoder.decode(
                rgb_frame=field_input_helpers.hl2ss_frames(
                    rgb_payload=PvFrame(
                        image=bgr_image(),
                        focal_length=np.asarray([8.0, 9.0], dtype=np.float32),
                        principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
                    )
                )[0],
                depth_frame=field_input_helpers.hl2ss_frames(
                    depth_payload=DepthPayload(np.full((3, 4), -1, dtype=np.int16))
                )[1],
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "PV image decoder"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(pv_payload_mode="RAW_PACKED", pv_image_decoder=None)
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "depth mode"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(depth_payload_mode="RAW_LONG_THROW", depth_mode="AHAT")
            )

        with self.assertRaisesRegex(hl2ss_payload_decoder.HL2SSPayloadDecodeError, "AHAT"):
            hl2ss_payload_decoder.HL2SSPayloadDecoder(
                decoder_config(depth_payload_mode="RAW_AHAT", depth_mode="LONG_THROW")
            )

    def test_field_session_builder_uses_decoder_output_and_dynamic_camera_matrix(self) -> None:
        decoder = hl2ss_payload_decoder.HL2SSPayloadDecoder(decoder_config())
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            landmark_provider = field_input_helpers.LandmarkProvider()
            builder = field_input_helpers.field_session_inputs.HoloLensFrameInputBuilder(
                field_input_helpers.builder_config(
                    root,
                    payload_decoder=decoder,
                    depth_intrinsics=None,
                    camera_matrix=None,
                    landmark_provider=landmark_provider,
                    min_depth_points=12,
                )
            )
            frames = field_input_helpers.hl2ss_frames(
                rgb_payload=PvFrame(
                    image=bgr_image(),
                    focal_length=np.asarray([8.0, 9.0], dtype=np.float32),
                    principal_point=np.asarray([1.5, 1.0], dtype=np.float32),
                ),
                depth_payload=DepthPayload(np.full((3, 4), 1000, dtype=np.uint16)),
            )

            pipeline_input = builder.build(frames)

        self.assertEqual([[8.0, 0.0, 1.5], [0.0, 9.0, 1.0], [0.0, 0.0, 1.0]], pipeline_input.camera_matrix)
        self.assertEqual(1.0, pipeline_input.depth_m[0][0])
        self.assertEqual(1, len(landmark_provider.calls))
        self.assertEqual((3, 4, 3), landmark_provider.calls[0][0].shape)


if __name__ == "__main__":
    unittest.main()
