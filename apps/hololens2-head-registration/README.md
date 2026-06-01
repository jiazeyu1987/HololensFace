# HoloLens 2 Markerless Head Registration

This package is the experimental V1 workspace for markerless outdoor head model registration.

The current implementation starts with the M0 fail-fast prerequisite gate. The Unity client, PC registration service, shared contracts, and field validation are intentionally blocked until real HoloLens 2 tooling, device access, upstream source, model assets, and outdoor RGB/depth data are available.

The system must not emit mock registered transforms or report success without real evidence.

## Planned Package Shape

- `UnityClient`: HoloLens 2 Unity/OpenXR display client.
- `RegistrationService`: PC-side HoloLens stream, ROI, point-cloud, PnP, ICP, and quality gate service.
- `SharedContracts`: Frame, pose, transform, registration result, and failure-state contracts.
- `Verification`: Prerequisite, regression, and field validation tools.
