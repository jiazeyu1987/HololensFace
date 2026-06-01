# UnityClient

HoloLens 2 Unity/OpenXR client for the V1 research prototype.

Unity project baseline:

- Unity Editor `2020.3.46f1`, matching the selected `HL2SS-Depth-Registration/unity_app` baseline.
- `Packages/manifest.json` includes Unity OpenXR, Microsoft Mixed Reality OpenXR, UGUI, test framework, and required Unity modules.
- `Packages/MixedReality/com.microsoft.mixedreality.openxr-1.7.2.tgz` is vendored from the locked upstream fork so this project manifest does not point outside the Unity client.
- `Assets/Editor/HoloLensUwpBuild.cs` is the Unity batchmode build entry for ARM64 UWP/HoloLens builds.

Runtime build and device validation start only after M0 prerequisites pass:

- Unity Editor with UWP/HoloLens 2 Build Support
- Visual Studio 2022 ARM64 UWP/MSBuild tooling
- Local `HL2SS-Depth-Registration` fork with Unity/plugin changes
- Valid transform contract from the PC registration service

This client is display-only. It must show head model overlays, quality metrics, and explicit warning/paused/fault states. It must not decide treatment, TMS, robot, or control state.

Current implemented source slice:

- `Assets/Scripts/RegistrationOverlayState.cs` stores display status, quality metrics, failure details, and the last display transform.
- `Assets/Scripts/RegistrationMessageReceiver.cs` parses PC registration messages, requires composed `MODEL` to `W_HL` `DISPLAY` transforms for registered overlays, applies quality thresholds again on the display side, and hides the model on explicit failure states when configured.
- `Assets/Scripts/RegistrationHeadModelLoader.cs` instantiates the configured head-model prefab under a configured model root, hides it until registration passes, and binds it to `RegistrationMessageReceiver` and `ManualCoarseAlignmentController`.
- `Assets/Scripts/ManualCoarseAlignmentController.cs` exposes an explicit operator-driven coarse-alignment mode that can export `ManualCoarseAlignment` initial-pose JSON as `MODEL` to `W_PC` evidence only after a head model and a `W_HL` to `W_PC` display-to-control mapping are supplied.
- `Assets/Scripts/RegistrationTcpListener.cs` listens for newline-delimited PC JSON messages, queues network input for Unity's main thread, and reports listener errors as explicit fault states.
- `Assets/Scripts/RegistrationStatusHud.cs` renders registration status, quality metrics, and failure details from the current overlay state; missing UI bindings fail before the app can silently hide state.
- `../Verification/build_unity_client.py` validates the local Unity project and runs the `HoloLensUwpBuild.Build` batchmode entry when Unity Editor is available.

Unity PlayMode tests, UWP build, and HoloLens deployment remain blocked until Unity/UWP tooling is available.
