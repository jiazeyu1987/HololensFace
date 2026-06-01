"""Markerless head ROI validation gate."""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real


MIN_ROI_CONFIDENCE = 0.75
MIN_ROI_AREA_PX = 1500


class HeadRoiError(ValueError):
    """Raised when a head ROI observation cannot enter point-cloud generation."""


@dataclass(frozen=True)
class HeadRoiObservation:
    x: int
    y: int
    width: int
    height: int
    confidence: float
    detector_name: str
    marker_points_used: bool
    frame_width: int
    frame_height: int
    category: str


@dataclass(frozen=True)
class HeadRoiResult:
    ok: bool
    status: str
    x: int
    y: int
    width: int
    height: int
    confidence: float
    area_px: int
    detector_name: str


def validate_head_roi(observation: HeadRoiObservation) -> HeadRoiResult:
    _validate_observation(observation)
    area_px = observation.width * observation.height
    return HeadRoiResult(
        ok=True,
        status="HeadRoiAccepted",
        x=observation.x,
        y=observation.y,
        width=observation.width,
        height=observation.height,
        confidence=observation.confidence,
        area_px=area_px,
        detector_name=observation.detector_name,
    )


def _validate_observation(observation: HeadRoiObservation) -> None:
    if not observation.detector_name:
        raise HeadRoiError("detector_name is required")
    if observation.marker_points_used:
        raise HeadRoiError("marker points are not allowed for markerless head ROI")
    if observation.category != "head":
        raise HeadRoiError("head ROI category is required")
    if isinstance(observation.confidence, bool) or not isinstance(observation.confidence, Real):
        raise HeadRoiError("ROI confidence must be numeric")
    if not math.isfinite(observation.confidence):
        raise HeadRoiError("ROI confidence must be finite")
    if observation.confidence < 0.0 or observation.confidence > 1.0:
        raise HeadRoiError("ROI confidence must be normalized")
    if observation.confidence < MIN_ROI_CONFIDENCE:
        raise HeadRoiError("ROI confidence is below threshold")
    if observation.frame_width <= 0 or observation.frame_height <= 0:
        raise HeadRoiError("frame dimensions must be positive")
    if observation.x < 0 or observation.y < 0 or observation.width <= 0 or observation.height <= 0:
        raise HeadRoiError("ROI origin and size must be positive")
    if observation.x + observation.width > observation.frame_width or observation.y + observation.height > observation.frame_height:
        raise HeadRoiError("ROI must be within frame bounds")
    if observation.width * observation.height < MIN_ROI_AREA_PX:
        raise HeadRoiError("ROI area is below threshold")
