"""Markerless PC-side registration pipeline orchestration."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OBSERVED_HEAD_PATH = ROOT / "RegistrationService" / "observed_head_point_cloud.py"
MODEL_POINT_CLOUD_PATH = ROOT / "RegistrationService" / "model_point_cloud.py"
SOLVE_PNP_PATH = ROOT / "RegistrationService" / "solve_pnp.py"
OPEN3D_ICP_PATH = ROOT / "RegistrationService" / "open3d_icp.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


observed_head_point_cloud = _load_module(
    "head_registration_observed_head_point_cloud_for_pipeline",
    OBSERVED_HEAD_PATH,
)
model_point_cloud = _load_module(
    "head_registration_model_point_cloud_for_pipeline",
    MODEL_POINT_CLOUD_PATH,
)
solve_pnp = _load_module("head_registration_solve_pnp_for_pipeline", SOLVE_PNP_PATH)
open3d_icp = _load_module("head_registration_open3d_icp_for_pipeline", OPEN3D_ICP_PATH)


class RegistrationPipelineError(ValueError):
    """Raised when the markerless registration pipeline cannot emit a transform."""


@dataclass(frozen=True)
class MarkerlessRegistrationPipelineInput:
    frame_bgr: Any
    depth_m: list[list[float]]
    depth_unit: str
    depth_intrinsics: Any
    detector_net: Any
    detector_config: Any
    head_model_asset_path: str | Path
    head_model_metadata_path: str | Path
    landmark_model_points_m: list[list[float]]
    landmark_image_points_px: list[list[float]]
    camera_matrix: list[list[float]]
    distortion_coefficients: list[float]
    rgb_camera_to_w_pc_matrix4x4: list[list[float]]
    timestamp_ms: int
    marker_points_used: bool
    transform_age_ms: int
    consecutive_pass_frames: int
    min_depth_points: int
    min_model_vertices: int
    max_correspondence_distance_m: float
    max_iteration: int
    open3d_module: Any | None = None
    manual_initial_pose: Any | None = None


@dataclass(frozen=True)
class MarkerlessRegistrationPipelineResult:
    status: str
    observed_head: Any
    model_point_cloud: Any
    initial_pose: Any
    icp_record: Any
    registration_result: Any
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "observed_head": {
                "roi": self.observed_head.roi.to_dict(),
                "metrics": self.observed_head.metrics,
            },
            "model_point_cloud": {
                "coordinate_frame": self.model_point_cloud.coordinate_frame,
                "metrics": self.model_point_cloud.metrics,
            },
            "initial_pose": self.initial_pose.to_dict(),
            "icp": self.icp_record.to_dict(),
            "registration_result": self.registration_result.to_dict(),
            "metrics": self.metrics,
        }


def run_markerless_registration_pipeline(
    pipeline_input: MarkerlessRegistrationPipelineInput,
) -> MarkerlessRegistrationPipelineResult:
    observed_head = _build_observed_head(pipeline_input)
    model_cloud = _load_model_cloud(pipeline_input)
    initial_pose = _solve_initial_pose(pipeline_input)
    icp_record = _run_icp(pipeline_input, observed_head, model_cloud, initial_pose)
    registration_result = icp_record.registration_result
    return MarkerlessRegistrationPipelineResult(
        status="RegistrationPipelineAccepted",
        observed_head=observed_head,
        model_point_cloud=model_cloud,
        initial_pose=initial_pose,
        icp_record=icp_record,
        registration_result=registration_result,
        metrics={
            "roi_confidence": observed_head.roi.confidence,
            "observed_point_count": observed_head.point_cloud.metrics["point_count"],
            "model_vertex_count": model_cloud.metrics["vertex_count"],
            "pnp_reprojection_error_px": initial_pose.reprojection_error_px,
            "icp_fitness": icp_record.metrics["fitness"],
            "icp_inlier_rmse_m": icp_record.metrics["inlier_rmse_m"],
            "icp_elapsed_ms": icp_record.metrics["elapsed_ms"],
            "icp_iteration_count": icp_record.metrics["iteration_count"],
            "transform_age_ms": pipeline_input.transform_age_ms,
            "consecutive_pass_frames": pipeline_input.consecutive_pass_frames,
        },
    )


def _build_observed_head(pipeline_input: MarkerlessRegistrationPipelineInput) -> Any:
    try:
        observed_head = observed_head_point_cloud.build_observed_head_point_cloud(
            frame_bgr=pipeline_input.frame_bgr,
            depth_m=pipeline_input.depth_m,
            unit=pipeline_input.depth_unit,
            intrinsics=pipeline_input.depth_intrinsics,
            net=pipeline_input.detector_net,
            detector_config=pipeline_input.detector_config,
            min_points=pipeline_input.min_depth_points,
        )
    except Exception as exc:
        raise RegistrationPipelineError(f"observed head point cloud failed: {exc}") from exc
    if observed_head.point_cloud.coordinate_frame != "W_PC":
        raise RegistrationPipelineError("observed head point cloud must use W_PC")
    return observed_head


def _load_model_cloud(pipeline_input: MarkerlessRegistrationPipelineInput) -> Any:
    try:
        model_cloud = model_point_cloud.load_model_point_cloud(
            asset_path=pipeline_input.head_model_asset_path,
            metadata_path=pipeline_input.head_model_metadata_path,
            min_vertices=pipeline_input.min_model_vertices,
        )
    except Exception as exc:
        raise RegistrationPipelineError(f"model point cloud failed: {exc}") from exc
    if model_cloud.coordinate_frame != "MODEL":
        raise RegistrationPipelineError("model point cloud must use MODEL")
    return model_cloud


def _solve_initial_pose(pipeline_input: MarkerlessRegistrationPipelineInput) -> Any:
    if pipeline_input.manual_initial_pose is not None:
        return _manual_initial_pose(pipeline_input.manual_initial_pose)

    pnp_input = solve_pnp.PnpInput(
        model_points_m=pipeline_input.landmark_model_points_m,
        image_points_px=pipeline_input.landmark_image_points_px,
        camera_matrix=pipeline_input.camera_matrix,
        distortion_coefficients=pipeline_input.distortion_coefficients,
        camera_to_world_matrix4x4=pipeline_input.rgb_camera_to_w_pc_matrix4x4,
        timestamp_ms=pipeline_input.timestamp_ms,
        marker_points_used=pipeline_input.marker_points_used,
    )
    try:
        initial_pose = solve_pnp.solve_pnp_initial_pose(pnp_input)
    except Exception as exc:
        raise RegistrationPipelineError(f"initial pose failed: {exc}") from exc
    if initial_pose.source_frame != "MODEL" or initial_pose.target_frame != "W_PC":
        raise RegistrationPipelineError("initial pose must transform MODEL to W_PC")
    return initial_pose


def _manual_initial_pose(evidence: Any) -> Any:
    try:
        candidate = solve_pnp.initial_pose.InitialPoseEvidence(
            mode=getattr(evidence, "mode"),
            source_frame=getattr(evidence, "source_frame"),
            target_frame=getattr(evidence, "target_frame"),
            matrix4x4=getattr(evidence, "matrix4x4"),
            timestamp_ms=getattr(evidence, "timestamp_ms"),
            landmark_count=getattr(evidence, "landmark_count"),
            reprojection_error_px=getattr(evidence, "reprojection_error_px"),
            marker_points_used=getattr(evidence, "marker_points_used"),
            operator_id=getattr(evidence, "operator_id", None),
            manual_reason=getattr(evidence, "manual_reason", None),
        )
        record = solve_pnp.initial_pose.validate_initial_pose(candidate)
    except Exception as exc:
        raise RegistrationPipelineError(f"manual initial pose failed: {exc}") from exc
    if record.mode != "ManualCoarseAlignment":
        raise RegistrationPipelineError("manual_initial_pose must use ManualCoarseAlignment mode")
    if (
        isinstance(record.reprojection_error_px, bool)
        or not isinstance(record.reprojection_error_px, (int, float))
        or not math.isfinite(float(record.reprojection_error_px))
    ):
        raise RegistrationPipelineError("manual initial pose reprojection_error_px must be finite")
    return record


def _run_icp(
    pipeline_input: MarkerlessRegistrationPipelineInput,
    observed_head: Any,
    model_cloud: Any,
    initial_pose: Any,
) -> Any:
    icp_input = open3d_icp.PointToPlaneIcpInput(
        model_points_model=model_cloud.points,
        observed_points_w_pc=observed_head.point_cloud.points,
        initial_transform_model_to_w_pc=initial_pose.matrix4x4,
        timestamp_ms=pipeline_input.timestamp_ms,
        roi_confidence=observed_head.roi.confidence,
        pnp_reprojection_error_px=initial_pose.reprojection_error_px,
        initial_pose_mode=initial_pose.mode,
        marker_points_used=pipeline_input.marker_points_used,
        transform_age_ms=pipeline_input.transform_age_ms,
        consecutive_pass_frames=pipeline_input.consecutive_pass_frames,
        max_correspondence_distance_m=pipeline_input.max_correspondence_distance_m,
        max_iteration=pipeline_input.max_iteration,
    )
    try:
        return open3d_icp.run_point_to_plane_icp(
            icp_input,
            open3d_module=pipeline_input.open3d_module,
        )
    except Exception as exc:
        raise RegistrationPipelineError(f"ICP failed: {exc}") from exc
