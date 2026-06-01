from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
ASSEMBLY_PATH = ROOT / "RegistrationService" / "field_session_assembly.py"
SESSION_RUNNER_PATH = ROOT / "RegistrationService" / "session_runner.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


field_session_assembly = load_module("field_session_assembly", ASSEMBLY_PATH)
session_runner = load_module("field_session_assembly_runner_contract", SESSION_RUNNER_PATH)


class StreamPort:
    PERSONAL_VIDEO = 3810
    RM_DEPTH_AHAT = 3804
    RM_DEPTH_LONGTHROW = 3805
    SPATIAL_INPUT = 3812


class ChunkSize:
    PERSONAL_VIDEO = 1
    RM_DEPTH_AHAT = 1
    RM_DEPTH_LONGTHROW = 1
    SPATIAL_INPUT = 1


class StreamMode:
    MODE_1 = 1


class VideoProfile:
    H265_MAIN = 1


class PngFilterMode:
    Paeth = 1


class ParametersAhat:
    WIDTH = 4
    HEIGHT = 3
    FPS = 45
    FACTOR = 4


class ParametersLongThrow:
    WIDTH = 4
    HEIGHT = 3
    FPS = 5


class HL2SSModule:
    StreamPort = StreamPort
    ChunkSize = ChunkSize
    StreamMode = StreamMode
    VideoProfile = VideoProfile
    PngFilterMode = PngFilterMode
    Parameters_RM_DEPTH_AHAT = ParametersAhat
    Parameters_RM_DEPTH_LONGTHROW = ParametersLongThrow

    def get_port_name(self, port: int) -> str:
        if port == StreamPort.RM_DEPTH_AHAT:
            return "rm_depth_ahat"
        if port == StreamPort.RM_DEPTH_LONGTHROW:
            return "rm_depth_longthrow"
        raise ValueError("unknown port")

    def unpack_si(self, payload: object) -> object:
        return payload


class Producer:
    def configure_pv(self, *args) -> None:
        pass

    def configure_rm_depth_ahat(self, *args) -> None:
        pass

    def configure_rm_depth_longthrow(self, *args) -> None:
        pass

    def configure_si(self, *args) -> None:
        pass


class HL2SSMPModule:
    def producer(self) -> Producer:
        return Producer()


class ModuleLoader:
    def __init__(self) -> None:
        self.calls: list[Path] = []

    def load(self, upstream_root: Path) -> object:
        self.calls.append(upstream_root)
        return field_session_assembly.hl2ss_stream.HL2SSModuleBundle(
            hl2ss=HL2SSModule(),
            hl2ss_mp=HL2SSMPModule(),
        )


class Calibration:
    uv2xy = np.zeros((3, 4, 2), dtype=np.float32)
    extrinsics = np.eye(4, dtype=np.float32)
    scale = np.asarray([1000.0], dtype=np.float32)
    undistort_map = np.zeros((3, 4, 2), dtype=np.float32)
    intrinsics = np.asarray(
        [
            [10.0, 0.0, 0.0, 0.0],
            [0.0, 11.0, 0.0, 0.0],
            [1.5, 1.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


class HL2SS3DcvModule:
    def __init__(self) -> None:
        self.load_calls: list[tuple[int, str]] = []

    def _load_calibration_rm(self, port: int, path: str) -> Calibration:
        self.load_calls.append((port, path))
        return Calibration()

    def rm_depth_compute_rays(self, uv2xy: object, scale: object) -> tuple[object, object]:
        return uv2xy, np.ones((3, 4), dtype=np.float32) * float(scale)

    def rm_depth_normalize(self, depth: object, scale: object) -> object:
        return depth


class HL2SS3DcvLoader:
    def __init__(self) -> None:
        self.module = HL2SS3DcvModule()
        self.calls: list[Path] = []

    def load(self, upstream_root: Path) -> HL2SS3DcvModule:
        self.calls.append(upstream_root)
        return self.module


class PreflightProbe:
    def __init__(self, existing_paths: set[str], directory_paths: set[str] | None = None) -> None:
        self.existing_paths = existing_paths
        self.directory_paths = directory_paths or existing_paths

    def unity_editor_exists(self) -> bool:
        return True

    def visual_studio_uwp_exists(self) -> bool:
        return True

    def command_exists(self, command: str) -> bool:
        return command == "cmake"

    def conda_exists(self) -> bool:
        return True

    def active_conda_environment(self) -> bool:
        return True

    def current_python_version(self) -> tuple[int, int, int]:
        return (3, 9, 16)

    def python_module_exists(self, module_name: str) -> bool:
        return True

    def path_exists(self, path: str | Path) -> bool:
        return str(path) in self.existing_paths

    def directory_exists(self, path: str | Path) -> bool:
        return str(path) in self.directory_paths

    def git_head(self, path: str | Path) -> str | None:
        return "locked"

    def facemark_model_loads(self, path: str | Path) -> bool:
        return str(path) in self.existing_paths

    def environment_variable_exists(self, name: str) -> bool:
        return name == "HL2_DEVICE_PORTAL_PASSWORD"


class LoadedDnnNet:
    pass


class LoadedFacemark:
    def loadModel(self, path: str) -> None:
        self.loaded_model = path

    def fit(self, frame_bgr: object, faces: object) -> tuple[bool, object]:
        raise AssertionError("field-session assembly must not run facemark")


class Cv2Face:
    def createFacemarkLBF(self) -> LoadedFacemark:
        return LoadedFacemark()


class Cv2Dnn:
    def __init__(self) -> None:
        self.read_calls: list[tuple[str, str]] = []

    def readNetFromCaffe(self, config_path: str, model_path: str) -> LoadedDnnNet:
        self.read_calls.append((config_path, model_path))
        return LoadedDnnNet()


class Cv2Module:
    def __init__(self) -> None:
        self.dnn = Cv2Dnn()
        self.face = Cv2Face()


def write_viewer_files(upstream: Path) -> None:
    viewer = upstream / "viewer"
    viewer.mkdir(parents=True)
    (viewer / "hl2ss.py").write_text("# selected hl2ss\n", encoding="utf-8")
    (viewer / "hl2ss_mp.py").write_text("# selected hl2ss_mp\n", encoding="utf-8")


def write_calibration_files(root: Path) -> Path:
    calibration_root = root / "calibration"
    depth_dir = calibration_root / "rm_depth_ahat"
    depth_dir.mkdir(parents=True)
    for filename in ("uv2xy.bin", "extrinsics.bin", "scale.bin", "alias.bin", "undistort_map.bin", "intrinsics.bin"):
        (depth_dir / filename).write_bytes(b"calibration")
    return calibration_root


def write_landmark_map(root: Path) -> Path:
    path = root / "head_landmarks.json"
    path.write_text(
        json.dumps(
            {
                "source": "opencv_lbf_68",
                "unit": "m",
                "coordinate_frame": "MODEL",
                "landmarks": [
                    {"index": 0, "model_point_m": [0.0, 0.0, 0.0]},
                    {"index": 1, "model_point_m": [0.01, 0.0, 0.0]},
                    {"index": 2, "model_point_m": [0.0, 0.01, 0.0]},
                    {"index": 3, "model_point_m": [0.0, 0.0, 0.01]},
                    {"index": 4, "model_point_m": [0.01, 0.01, 0.0]},
                    {"index": 5, "model_point_m": [0.01, 0.0, 0.01]},
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def write_head_model_metadata(root: Path, model: Path) -> Path:
    metadata = root / "subject_head.metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "asset_path": str(model),
                "unit": "m",
                "orientation": "RAS",
                "coordinate_frame": "MODEL",
                "scale_to_m": 1.0,
                "source": "subject scan",
            }
        ),
        encoding="utf-8",
    )
    return metadata


def write_recording_manifest(root: Path, model: Path) -> Path:
    manifest_dir = root / "recording"
    manifest_dir.mkdir()
    for child in ("rgb", "depth", "pose"):
        stream_dir = manifest_dir / child
        stream_dir.mkdir()
        (stream_dir / "index.json").write_text("[]", encoding="utf-8")
    model_ref = manifest_dir / "models" / model.name
    model_ref.parent.mkdir()
    model_ref.write_text(model.read_text(encoding="utf-8"), encoding="utf-8")
    manifest = manifest_dir / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "session_id": "field-001",
                "capture_type": "real_hololens2",
                "markerless": True,
                "uses_marker_points": False,
                "device": {
                    "model": "HoloLens 2",
                    "research_mode": True,
                    "developer_mode": True,
                    "depth_modes": ["AHAT"],
                },
                "environment": {
                    "location_type": "outdoor",
                    "distance_m": 1.0,
                    "illumination": "overcast daylight",
                    "occlusion": "none",
                    "subject_posture": "standing",
                },
                "streams": {
                    "rgb": {"path": "rgb/index.json", "frame_count": 3},
                    "depth": {"path": "depth/index.json", "frame_count": 3, "unit": "m"},
                    "pose": {"path": "pose/index.json", "frame_count": 3},
                },
                "head_model": {"path": f"models/{model.name}", "unit": "m", "orientation": "RAS"},
                "evidence": {"operator": "research-tech", "recorded_at": "2026-06-01T08:00:00+08:00"},
            }
        ),
        encoding="utf-8",
    )
    return manifest


def write_config(root: Path) -> tuple[Path, set[str]]:
    upstream = root / "HL2SS-Depth-Registration"
    write_viewer_files(upstream)
    calibration_root = write_calibration_files(root)
    detector_model = root / "face.caffemodel"
    detector_config = root / "deploy.prototxt"
    facemark_model = root / "lbfmodel.yaml"
    head_model = root / "subject_head.ply"
    for path, content in (
        (detector_model, "model"),
        (detector_config, "config"),
        (facemark_model, "facemark"),
        (head_model, "ply\n"),
    ):
        path.write_text(content, encoding="utf-8")
    metadata = write_head_model_metadata(root, head_model)
    landmark_map = write_landmark_map(root)
    manifest = write_recording_manifest(root, head_model)
    session_dir = root / "session"
    session_dir.mkdir()
    config = root / "prereqs.json"
    config.write_text(
        json.dumps(
            {
                "hololens": {
                    "ip": "192.168.1.100",
                    "developer_mode": True,
                    "research_mode": True,
                    "certificate_trusted": True,
                },
                "device_portal": {
                    "url": "https://192.168.1.100",
                    "username": "operator",
                    "password_env": "HL2_DEVICE_PORTAL_PASSWORD",
                    "package_family_name": "DrMa.MarkerlessHeadRegistration_abc",
                    "app_id": "App",
                    "process_image_name": "MarkerlessHeadRegistration.exe",
                    "install_poll_count": 20,
                },
                "upstream": {"hl2ss_depth_registration_path": str(upstream)},
                "calibration": {"depth_root": str(calibration_root)},
                "streams": {
                    "depth_mode": "AHAT",
                    "rgb_source": "PV",
                    "buffer_elements": 60,
                    "pv": {
                        "width": 1280,
                        "height": 720,
                        "framerate": 30,
                        "bitrate": 5000000,
                        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
                    },
                    "ahat_bitrate": 8000000,
                    "decoded_format": "bgr24",
                },
                "payloads": {"pv_payload_mode": "DECODED", "depth_payload_mode": "DECODED"},
                "detectors": {
                    "head_roi_model_path": str(detector_model),
                    "head_roi_config_path": str(detector_config),
                    "head_roi_detector_name": "opencv_dnn_face_head",
                    "input_width": 300,
                    "input_height": 300,
                    "scale_factor": 1.0,
                    "mean_bgr": [104.0, 177.0, 123.0],
                    "head_margin_ratio": 0.15,
                },
                "landmarks": {
                    "provider": "opencv_lbf_68",
                    "facemark_model_path": str(facemark_model),
                },
                "assets": {
                    "head_model_path": str(head_model),
                    "head_model_metadata_path": str(metadata),
                    "head_model_landmark_map_path": str(landmark_map),
                    "head_model_unit": "m",
                    "head_model_orientation": "RAS",
                },
                "registration": {
                    "transform_age_ms": 120,
                    "consecutive_pass_frames": 3,
                    "min_depth_points": 1500,
                    "min_model_vertices": 1500,
                    "max_correspondence_distance_m": 0.05,
                    "max_iteration": 40,
                },
                "unity": {"host": "127.0.0.1", "port": 9001, "connect_timeout_s": 0.25},
                "display": {
                    "w_pc_to_w_hl_matrix4x4": [
                        [1.0, 0.0, 0.0, 1.0],
                        [0.0, 1.0, 0.0, 2.0],
                        [0.0, 0.0, 1.0, 3.0],
                        [0.0, 0.0, 0.0, 1.0],
                    ]
                },
                "session": {
                    "session_id": "field-001",
                    "output_dir": str(session_dir),
                    "started_at": "2026-06-01T08:00:00+08:00",
                },
                "test_data": {"outdoor_recording_manifest": str(manifest)},
            }
        ),
        encoding="utf-8",
    )
    existing = {
        str(upstream),
        str(calibration_root),
        str(calibration_root / "rm_depth_ahat" / "uv2xy.bin"),
        str(calibration_root / "rm_depth_ahat" / "extrinsics.bin"),
        str(calibration_root / "rm_depth_ahat" / "scale.bin"),
        str(calibration_root / "rm_depth_ahat" / "alias.bin"),
        str(calibration_root / "rm_depth_ahat" / "undistort_map.bin"),
        str(calibration_root / "rm_depth_ahat" / "intrinsics.bin"),
        str(detector_model),
        str(detector_config),
        str(facemark_model),
        str(head_model),
        str(metadata),
        str(landmark_map),
        str(manifest),
        str(session_dir),
    }
    return config, existing


def manual_initial_pose_record() -> object:
    evidence = field_session_assembly.field_session_inputs.registration_pipeline.solve_pnp.initial_pose.InitialPoseEvidence(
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
    return field_session_assembly.field_session_inputs.registration_pipeline._manual_initial_pose(evidence)


class ManualInitialPoseReceiverDouble:
    def __init__(self, record: object) -> None:
        self.record = record
        self.calls = 0

    def receive_once(self) -> object:
        self.calls += 1
        return self.record


class FieldSessionAssemblyTests(unittest.TestCase):
    def test_builds_field_session_components_from_explicit_prereq_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()
            cv2_module = Cv2Module()

            components = field_session_assembly.build_field_session_components_from_prereq_config(
                config_path=config_path,
                preflight_probe=PreflightProbe(existing),
                lock_path=None,
                hl2ss_module_loader=module_loader.load,
                hl2ss_3dcv_loader=calibration_loader.load,
                cv2_module=cv2_module,
            )

        self.assertEqual("UnitBoundary", components.evidence_mode)
        self.assertIsInstance(components.service_app, field_session_assembly.service.RegistrationService)
        self.assertIsInstance(components.stream_session, field_session_assembly.hl2ss_stream.HL2SSStreamSession)
        self.assertIsInstance(components.frame_input_builder, field_session_assembly.field_session_inputs.HoloLensFrameInputBuilder)
        self.assertIsInstance(components.display_mapping_provider, field_session_assembly.field_session_inputs.HoloLensDisplayMappingProvider)
        self.assertIsInstance(components.unity_sender, field_session_assembly.unity_transport.UnityTcpSender)
        self.assertIsInstance(components.evidence_writer, field_session_assembly.session_evidence.SessionEvidenceWriter)
        self.assertIsInstance(components.service_app, session_runner.service.RegistrationService)
        self.assertIsInstance(components.stream_session, session_runner.hl2ss_stream.HL2SSStreamSession)
        self.assertIsInstance(components.frame_input_builder, session_runner.field_session_inputs.HoloLensFrameInputBuilder)
        self.assertIsInstance(
            components.display_mapping_provider,
            session_runner.field_session_inputs.HoloLensDisplayMappingProvider,
        )
        self.assertIsInstance(components.unity_sender, session_runner.unity_display_adapter.unity_transport.UnityTcpSender)
        self.assertIsInstance(components.evidence_writer, session_runner.session_evidence.SessionEvidenceWriter)
        self.assertEqual("field-001", components.depth_metrics_recorder.session_id)
        self.assertEqual("127.0.0.1", components.unity_sender.config.host)
        self.assertEqual(9001, components.unity_sender.config.port)
        self.assertEqual("field-001", components.evidence_writer.session_id)
        self.assertEqual("AHAT", components.stream_session.config.depth_mode)
        self.assertIsNotNone(components.frame_input_builder.config.payload_decoder)
        self.assertEqual([(str(config_path.parent / "deploy.prototxt"), str(config_path.parent / "face.caffemodel"))], cv2_module.dnn.read_calls)
        self.assertEqual([config_path.parent / "HL2SS-Depth-Registration"], module_loader.calls)
        self.assertEqual([config_path.parent / "HL2SS-Depth-Registration"], calibration_loader.calls)

    def test_assembly_passes_explicit_manual_initial_pose_from_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["initial_pose"] = {
                "mode": "ManualCoarseAlignment",
                "operator_id": "operator-01",
                "manual_reason": "PnP landmarks not reliable in outdoor glare",
                "matrix4x4": [
                    [1.0, 0.0, 0.0, 0.03],
                    [0.0, 1.0, 0.0, 0.04],
                    [0.0, 0.0, 1.0, 0.95],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                "timestamp_ms": 2400,
                "reprojection_error_px": 4.0,
                "marker_points_used": False,
            }
            config_path.write_text(json.dumps(data), encoding="utf-8")

            components = field_session_assembly.build_field_session_components_from_prereq_config(
                config_path=config_path,
                preflight_probe=PreflightProbe(existing),
                lock_path=None,
                hl2ss_module_loader=ModuleLoader().load,
                hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                cv2_module=Cv2Module(),
            )

        manual_pose = components.frame_input_builder.config.manual_initial_pose
        self.assertEqual("ManualCoarseAlignment", manual_pose.mode)
        self.assertEqual("operator-01", manual_pose.operator_id)
        self.assertFalse(manual_pose.marker_points_used)

    def test_assembly_receives_manual_initial_pose_from_tcp_when_selected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "manual_tcp"
            data["manual_initial_pose_transport"] = {
                "listen_host": "0.0.0.0",
                "pc_host": "192.168.1.10",
                "pc_port": 38110,
                "connect_timeout_s": 0.5,
                "receive_timeout_s": 30.0,
                "max_payload_bytes": 4096,
            }
            config_path.write_text(json.dumps(data), encoding="utf-8")
            receiver = ManualInitialPoseReceiverDouble(manual_initial_pose_record())
            received_configs: list[object] = []

            def receiver_factory(config: object) -> ManualInitialPoseReceiverDouble:
                received_configs.append(config)
                return receiver

            components = field_session_assembly.build_field_session_components_from_prereq_config(
                config_path=config_path,
                preflight_probe=PreflightProbe(existing),
                lock_path=None,
                hl2ss_module_loader=ModuleLoader().load,
                hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                cv2_module=Cv2Module(),
                manual_initial_pose_receiver_factory=receiver_factory,
            )

        manual_pose = components.frame_input_builder.config.manual_initial_pose
        self.assertEqual("ManualCoarseAlignment", manual_pose.mode)
        self.assertEqual("operator-01", manual_pose.operator_id)
        self.assertEqual(1, receiver.calls)
        self.assertEqual(1, len(received_configs))
        self.assertEqual("0.0.0.0", received_configs[0].listen_host)
        self.assertEqual(38110, received_configs[0].port)
        self.assertEqual(30.0, received_configs[0].receive_timeout_s)
        self.assertEqual(4096, received_configs[0].max_payload_bytes)

    def test_assembly_requires_manual_tcp_max_payload_bytes_before_receive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "manual_tcp"
            data["manual_initial_pose_transport"] = {
                "listen_host": "0.0.0.0",
                "pc_host": "192.168.1.10",
                "pc_port": 38110,
                "connect_timeout_s": 0.5,
                "receive_timeout_s": 30.0,
            }
            config_path.write_text(json.dumps(data), encoding="utf-8")

            def receiver_factory(config: object) -> ManualInitialPoseReceiverDouble:
                raise AssertionError("manual TCP receiver started without required payload limit")

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "max_payload_bytes"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=module_loader.load,
                    hl2ss_3dcv_loader=calibration_loader.load,
                    cv2_module=Cv2Module(),
                    manual_initial_pose_receiver_factory=receiver_factory,
                )

        self.assertEqual([], module_loader.calls)
        self.assertEqual([], calibration_loader.calls)

    def test_assembly_does_not_start_manual_tcp_receiver_for_default_or_config_source(self) -> None:
        def receiver_factory(config: object) -> ManualInitialPoseReceiverDouble:
            raise AssertionError("manual TCP receiver must be selected explicitly")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)

            components = field_session_assembly.build_field_session_components_from_prereq_config(
                config_path=config_path,
                preflight_probe=PreflightProbe(existing),
                lock_path=None,
                hl2ss_module_loader=ModuleLoader().load,
                hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                cv2_module=Cv2Module(),
                manual_initial_pose_receiver_factory=receiver_factory,
            )

        self.assertIsNone(components.frame_input_builder.config.manual_initial_pose)

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "config"
            data["initial_pose"] = manual_initial_pose_record().to_dict()
            config_path.write_text(json.dumps(data), encoding="utf-8")

            components = field_session_assembly.build_field_session_components_from_prereq_config(
                config_path=config_path,
                preflight_probe=PreflightProbe(existing),
                lock_path=None,
                hl2ss_module_loader=ModuleLoader().load,
                hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                cv2_module=Cv2Module(),
                manual_initial_pose_receiver_factory=receiver_factory,
            )

        self.assertEqual("ManualCoarseAlignment", components.frame_input_builder.config.manual_initial_pose.mode)

    def test_assembly_rejects_manual_tcp_selection_without_transport_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "manual_tcp"
            config_path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "manual_initial_pose_transport"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=module_loader.load,
                    hl2ss_3dcv_loader=calibration_loader.load,
                    cv2_module=Cv2Module(),
                    manual_initial_pose_receiver_factory=lambda config: ManualInitialPoseReceiverDouble(
                        manual_initial_pose_record()
                    ),
                )

        self.assertEqual([], module_loader.calls)
        self.assertEqual([], calibration_loader.calls)

    def test_assembly_rejects_unknown_initial_pose_source_before_loading_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "auto"
            config_path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "initial_pose_source"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=module_loader.load,
                    hl2ss_3dcv_loader=calibration_loader.load,
                    cv2_module=Cv2Module(),
                )

        self.assertEqual([], module_loader.calls)
        self.assertEqual([], calibration_loader.calls)

    def test_assembly_rejects_ambiguous_static_and_tcp_manual_initial_pose_sources(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "manual_tcp"
            data["manual_initial_pose_transport"] = {
                "listen_host": "0.0.0.0",
                "pc_host": "192.168.1.10",
                "pc_port": 38110,
                "connect_timeout_s": 0.5,
                "receive_timeout_s": 30.0,
                "max_payload_bytes": 4096,
            }
            data["initial_pose"] = manual_initial_pose_record().to_dict()
            config_path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "initial_pose"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=ModuleLoader().load,
                    hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                    cv2_module=Cv2Module(),
                    manual_initial_pose_receiver_factory=lambda config: ManualInitialPoseReceiverDouble(
                        manual_initial_pose_record()
                    ),
                )

    def test_assembly_rejects_invalid_manual_tcp_record_before_frame_builder(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["registration"]["initial_pose_source"] = "manual_tcp"
            data["manual_initial_pose_transport"] = {
                "listen_host": "0.0.0.0",
                "pc_host": "192.168.1.10",
                "pc_port": 38110,
                "connect_timeout_s": 0.5,
                "receive_timeout_s": 30.0,
                "max_payload_bytes": 4096,
            }
            config_path.write_text(json.dumps(data), encoding="utf-8")
            invalid_record = field_session_assembly.field_session_inputs.registration_pipeline.solve_pnp.initial_pose.InitialPoseEvidence(
                mode="PnP",
                source_frame="MODEL",
                target_frame="W_PC",
                matrix4x4=[
                    [1.0, 0.0, 0.0, 0.03],
                    [0.0, 1.0, 0.0, 0.04],
                    [0.0, 0.0, 1.0, 0.95],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                timestamp_ms=2400,
                landmark_count=6,
                reprojection_error_px=4.0,
                marker_points_used=False,
            )

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "manual_initial_pose_transport"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=ModuleLoader().load,
                    hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                    cv2_module=Cv2Module(),
                    manual_initial_pose_receiver_factory=lambda config: ManualInitialPoseReceiverDouble(invalid_record),
                )

    def test_assembly_rejects_invalid_manual_initial_pose_config_before_runtime(self) -> None:
        cases = (
            {
                "mode": "ManualCoarseAlignment",
                "operator_id": "",
                "manual_reason": "",
                "matrix4x4": [[1.0]],
                "timestamp_ms": True,
                "reprojection_error_px": None,
                "marker_points_used": False,
            },
            {
                "mode": "ManualCoarseAlignment",
                "operator_id": "operator-01",
                "manual_reason": "PnP landmarks not reliable in outdoor glare",
                "matrix4x4": [
                    [1.0, 0.0, 0.0, 0.03],
                    [0.0, 1.0, 0.0, 0.04],
                    [0.0, 0.0, 1.0, 0.95],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                "timestamp_ms": 2400,
                "reprojection_error_px": 4.0,
                "marker_points_used": True,
            },
            {
                "mode": "ManualCoarseAlignment",
                "operator_id": "operator-01",
                "manual_reason": "PnP landmarks not reliable in outdoor glare",
                "matrix4x4": [
                    [1.0, 0.0, 0.0, 0.03],
                    [0.0, 1.0, 0.0, 0.04],
                    [0.0, 0.0, 1.0, 0.95],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                "timestamp_ms": 2400,
                "reprojection_error_px": float("nan"),
                "marker_points_used": False,
            },
        )
        for initial_pose_config in cases:
            with self.subTest(initial_pose_config=initial_pose_config):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    config_path, existing = write_config(root)
                    data = json.loads(config_path.read_text(encoding="utf-8"))
                    data["initial_pose"] = initial_pose_config
                    config_path.write_text(json.dumps(data, allow_nan=True), encoding="utf-8")

                    with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "initial_pose"):
                        field_session_assembly.build_field_session_components_from_prereq_config(
                            config_path=config_path,
                            preflight_probe=PreflightProbe(existing),
                            lock_path=None,
                            hl2ss_module_loader=ModuleLoader().load,
                            hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                            cv2_module=Cv2Module(),
                        )

    def test_assembly_stops_before_loading_boundaries_when_preflight_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "missing.json"
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "prerequisites"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(set()),
                    lock_path=None,
                    hl2ss_module_loader=module_loader.load,
                    hl2ss_3dcv_loader=calibration_loader.load,
                    cv2_module=Cv2Module(),
                )

        self.assertEqual([], module_loader.calls)
        self.assertEqual([], calibration_loader.calls)

    def test_session_output_must_be_directory_before_loading_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            session_file = root / "session-output.json"
            session_file.write_text("not a directory", encoding="utf-8")
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data["session"]["output_dir"] = str(session_file)
            config_path.write_text(json.dumps(data), encoding="utf-8")
            module_loader = ModuleLoader()
            calibration_loader = HL2SS3DcvLoader()
            existing_with_file = set(existing)
            existing_with_file.add(str(session_file))

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "path.session.output_dir"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(
                        existing_with_file,
                        directory_paths=existing,
                    ),
                    lock_path=None,
                    hl2ss_module_loader=module_loader.load,
                    hl2ss_3dcv_loader=calibration_loader.load,
                    cv2_module=Cv2Module(),
                )

        self.assertEqual([], module_loader.calls)
        self.assertEqual([], calibration_loader.calls)

    def test_assembly_requires_explicit_payload_modes_and_display_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path, existing = write_config(root)
            data = json.loads(config_path.read_text(encoding="utf-8"))
            data.pop("payloads")
            data["display"].pop("w_pc_to_w_hl_matrix4x4")
            config_path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(field_session_assembly.FieldSessionAssemblyError, "payloads"):
                field_session_assembly.build_field_session_components_from_prereq_config(
                    config_path=config_path,
                    preflight_probe=PreflightProbe(existing),
                    lock_path=None,
                    hl2ss_module_loader=ModuleLoader().load,
                    hl2ss_3dcv_loader=HL2SS3DcvLoader().load,
                    cv2_module=Cv2Module(),
                )


if __name__ == "__main__":
    unittest.main()
