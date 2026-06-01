# SharedContracts

Shared data contracts for PC service, Unity client, and verification tools.

Implementation starts after the supervised artifacts are accepted and M0 prerequisites pass.

Required contracts:

- `FramePacket`
- `DepthFrame`
- `PoseStamped`
- `TransformRecord`
- `RegistrationResult`
- `FailureState`
- `UnityDisplayMessage`

Every accepted transform must carry a 4x4 matrix in meters, timestamp, source coordinate frame, target coordinate frame, quality metrics, and validity state.

Current implemented contract slice:

- `FramePacket`
- `DepthFrame`
- `PoseStamped`
- `QualityMetrics`
- `QualityThresholds`
- `FailureState`
- `TransformRecord`
- `RegistrationResult`
- `UnityDisplayMessage`
- `evaluate_quality`

`UnityDisplayMessage` is the PC-to-Unity display envelope. Registered overlay messages require a composed `MODEL` to `W_HL` transform with purpose `DISPLAY`; PC control transforms remain `MODEL` to `W_PC` and are not valid Unity overlay payloads.

The real `hl2ss` stream adapter and Unity build remain blocked by device and tooling prerequisites, but they must use these contracts when implemented.
