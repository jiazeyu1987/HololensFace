from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
CALIBRATION_PATH = ROOT / "RegistrationService" / "hl2ss_calibration.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


hl2ss_calibration = load_module("hl2ss_calibration", CALIBRATION_PATH)


class StreamPort:
    RM_DEPTH_AHAT = 3804
    RM_DEPTH_LONGTHROW = 3805


class ParametersAhat:
    WIDTH = 4
    HEIGHT = 3
    FACTOR = 4


class ParametersAhatWithoutFactor:
    WIDTH = 4
    HEIGHT = 3


class ParametersLongThrow:
    WIDTH = 4
    HEIGHT = 3


class HL2SSModuleDouble:
    StreamPort = StreamPort
    Parameters_RM_DEPTH_AHAT = ParametersAhat
    Parameters_RM_DEPTH_LONGTHROW = ParametersLongThrow

    def get_port_name(self, port: int) -> str:
        if port == StreamPort.RM_DEPTH_AHAT:
            return "rm_depth_ahat"
        if port == StreamPort.RM_DEPTH_LONGTHROW:
            return "rm_depth_longthrow"
        raise ValueError("unknown port")


class HL2SSModuleWithoutAhatFactor(HL2SSModuleDouble):
    Parameters_RM_DEPTH_AHAT = ParametersAhatWithoutFactor


class HL2SS3DcvModuleDouble:
    def __init__(self, calibration: object, *, scale_grid: object | None = None) -> None:
        self.calibration = calibration
        self.scale_grid = scale_grid
        self.load_calls: list[tuple[int, str]] = []
        self.ray_calls: list[tuple[object, object]] = []

    def _load_calibration_rm(self, port: int, path: str) -> object:
        self.load_calls.append((port, path))
        return self.calibration

    def rm_depth_compute_rays(self, uv2xy: object, depth_scale: object) -> tuple[object, object]:
        self.ray_calls.append((uv2xy, depth_scale))
        rays = np.dstack((uv2xy[:, :, 0], uv2xy[:, :, 1], np.ones(uv2xy.shape[:2], dtype=np.float32)))
        scale = self.scale_grid if self.scale_grid is not None else np.linalg.norm(rays, axis=2) * float(depth_scale)
        return rays, scale


class FailingCalibrationLoader:
    def _load_calibration_rm(self, port: int, path: str) -> object:
        raise RuntimeError("binary size mismatch")

    def rm_depth_compute_rays(self, uv2xy: object, depth_scale: object) -> tuple[object, object]:
        raise AssertionError("rays must not be computed after load failure")


class Calibration:
    def __init__(
        self,
        *,
        width: int = 4,
        height: int = 3,
        scale: object = np.asarray([1000.0], dtype=np.float32),
        intrinsics: object | None = None,
        extrinsics: object | None = None,
        uv2xy: object | None = None,
        undistort_map: object | None = None,
    ) -> None:
        self.uv2xy = uv2xy if uv2xy is not None else self._uv2xy(width, height)
        self.extrinsics = extrinsics if extrinsics is not None else np.eye(4, dtype=np.float32)
        self.scale = scale
        self.undistort_map = undistort_map if undistort_map is not None else np.zeros((height, width, 2), dtype=np.float32)
        self.intrinsics = intrinsics if intrinsics is not None else np.asarray(
            [
                [10.0, 0.0, 0.0, 0.0],
                [0.0, 11.0, 0.0, 0.0],
                [1.5, 1.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
            dtype=np.float32,
        )

    def _uv2xy(self, width: int, height: int) -> np.ndarray:
        uv2xy = np.zeros((height, width, 2), dtype=np.float32)
        uv2xy[0, 0, 0] = 3.0
        uv2xy[0, 0, 1] = 4.0
        return uv2xy


def write_calibration_files(root: Path, port_name: str, *, include_alias: bool = False) -> Path:
    directory = root / port_name
    directory.mkdir(parents=True)
    for name in ("uv2xy.bin", "extrinsics.bin", "scale.bin", "undistort_map.bin", "intrinsics.bin"):
        (directory / name).write_bytes(b"calibration")
    if include_alias:
        (directory / "alias.bin").write_bytes(b"calibration")
    return directory


def config(root: Path, *, depth_mode: str = "LONG_THROW", module: object | None = None) -> object:
    return hl2ss_calibration.HL2SSDepthCalibrationConfig(
        hl2ss_module=HL2SSModuleDouble(),
        hl2ss_3dcv_module=module or HL2SS3DcvModuleDouble(Calibration()),
        calibration_root=root,
        depth_mode=depth_mode,
    )


class HL2SSCalibrationTests(unittest.TestCase):
    def test_long_throw_calibration_loads_local_files_and_builds_decoder_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            expected_directory = write_calibration_files(root, "rm_depth_longthrow")
            calibration = Calibration()
            tools = HL2SS3DcvModuleDouble(calibration)

            evidence = hl2ss_calibration.load_depth_calibration_for_decoder(
                config(root, module=tools)
            )

        self.assertEqual("LONG_THROW", evidence.depth_mode)
        self.assertEqual(4, evidence.depth_intrinsics.width)
        self.assertEqual(3, evidence.depth_intrinsics.height)
        self.assertEqual(10.0, evidence.depth_intrinsics.fx)
        self.assertEqual(11.0, evidence.depth_intrinsics.fy)
        self.assertEqual(1.5, evidence.depth_intrinsics.cx)
        self.assertEqual(1.0, evidence.depth_intrinsics.cy)
        self.assertEqual((StreamPort.RM_DEPTH_LONGTHROW, str(expected_directory)), tools.load_calls[0])
        self.assertEqual(1000.0, float(tools.ray_calls[0][1]))
        self.assertAlmostEqual(np.sqrt(26.0) * 1000.0, evidence.normalization_scale[0][0], places=4)

    def test_ahat_calibration_uses_factor_adjusted_scale_and_requires_alias_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            expected_directory = write_calibration_files(root, "rm_depth_ahat", include_alias=True)
            calibration = Calibration()
            tools = HL2SS3DcvModuleDouble(calibration)

            evidence = hl2ss_calibration.load_depth_calibration_for_decoder(
                config(root, depth_mode="AHAT", module=tools)
            )

        self.assertEqual("AHAT", evidence.depth_mode)
        self.assertEqual((StreamPort.RM_DEPTH_AHAT, str(expected_directory)), tools.load_calls[0])
        self.assertEqual(250.0, float(tools.ray_calls[0][1]))
        self.assertAlmostEqual(np.sqrt(26.0) * 250.0, evidence.normalization_scale[0][0], places=4)

        with tempfile.TemporaryDirectory() as missing_alias_dir:
            missing_root = Path(missing_alias_dir)
            write_calibration_files(missing_root, "rm_depth_ahat", include_alias=False)
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "alias"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(missing_root, depth_mode="AHAT", module=tools)
                )

        with tempfile.TemporaryDirectory() as missing_factor_dir:
            missing_factor_root = Path(missing_factor_dir)
            write_calibration_files(missing_factor_root, "rm_depth_ahat", include_alias=True)
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "AHAT factor"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    hl2ss_calibration.HL2SSDepthCalibrationConfig(
                        hl2ss_module=HL2SSModuleWithoutAhatFactor(),
                        hl2ss_3dcv_module=tools,
                        calibration_root=missing_factor_root,
                        depth_mode="AHAT",
                    )
                )

    def test_calibration_rejects_missing_files_and_invalid_matrices(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "calibration files"):
                hl2ss_calibration.load_depth_calibration_for_decoder(config(root))

            write_calibration_files(root, "rm_depth_longthrow")
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "binary size mismatch"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(root, module=FailingCalibrationLoader())
                )

            bad_intrinsics = np.eye(4, dtype=np.float32)
            bad_intrinsics[0, 0] = 0.0
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "intrinsics"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(root, module=HL2SS3DcvModuleDouble(Calibration(intrinsics=bad_intrinsics)))
                )

            bad_extrinsics = np.eye(4, dtype=np.float32)
            bad_extrinsics[3, 3] = 0.0
            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "extrinsics"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(root, module=HL2SS3DcvModuleDouble(Calibration(extrinsics=bad_extrinsics)))
                )

    def test_calibration_rejects_invalid_scale_and_ray_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            write_calibration_files(root, "rm_depth_longthrow")

            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "scale"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(root, module=HL2SS3DcvModuleDouble(Calibration(scale=np.asarray([0.0], dtype=np.float32))))
                )

            with self.assertRaisesRegex(hl2ss_calibration.HL2SSCalibrationError, "normalization scale"):
                hl2ss_calibration.load_depth_calibration_for_decoder(
                    config(
                        root,
                        module=HL2SS3DcvModuleDouble(
                            Calibration(),
                            scale_grid=np.full((2, 4), 1000.0, dtype=np.float32),
                        ),
                    )
                )


if __name__ == "__main__":
    unittest.main()
