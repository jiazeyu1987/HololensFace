# Request Analysis

## User Goal

Build a HoloLens 2 V1 research prototype that registers a 3D head model to a real person's head outdoors without marker points. The implementation must follow BDD, strict TDD, and subagent-driven delivery with complete task documents and tests.

## Current System

- The repository is primarily documentation for a mixed-reality TMS navigation system.
- Existing product documents define a three-part architecture: `3D Slicer plugin + PC realtime service + HoloLens display client`.
- Existing architecture requires `W_PC` as the only computation, control, safety, and logging coordinate frame.
- HoloLens is already constrained to display and light interaction only; it must not be the control source.
- No Unity/HoloLens application source is currently present in the workspace.
- No local `HL2SS-Depth-Registration` or `hl2ss` source checkout is present.

## Constraints

- Fail fast on missing prerequisites.
- Do not introduce fallback, silent downgrade, mock success, or default-success transform values.
- V1 is a real-device research prototype only. It must not enter clinical treatment control, TMS firing permission, or robot control.
- BDD scenarios and RED/GREEN evidence must be recorded in `execution-log.md`.
- Production code changes must have corresponding tests.
- Subagent roles must keep implementation and verification independent.

## Unknowns

- HoloLens 2 device IP, certificate trust status, Developer Mode, and Research Mode status.
- Exact Unity Editor version and installed UWP/HoloLens build modules.
- Visual Studio 2022 UWP/MSBuild ARM64 workload availability.
- Selected fork location for `HL2SS-Depth-Registration`.
- Head model asset path, file type, unit, origin, and anatomical orientation.
- Real outdoor RGB/depth recording location and metadata.
- Outdoor validation conditions such as distance, illumination, occlusion, and subject posture.

## Risks

- HoloLens 2 depth quality may degrade outdoors, especially in strong sunlight.
- ICP can converge to the wrong local minimum without a reliable initial pose.
- Hair, hats, glasses, rapid motion, and occlusion can reduce ROI and depth quality.
- A visually plausible overlay can be wrong without numeric quality gates and logs.
- A local demo without true HoloLens depth data would violate the no-mock-success policy.
- Current clinical/product navigation metrics such as `>=20Hz`, P95 `<=150ms`, and static registration error targets are useful engineering references, but V1 cannot claim clinical acceptance until real HoloLens outdoor evidence exists.

## Validation Surface

- M0 prerequisite gate.
- Data contract and failure-state schema tests.
- HoloLens 2 RGB/depth stream connection tests.
- RGB head ROI and depth mask tests using real recordings.
- Depth ROI to Open3D point cloud tests.
- PnP/manual coarse alignment tests.
- ICP quality gate tests.
- PC-to-Unity transform communication tests.
- HoloLens display state tests.
- Outdoor real-device session report.

## Blocking Prerequisites

- Unity Editor with UWP/HoloLens 2 Build Support.
- Visual Studio 2022 / MSBuild ARM64 UWP tooling.
- CMake.
- HoloLens 2 IP and trust configuration.
- HoloLens 2 Developer Mode and Research Mode enabled.
- Local `HL2SS-Depth-Registration` fork or vendor path.
- 3D head model asset plus unit/orientation metadata.
- At least one real outdoor or semi-outdoor RGB/depth recording.
