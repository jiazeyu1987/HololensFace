"""Depth ROI to meter-scale point cloud conversion."""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
from typing import Any


class PointCloudError(ValueError):
    """Raised when depth ROI evidence cannot produce a valid point cloud."""


@dataclass(frozen=True)
class CameraIntrinsics:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float

    def validate(self) -> None:
        if not isinstance(self.width, int) or self.width <= 0:
            raise PointCloudError("camera width must be positive")
        if not isinstance(self.height, int) or self.height <= 0:
            raise PointCloudError("camera height must be positive")
        if not _is_positive_finite(self.fx) or not _is_positive_finite(self.fy):
            raise PointCloudError("fx and fy must be positive finite values")
        if not math.isfinite(self.cx) or not math.isfinite(self.cy):
            raise PointCloudError("cx and cy must be finite values")


@dataclass(frozen=True)
class Roi:
    x: int
    y: int
    width: int
    height: int
    confidence: float

    def validate(self, intrinsics: CameraIntrinsics) -> None:
        if self.x < 0 or self.y < 0 or self.width <= 0 or self.height <= 0:
            raise PointCloudError("ROI origin and size must be valid")
        if self.x + self.width > intrinsics.width or self.y + self.height > intrinsics.height:
            raise PointCloudError("ROI is outside depth dimensions")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, Real):
            raise PointCloudError("ROI confidence must be numeric")
        if not math.isfinite(self.confidence):
            raise PointCloudError("ROI confidence must be finite")
        if self.confidence < 0.0 or self.confidence > 1.0:
            raise PointCloudError("ROI confidence must be normalized")
        if self.confidence < 0.75:
            raise PointCloudError("ROI confidence is below threshold")


@dataclass(frozen=True)
class PointCloudResult:
    points: list[list[float]]
    coordinate_frame: str
    metrics: dict[str, Any]


def depth_roi_to_point_cloud(
    *,
    depth_m: list[list[float]],
    unit: str,
    intrinsics: CameraIntrinsics,
    roi: Roi,
    min_points: int = 1500,
) -> PointCloudResult:
    if unit != "m":
        raise PointCloudError("depth unit must be m")
    if isinstance(min_points, bool) or not isinstance(min_points, int) or min_points <= 0:
        raise PointCloudError("min_points must be a positive integer")
    intrinsics.validate()
    _validate_depth_dimensions(depth_m, intrinsics)
    roi.validate(intrinsics)

    points: list[list[float]] = []
    depth_values: list[float] = []
    for pixel_y in range(roi.y, roi.y + roi.height):
        for pixel_x in range(roi.x, roi.x + roi.width):
            depth = depth_m[pixel_y][pixel_x]
            _validate_depth_value(depth)
            if depth <= 0.0:
                continue
            x_m = (pixel_x - intrinsics.cx) * depth / intrinsics.fx
            y_m = (pixel_y - intrinsics.cy) * depth / intrinsics.fy
            points.append([x_m, y_m, depth])
            depth_values.append(depth)

    if len(points) < min_points:
        raise PointCloudError("valid depth points are below threshold")

    bounds = _bounds(points)
    return PointCloudResult(
        points=points,
        coordinate_frame="W_PC",
        metrics={
            "point_count": len(points),
            "roi_confidence": roi.confidence,
            "depth_values_m": depth_values,
            "bounds_m": bounds,
        },
    )


def _validate_depth_dimensions(depth_m: list[list[float]], intrinsics: CameraIntrinsics) -> None:
    if len(depth_m) != intrinsics.height:
        raise PointCloudError("depth dimensions must match camera intrinsics")
    for row in depth_m:
        if len(row) != intrinsics.width:
            raise PointCloudError("depth dimensions must match camera intrinsics")


def _validate_depth_value(value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise PointCloudError("depth values must be numeric")
    if not math.isfinite(value):
        raise PointCloudError("depth values must be finite")
    if value < 0.0:
        raise PointCloudError("depth values must be non-negative")


def _bounds(points: list[list[float]]) -> dict[str, list[float]]:
    columns = list(zip(*points))
    return {
        "min": [min(axis) for axis in columns],
        "max": [max(axis) for axis in columns],
    }


def _is_positive_finite(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value) and value > 0.0
