# PRD

## Goal

Deliver a HoloLens 2 V1 research prototype that registers a 3D head model to a real person's head outdoors without marker points, using HoloLens 2 RGB/depth data, PC-side registration, and Unity/HoloLens overlay display.

## Scope

- PC-side prerequisite gate and verification workflow.
- HoloLens 2 RGB/depth/pose acquisition through the selected `HL2SS-Depth-Registration` / `hl2ss` fork.
- RGB head ROI detection and depth ROI extraction.
- Initial pose through face landmarks plus PnP, with explicit manual coarse alignment as an operator-selected mode.
- Open3D point-to-plane ICP refinement and quality gating.
- Transform streaming to Unity/HoloLens only after quality gates pass.
- HoloLens display of head model, quality metrics, and failure states.
- Session logs and validation reports.

## Non-Goals

- No clinical treatment control.
- No TMS firing permission.
- No robotic arm closed-loop control.
- No replacement of reflective marker or optical tracking workflows.
- No full 3D Slicer/MNI/patient-case workflow in V1.
- No medical-grade accuracy claim.
- No mock transform or static-image success path.

## User or System Scenarios

- A technician starts a prerequisite check before development or field validation.
- A PC service connects to a trusted HoloLens 2 and receives real RGB/depth streams.
- A person stands in the outdoor test range without marker points.
- The system detects the head ROI, builds a point cloud, estimates an initial pose, refines it with ICP, and displays the head model in HoloLens.
- The system refuses registration when data quality, timing, or geometry is insufficient.
- The session exports evidence for review.

## Functional Requirements

- The system must check all required tools, device settings, upstream source, head model, and real data before implementation validation.
- The system must expose explicit failure states for missing data, low ROI confidence, insufficient point count, PnP error, ICP failure, stale transform, and disconnected Unity client.
- The system must record every accepted transform as a 4x4 matrix in meters with timestamp, quality metrics, and coordinate-frame source.
- The system must keep `W_PC` as the computation and logging frame.
- The Unity/HoloLens client must not decide clinical or control state.

## Non-Functional Requirements

- No silent downgrade or implicit fallback.
- Default quality gates:
  - ROI confidence >= 0.75
  - depth ROI valid point count >= 1500
  - PnP reprojection error <= 8 px
  - ICP fitness >= 0.45
  - ICP inlier RMSE <= 0.02 m
  - transform age <= 300 ms
  - 3 consecutive passing frames before `Registered`
- All validation evidence must be written to task artifacts or verification reports.

## Dependencies and Constraints

- Unity Editor with UWP/HoloLens build support.
- Visual Studio 2022 and ARM64 UWP/MSBuild tooling.
- CMake.
- Python environment compatible with the selected upstream fork.
- HoloLens 2 Developer Mode, Research Mode, and trusted PC-device connection.
- Real head model asset with unit and orientation metadata.
- Real outdoor RGB/depth data.

## Acceptance Criteria

- AC-01: Missing prerequisites are reported with exact missing items and block implementation validation.
- AC-02: The repository contains supervised delivery artifacts with BDD scenarios, TDD milestones, subagent roles, and current state.
- AC-03: The PC service receives real HoloLens 2 RGB/depth/pose streams and records frame timing evidence.
- AC-04: The ROI module outputs head ROI, confidence, depth mask, and failure reason when confidence is below threshold.
- AC-05: The point-cloud module outputs a meter-scale point cloud with point count, bounds, and filtering statistics.
- AC-06: The initialization module outputs a 4x4 initial pose or explicit failure; manual coarse alignment is logged as an operator-selected mode.
- AC-07: The ICP module outputs transform, fitness, RMSE, iteration count, elapsed time, and pass/fail status.
- AC-08: The quality gate prevents low-quality or stale transforms from being sent to Unity as registered results.
- AC-09: The Unity/HoloLens client displays the head model only for valid transforms and shows explicit warning, paused, or fault states otherwise.
- AC-10: `W_PC` remains the control and logging coordinate frame; HoloLens coordinates are display-only.
- AC-11: A real outdoor or semi-outdoor no-marker session exports logs, transform sequence, metrics, failures, and screenshot or video references.
- AC-12: Independent QA verifies each acceptance criterion without relying on executor claims.
- AC-13: Runtime telemetry records update frequency, P95 end-to-end latency, drop rate, and selected depth mode during real-device sessions.
- AC-14: Outdoor validation records distance, illumination condition, subject posture range, occlusion condition, test duration, success rate, and failure reasons.
- AC-15: Session export includes frame indexes, timestamps, ROI quality, ICP metrics, transforms, state transitions, dependency versions, and error reasons.
- AC-16: Any missing RGB, depth, device pose, head model, network, or upstream service dependency stops registration with a specific failure reason and no fallback success.
