"""Build observed head point-cloud evidence from markerless RGB ROI and aligned depth."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DETECTOR_PATH = ROOT / "RegistrationService" / "rgb_head_detector.py"
POINT_CLOUD_PATH = ROOT / "RegistrationService" / "point_cloud.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rgb_head_detector = _load_module("head_registration_rgb_head_detector_for_observed_cloud", DETECTOR_PATH)
point_cloud = _load_module("head_registration_point_cloud_for_observed_cloud", POINT_CLOUD_PATH)


class ObservedHeadPointCloudError(ValueError):
    """Raised when observed head point-cloud evidence cannot be built."""


@dataclass(frozen=True)
class ObservedHeadPointCloud:
    roi: Any
    point_cloud: Any
    metrics: dict[str, Any]


def build_observed_head_point_cloud(
    *,
    frame_bgr: Any,
    depth_m: list[list[float]],
    unit: str,
    intrinsics: Any,
    net: Any,
    detector_config: Any,
    min_points: int = 1500,
) -> ObservedHeadPointCloud:
    frame = _require_frame_array(frame_bgr)
    _require_aligned_depth_frame(frame, intrinsics)
    try:
        roi = rgb_head_detector.detect_markerless_head_roi(frame, net, detector_config)
    except Exception as exc:
        raise ObservedHeadPointCloudError(f"RGB detector could not produce head ROI evidence: {exc}") from exc
    try:
        cloud = point_cloud.depth_roi_to_point_cloud(
            depth_m=depth_m,
            unit=unit,
            intrinsics=intrinsics,
            roi=point_cloud.Roi(
                x=roi.x,
                y=roi.y,
                width=roi.width,
                height=roi.height,
                confidence=roi.confidence,
            ),
            min_points=min_points,
        )
    except Exception as exc:
        raise ObservedHeadPointCloudError(f"aligned depth ROI could not produce point cloud evidence: {exc}") from exc
    return ObservedHeadPointCloud(
        roi=roi,
        point_cloud=cloud,
        metrics={
            "detector_name": roi.detector_name,
            "roi_confidence": roi.confidence,
            "roi_area_px": roi.area_px,
            "point_count": cloud.metrics["point_count"],
            "coordinate_frame": cloud.coordinate_frame,
        },
    )


def _require_frame_array(frame_bgr: Any) -> np.ndarray:
    frame = np.asarray(frame_bgr)
    if frame.ndim != 3 or frame.shape[2] != 3:
        raise ObservedHeadPointCloudError("BGR frame must have shape height x width x 3")
    if frame.shape[0] <= 0 or frame.shape[1] <= 0:
        raise ObservedHeadPointCloudError("BGR frame dimensions must be positive")
    return frame


def _require_aligned_depth_frame(frame: np.ndarray, intrinsics: Any) -> None:
    width = getattr(intrinsics, "width", None)
    height = getattr(intrinsics, "height", None)
    if width != frame.shape[1] or height != frame.shape[0]:
        raise ObservedHeadPointCloudError("RGB frame and depth intrinsics must be aligned")
