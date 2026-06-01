# Task: HoloLens 2 Markerless Outdoor Head Registration App

## Goal

Assess and start a HoloLens 2 application path for markerless outdoor registration of a 3D head model to a real person's head, using the `HL2SS-Depth-Registration` / `hl2ss` depth-point-cloud registration approach.

## Feasibility Position

The approach is feasible as a research prototype, but not as an immediately reliable outdoor clinical/product workflow without additional modules and validation. The recommended architecture is:

- HoloLens 2 client built with Unity/OpenXR and the modified `hl2ss` Unity plugin.
- PC-side Python registration service based on `HL2SS-Depth-Registration`.
- HoloLens 2 Research Mode depth capture using AHAT or Long Throw depth.
- RGB head/face detection to crop the head ROI before point-cloud generation.
- Initial pose estimation using face landmarks plus `solvePnP`, or a manual coarse alignment step.
- Open3D point-to-plane ICP for depth point-cloud refinement.
- Transform streaming back to Unity for model overlay, with explicit failure states when tracking or registration confidence is below threshold.

## Milestones

- [x] Create task record and confirm local prerequisites.
- [x] Inspect repository for existing HoloLens/Unity implementation evidence.
- [x] Record BDD/TDD blocker evidence.
- [x] Create supervised delivery artifacts requested for subagent-driven development.
- [x] Implement M0 prerequisite gate with strict TDD evidence.
- [x] Add package boundary documentation for Unity client, PC registration service, shared contracts, and verification.
- [x] Implement shared contract and quality-gate slice for registration results.
- [x] Add PC-to-Unity display message contract for quality-gated overlay payloads.
- [x] Add UnityClient receiver source slice for display-only head model overlay state.
- [x] Add UnityClient TCP listener source slice for newline-delimited PC messages and explicit fault states.
- [x] Add upstream source lock for `HL2SS-Depth-Registration`.
- [x] Clone and verify local `HL2SS-Depth-Registration` checkout.
- [x] Implement PC registration service fail-fast startup skeleton.
- [x] Add PC-to-Unity TCP sender boundary that only sends validated display messages.
- [x] Add PC stream metrics recorder for frame timing, latency, drop rate, and depth-mode evidence.
- [x] Add strict depth ROI to meter-scale point-cloud conversion utility.
- [x] Add markerless head ROI validation gate before point-cloud generation.
- [x] Add initial pose evidence gate for PnP and explicit manual coarse alignment.
- [x] Add Open3D point-to-plane ICP execution boundary behind the existing quality gate.
- [x] Add PC-side automatic markerless registration pipeline orchestration boundary.
- [x] Add real outdoor RGB/depth recording manifest validation.
- [x] Require real recording manifests to reference existing RGB/depth/pose index files and head model files.
- [x] Add field-session report export gate for transform, quality/error, latency, failure-event, recording, and media evidence.
- [x] Add PC single-frame session runner boundary with explicit UnitBoundary vs FieldSession evidence gating.
- [x] Add production FieldSession HL2SS frame input and display mapping boundaries.
- [x] Add FieldSession runtime assembly from explicit prerequisite config.
- [x] Add PC command entry for one M0-gated FieldSession registration frame.
- [x] Add connected multi-frame PC session runner with FieldSession collaborator hardening.
- [x] Expose connected multi-frame FieldSession runs through the PC command entry.
- [x] Add explicit command-level session finalization and report export.
- [x] Add explicit screenshot/recording evidence attachment for command-level report export.
- [x] Add Unity source-level manual coarse alignment operator control boundary.
- [x] Add Unity manual pose operator panel and TCP send boundary.
- [x] Add PC manual initial-pose TCP receive and FieldSession orchestration boundary.
- [x] Add manual TCP prerequisite and FieldSession early assembly gate.
- [x] Add Device Portal package identity binding gate before HoloLens launch and field acceptance.
- [ ] Acquire required HoloLens app prerequisites.
- [ ] Fork or vendor the selected upstream repositories.
- [ ] Build a Unity HoloLens 2 client baseline.
- [ ] Build the PC-side markerless head registration service.
- [ ] Add real-device verification with HoloLens 2 depth data and a real head model.
- [ ] Run task closeout cleanup and commit only current-task changes after verification passes.

## Expected Verification

- RED: local environment check must fail before implementation if Unity, Visual Studio UWP tooling, CMake, HoloLens 2 device access, selected upstream source, head model asset, and real test data are missing.
- GREEN: after prerequisites are supplied, Unity build succeeds for HoloLens 2/UWP, PC registration service connects to the device, depth frames are converted to head ROI point clouds, ICP returns a transform with explicit confidence metrics, and Unity overlays the model on a real person's head.
- E2E: real HoloLens 2 outdoor/field test with recorded RGB/depth streams, no artificial marker points, no mocked transform values, and logged registration error/latency evidence.

## Current Status

Blocked at prerequisite gate after completing M0 documentation, upstream lock, shared contracts, fail-fast service startup, stream/ROI/point-cloud evidence gates, production markerless landmark provider boundary, solvePnP, Open3D ICP execution boundary, PC-side automatic registration pipeline boundary, PC single-frame and connected multi-frame session runner boundaries, production FieldSession HL2SS input/display mapping boundaries, FieldSession runtime assembly from explicit prerequisite config, PC command entry for one or more FieldSession frames, command-level session finalization/report/media export, manifest-bound field acceptance gates, session metadata binding gates, Device Portal package identity binding, HL2SS PV/depth payload decoder boundaries, local HL2SS depth calibration evidence boundary, ICP quality gates, Unity message source slices, Unity source-level manual coarse alignment operator control boundary, Unity manual pose operator panel/TCP send boundary, PC manual initial-pose TCP receive/orchestration boundary, manual TCP prerequisite/early assembly gate, real recording manifest validation, session report export, and the session evidence writer. No Unity/HoloLens runtime build, Unity PlayMode/manual UI invocation proof, live Unity-to-PC manual-pose send/receive proof, real Open3D runtime execution, live HoloLens calibration-backed depth decode, live facemark/PnP on HoloLens PV frames, or real outdoor registration GREEN was claimed because required local build tools, runtime dependencies, hardware access details, calibration files, facemark/model-map files, model asset, and real RGB/depth/pose backing data are not present in the workspace.

## Completed Work

- Created the supervised delivery artifact set: `request-analysis.md`, `prd.md`, `dev-plan.md`, `test-plan.md`, `task-state.json`, and `test-report.md`.
- Added `apps/hololens2-head-registration/` package boundaries for `UnityClient`, `RegistrationService`, `SharedContracts`, and `Verification`.
- Added UnityClient project scaffold files for Unity `2020.3.46f1`, package manifest, and local Microsoft Mixed Reality OpenXR package.
- Implemented `Verification/check_prereqs.py` as the M0 fail-fast gate.
- Added `Verification/prereqs.example.json` and ignored local device-specific `prereqs.local.json`.
- Added unit and artifact-contract tests for the prerequisite gate and required task documentation.
- Ran independent QA subagent review; M0 was accepted and M1-M9 were confirmed blocked.
- Added `SharedContracts/contracts.py` with `FramePacket`, `DepthFrame`, `PoseStamped`, `QualityMetrics`, `QualityThresholds`, `FailureState`, `TransformRecord`, `RegistrationResult`, and `evaluate_quality`.
- Added contract tests proving that frame/depth/pose contracts reject invalid stream metadata, registered results require transforms and passing finite quality values, all count/timing quality fields are finite integers, `W_HL` is display-only for control transforms, unknown frames fail, non-registered states require explicit failure details, Unity overlay messages require a composed `MODEL` to `W_HL` display transform, and production contracts do not expose default-passing quality constructors.
- Hardened `SharedContracts.evaluate_quality()` so Python boolean values in quality metrics fail as non-numeric evidence before any registered transform or Unity overlay validation can pass.
- Hardened `SharedContracts` matrix validation so Python boolean values in `matrix4x4` fail as non-numeric evidence before direct Unity encoding can serialize them.
- Added `Verification/upstream.lock.json` locking `HL2SS-Depth-Registration` to commit `92d435a2f966c28cd6e46be6e773f52685e3f297`.
- Extended the prerequisite checker so local upstream checkouts must match the locked commit.
- Cloned `HL2SS-Depth-Registration` into `external/HL2SS-Depth-Registration` and verified HEAD `92d435a2f966c28cd6e46be6e773f52685e3f297`.
- Added `RegistrationService/service.py`, which runs prerequisite checks before startup, raises `StartupBlocked` with a `FailureState` when prerequisites are missing, explicitly orchestrates stream configure/start/stop boundaries after prerequisites pass, and never emits a registration result before real downstream registration evidence exists.
- Added `RegistrationService/hl2ss_stream.py`, which validates selected-fork viewer modules, loads the configured fork files directly, builds stream config from explicit local prerequisite settings, configures PV RGB/depth/Spatial Input HL2SS producer ports, owns explicit start/stop lifecycle calls, polls attached sinks into validated `FramePacket` records, and bridges depth timing into `StreamMetricsRecorder` without claiming registration.
- Added `RegistrationService/unity_transport.py`, which encodes newline-delimited `UnityDisplayMessage` JSON and sends it over TCP only after SharedContracts validation; connection/write failure raises `UnityTransportError`.
- Added `RegistrationService/unity_display_adapter.py`, which composes accepted `MODEL` to `W_PC` control registration output with the explicit `W_PC` to `W_HL` display mapping and emits only `MODEL` to `W_HL` display results for Unity.
- Added `RegistrationService/stream_metrics.py`, which validates ordered HoloLens depth frame timing records and exports fps, dropped frame count/rate, latency summary, and selected depth mode.
- Added `RegistrationService/point_cloud.py`, which converts validated meter-scale depth ROI input into `W_PC` point clouds and rejects low ROI confidence, invalid camera intrinsics, non-meter units, non-finite depths, out-of-bounds ROI, and insufficient point counts.
- Added `RegistrationService/head_roi.py`, which accepts only markerless head ROI observations with numeric normalized sufficient confidence, valid frame bounds, and sufficient ROI area before point-cloud conversion.
- Added `RegistrationService/rgb_head_detector.py`, which converts explicit OpenCV DNN face detections on BGR PV frames into markerless head ROI evidence and rejects missing detections, missing DNN nets, low or non-normalized confidence, invalid coordinates, invalid frames, missing DNN model/config files, and invalid detector suffixes through M0.
- Added `RegistrationService/observed_head_point_cloud.py`, which connects RGB DNN ROI evidence to aligned depth ROI point-cloud generation and rejects unaligned RGB/depth dimensions before detector execution or ROI coordinate application.
- Added `RegistrationService/initial_pose.py`, which accepts PnP initial poses only with enough markerless landmarks and reprojection error <= 8 px, and accepts manual coarse alignment only with explicit operator/reason metadata.
- Added `RegistrationService/open3d_icp.py`, which loads Open3D when present, creates source/target point clouds, estimates target normals, calls point-to-plane `registration_icp()`, and returns only `icp_quality.py`-accepted `MODEL` to `W_PC` registration evidence.
- Added `RegistrationService/registration_pipeline.py`, which orchestrates the automatic PC-side path from RGB ROI and aligned depth point cloud through validated model geometry, OpenCV PnP, Open3D ICP, and final quality-gated `MODEL` to `W_PC` registration evidence.
- Added `RegistrationService/session_runner.py`, which orchestrates one prerequisite-gated PC frame from HL2SS polling through depth timing, markerless registration pipeline, Unity display transform composition, Unity TCP send, session evidence writes, and stream shutdown. It requires explicit `UnitBoundary` or `FieldSession` evidence mode; field mode rejects non-real HL2SS/Unity/evidence boundaries, non-default prerequisite runners, and missing module-owned field-source tokens before stream start, and failure paths write `SESSION_RUN_FAILED` plus send a Unity `Fault` result without a transform.
- Extended `RegistrationService/session_runner.py` with `run_registration_frame_sequence()`, which keeps one stream connection open across multiple frame polls, records per-frame depth/latency/registration/Unity send evidence, rejects invalid frame counts before stream start, rejects wrapped unit-boundary collaborators in `FieldSession` mode, and uses distinct Unity sequence IDs for frame and stop faults.
- Added `RegistrationService/field_session_inputs.py`, which provides the production `HoloLensFrameInputBuilder` and `HoloLensDisplayMappingProvider` for `FieldSession` mode. The builder accepts only canonical polled `HL2SSFrameRecord` evidence with RGB/DEPTH/POSE roles, validates BGR/depth/pose/landmark evidence, and emits pipeline input without producing transforms. The display provider requires explicit `W_PC` to `W_HL` mapping and valid Spatial Input head-pose evidence before Unity display output.
- Added UnityClient source files `RegistrationMessageReceiver.cs` and `RegistrationOverlayState.cs`; these require composed `MODEL` to `W_HL` display transforms, enforce quality thresholds again on the display side, and expose explicit failure states.
- Added UnityClient `RegistrationHeadModelLoader.cs`, which instantiates the configured head-model prefab under a configured root, hides it until registration passes, and binds it to `RegistrationMessageReceiver`.
- Added UnityClient `RegistrationTcpListener.cs`, which listens for newline-delimited JSON messages, queues network input for Unity's main thread, and reports listener errors as explicit `Fault` states.
- Added UnityClient `RegistrationStatusHud.cs`, which renders registration status, quality metrics, and explicit failure details; the TCP listener now requires and updates the HUD when `LastNetworkState` changes.
- Added Unity UWP/HoloLens build entry files: `Assets/Editor/HoloLensUwpBuild.cs` and `Verification/build_unity_client.py`.
- Added `Verification/recording_manifest.py`, which rejects synthetic, marker-based, static-media, incomplete, non-meter, non-HoloLens, or fileless recording manifests.
- Extended the manifest gate so `validate_manifest_file()` resolves relative paths from the manifest location and requires existing RGB/depth/pose index files plus the referenced head model file.
- Added `Verification/session_report.py`, which generates a field-session evidence report only when recording, transform, latency, failure-event, and screenshot/video evidence files are present and contract-valid.
- Added `RegistrationService/session_evidence.py`, which writes session manifests plus transform, latency, failure, and media evidence in the format required by `Verification/session_report.py`.
- Added `RegistrationService/hl2ss_payload_decoder.py`, which separates decoded HL2SS payload objects from explicit raw PV/Long Throw/AHAT decoding modes and returns validated BGR frames, meter-scale depth, aligned intrinsics, and dynamic OpenCV camera matrices for FieldSession input.
- Added `RegistrationService/hl2ss_calibration.py`, which loads local Long Throw/AHAT depth calibration evidence from the locked HL2SS fork layout, calls only `_load_calibration_rm()`, rejects missing files and invalid calibration fields, computes per-pixel normalization scale, and avoids upstream `get_calibration_rm()` download behavior.
- Extended `RegistrationService/hl2ss_payload_decoder.py` so depth normalization scale evidence can be scalar or per-pixel, with tests proving a non-uniform scale grid is passed exactly to `rm_depth_normalize()`.
- Extended `Verification/check_prereqs.py` and `Verification/prereqs.example.json` so M0 requires `calibration.depth_root` plus selected-mode local calibration files before real raw depth decoding can proceed.
- Added `RegistrationService/markerless_landmark_provider.py`, which builds production FieldSession markerless landmark evidence from accepted RGB head ROI, OpenCV LBF facemark output, and a local `MODEL`/meter head-model landmark correspondence map. It rejects bbox-only ROI evidence, mismatched source, duplicate/collinear model geometry, failed facemark fit, and out-of-bounds PV image landmarks before PnP.
- Extended `Verification/check_prereqs.py` and `Verification/prereqs.example.json` so M0 requires `landmarks.provider=opencv_lbf_68`, `landmarks.facemark_model_path`, OpenCV LBF model loadability, and `assets.head_model_landmark_map_path`.
- Added `RegistrationService/field_session_assembly.py`, which runs M0 preflight before loading runtime boundaries and then assembles the real PC-side `FieldSession` component graph from explicit prerequisite config: service, HL2SS stream session, local-calibration payload decoder, OpenCV DNN/LBF landmark provider, frame input builder, display mapping provider, Unity TCP sender, session evidence writer, and stream metrics recorder.
- Hardened the FieldSession assembly boundary so it reuses `session_runner.py` canonical module identities, marks injected-boundary or unlocked assemblies as `UnitBoundary`, and cannot be mistaken for real field acceptance.
- Added `RegistrationService/field_session_app.py`, a PC command entry for one real FieldSession registration frame. It assembles from config, rejects non-`FieldSession` component graphs before runner invocation, calls `session_runner.py`, and writes structured JSON output for sent-frame evidence or explicit blocking errors.
- Extended `RegistrationService/field_session_app.py` with `--frame-count` and `run_field_session_from_config()`, so operators can run connected multi-frame FieldSession sequences through the command entry. The command validates `frame_count` before component assembly, calls `run_registration_frame_sequence()` for multi-frame sessions, and reports per-frame sequence evidence in JSON.
- Extended `RegistrationService/field_session_app.py` with `--finish-at` and `--report-output`, so command-driven sessions can explicitly write `session.json` and export the formal report through `Verification/session_report.py` after a successful runner result. Report export requires `finish_at` before component assembly and still fails fast on missing prerequisites.
- Extended `RegistrationService/field_session_app.py` with `--screenshot` and `--recording`, so command-driven reports can explicitly include media evidence. Media references require `finish_at`, are attached only after a successful runner result, and are not written if the runner fails.
- Extended `Verification/check_prereqs.py` and `Verification/prereqs.example.json` so M0 also validates payload modes, detector runtime parameters, PV distortion coefficients, registration quality gates, Unity TCP settings, display mapping matrix, and session output metadata before FieldSession assembly can proceed.
- Tightened M0 so `session.output_dir` must be an existing directory before runtime boundaries are loaded.
- Tightened M0 so `registration.initial_pose_source` accepts only `config` or `manual_tcp`; when `manual_tcp` is selected, M0 requires explicit receiver endpoint, timeout, and payload-size evidence before FieldSession assembly can load HL2SS or 3D CV runtime boundaries.
- Updated `RegistrationService/session_evidence.py` so real recording manifests can be referenced from the data directory as absolute evidence while media files remain constrained to the session package.
- Tightened `Verification/run_field_acceptance.py` so final report/session `session_id` and `started_at` must match `prereqs.local.json`, while final `ended_at` must match the requested `finish_at`, preventing old but internally consistent session evidence from satisfying the current run.
- Tightened recording-manifest identity checks so the manifest's internal `session_id` must match configured `session.session_id` at both M0 and final field acceptance.
- Tightened recording-manifest frame coverage so final field acceptance requires RGB/depth/pose stream frame counts to cover `completed_frame_count`.
- Tightened recording-manifest depth-mode binding so M0 and final field acceptance require manifest `device.depth_modes` to include configured `streams.depth_mode`.
- Added `Verification/README.md` documenting the current hard-gate scripts and expected commands.

## Missing Preconditions

- Unity Editor with UWP/HoloLens 2 build support is not installed or not on PATH.
- Visual Studio 2022 / MSBuild UWP toolchain is not installed or not discoverable.
- CMake is not installed or not on PATH.
- Conda is not installed or not on PATH.
- The active Python runtime is not Python 3.9.16 and no RegistrationService conda environment is active.
- Open3D is not installed in the active Python runtime.
- No OpenCV DNN face/head detector model or config file is present in local prerequisite configuration.
- No OpenCV LBF facemark model or subject head-model landmark correspondence map is present in local prerequisite configuration.
- No HoloLens 2 device IP, Research Mode status, Developer Mode status, or device certificate/trust setup is available.
- Local `HL2SS-Depth-Registration` checkout exists and matches the lock; `prereqs.local.json` is still missing, so the default M0 gate cannot validate that path through local configuration yet.
- No local HoloLens calibration root is configured and no selected-mode `rm_depth_longthrow` or `rm_depth_ahat` calibration files are present through `prereqs.local.json`.
- No subject-specific or template head model asset is present for app integration.
- No real RGB/depth/pose capture dataset with manifest backing files is present for RED/GREEN regression tests.

## Implementation Boundary For First Real Milestone

When prerequisites are available, the first implementable milestone should be a non-clinical engineering prototype:

1. Unity HoloLens 2 scene displays a loaded head model and receives remote transforms.
2. PC service receives HoloLens 2 depth/RGB frames through `hl2ss`.
3. RGB head detection crops the depth frame to a head ROI.
4. Open3D generates a head point cloud and runs ICP against the model point cloud.
5. Registration result is sent to Unity only when confidence thresholds pass; otherwise the app shows an explicit registration-failed state.

## Final Verification Result

Not completed. M0 gate behavior is implemented and verified, but the full app remains blocked by missing required HoloLens 2 app development prerequisites.

## Latest Verification Result

- RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_id_must_match_prereq_config_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_started_at_must_match_prereq_config_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_ended_at_must_match_requested_finish_time_after_field_session` -> FAIL, stale but internally consistent session metadata was accepted.
- GREEN: same focused metadata command -> PASS, 3 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, existing manifest/report mismatch coverage used `session_id` and was now masked by the new metadata gate.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 47 tests after moving the manifest/report mismatch regression to non-metadata latency drift.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 71 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 320 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `screenshot_paths`, `recording_paths`, CLI `--screenshot`, and CLI `--recording` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 13 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 60 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 252 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2 --finish-at 2026-06-01T11:15:00+08:00 --report-output report.json --screenshot overlay.png --recording session.mp4` -> PASS as fail-fast behavior; command exits non-zero and reports missing prerequisites without transform/report evidence.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- GREEN: independent QA command media evidence review -> PASS, confirmed media attach order, runner-failure behavior, fail-fast CLI behavior, and no production fallback/default-success path.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, command-level `session_report`, `finish_at`, `report_output_path`, and CLI report options did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 9 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 53 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 248 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2 --finish-at 2026-06-01T11:15:00+08:00 --report-output report.json` -> PASS as fail-fast behavior; command exits non-zero and reports missing prerequisites without transform/report evidence.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `run_field_session_from_config()` and CLI `--frame-count` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 6 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 44 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 245 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2` -> PASS as fail-fast behavior; command exits non-zero and reports missing prerequisites without transform evidence.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- GREEN: independent QA multi-frame command review -> PASS, confirmed command-level multi-frame runner path, pre-build frame-count validation, per-frame JSON evidence, and no silent fallback/default-success behavior.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, `run_registration_frame_sequence()` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 14 tests after adding connected multi-frame session runner behavior.
- RED: independent QA sequence runner review -> FAIL, wrapped FieldSession collaborator acceptance and duplicate sequence ID on frame-plus-stop failure required fixes.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, added tests reproduced wrapped Open3D/Spatial Input acceptance and duplicate sequence IDs.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 18 tests after FieldSession collaborator hardening and stop-fault sequence fix.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 41 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 242 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- GREEN: independent QA connected session re-review -> PASS, confirmed FieldSession collaborator hardening and distinct sequence IDs for frame-plus-stop fault paths.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `RegistrationService/field_session_app.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 35 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 236 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json` -> PASS as fail-fast behavior; command exits non-zero with JSON error for missing prerequisites and config.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> FAIL, FieldSession assembly could not start session evidence when the real recording manifest lived outside the session output directory.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 6 tests.
- RED: independent QA FieldSession assembly review -> FAIL, assembly-local class identities, file-valued `session.output_dir`, and injected-boundary `FieldSession` labeling needed hardening.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> FAIL, added tests reproduced injected-boundary field labeling and file-valued session output issues.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, added class-identity assertions showed dynamic reload split the runner service class.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 32 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 19 tests.
- GREEN: related FieldSession/session/payload/calibration/landmark/Unity/prereq regression -> PASS, 68 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 233 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 3 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, independent QA cache-isolation test proved a prior `hl2ss` import could replace selected fork constants.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, independent QA partial-start test proved `start()` did not stop already-started ports after a later port start failure.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, `poll_most_recent()` did not exist.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, independent QA invalid-evidence test proved empty byte payloads were accepted by `poll_most_recent()`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, `record_depth_timing()` and `record_depth_frame_timing()` did not exist.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, independent QA unpolled-evidence test proved `FrameLike(packet=...)` was accepted by `record_depth_frame_timing()`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 15 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_service.py` -> PASS, 9 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 17 tests.
- RED: independent QA stream-config review -> FAIL, direct `HoloLensStreamConfig` still had a constructor-level Long Throw depth-mode default and M0 lacked explicit invalid-depth-mode coverage.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 10 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 11 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 134 tests.
- RED: independent QA T5 detector-boundary review -> FAIL, boolean ROI confidence was accepted, missing DNN net raised `AttributeError`, and detector suffix coverage was absent.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 12 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_point_cloud.py` -> PASS, 6 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 138 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 6 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 143 tests.
- RED: independent QA Open3D boundary review -> FAIL, falsey explicit Open3D boundary could be ignored and the default real Open3D import attempted.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 4 tests after requiring the default real Open3D import only when no boundary is supplied.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 6 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 143 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py` -> FAIL, `RegistrationService/registration_pipeline.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 17 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 147 tests.
- GREEN: `task-state.json` parse check -> PASS.
- GREEN: independent QA markerless registration pipeline boundary review -> PASS, no changed paths; no real HoloLens/Open3D runtime/E2E GREEN claimed.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> FAIL, boolean quality values were not rejected as non-numeric.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 19 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 29 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 148 tests.
- GREEN: independent QA SharedContracts boolean quality review -> PASS, added direct `TransformRecord` / `Registered` / `UnityDisplayMessage` regression coverage.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 22 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 151 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> FAIL, `RegistrationService/unity_display_adapter.py` did not exist and the existing production display contract still treated `W_PC` to `W_HL` as the registered overlay payload.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 42 tests.
- RED: independent QA display-transform review -> FAIL, direct Unity encoder path accepted boolean matrix values and serialized them as floats.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> FAIL, boolean matrix values were accepted by `TransformRecord.validate()` and `UnityMessageEncoder.encode()`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 24 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 9 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 44 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 159 tests.
- GREEN: independent QA boolean matrix regression fix review -> PASS, direct Unity encoder bool-matrix probe is rejected before serialization.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> FAIL, `RegistrationStatusHud.cs` did not exist and `RegistrationTcpListener` did not require or update a HUD.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 10 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 46 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 161 tests.
- GREEN: independent QA UnityClient status HUD source slice review -> PASS, no blocking findings; Unity runtime wiring remains unverified until Unity/UWP tooling is available.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> FAIL, `RegistrationHeadModelLoader.cs` did not exist and `RegistrationMessageReceiver` did not expose an explicit head-model binding API.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 12 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 48 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 163 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py` -> FAIL, `ProjectSettings/ProjectVersion.txt` and `Packages/manifest.json` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 52 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 167 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, `Verification/build_unity_client.py` and `UnityClient/Assets/Editor/HoloLensUwpBuild.cs` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 56 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 171 tests.
- GREEN: Unity build wrapper fail-fast probe -> PASS, missing Unity Editor path is rejected before any build claim.
- GREEN: independent QA Unity UWP build entry review -> PASS, no blocking findings; actual Unity build/deploy remains unverified until tooling is available.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, `HoloLensSceneValidator.cs` did not exist and the Unity build entry did not validate scene wiring before build.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 6 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 58 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 173 tests.
- GREEN: independent QA Unity scene validation build gate review -> PASS, no blocking findings; actual Unity scene execution remains unverified until Unity and scene/build settings assets are available.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and local prerequisite config.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> FAIL, `HoloLensSceneBuilder.cs` and `prepare_unity_scene.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 62 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 177 tests.
- GREEN: Unity scene-preparation wrapper fail-fast probe -> PASS, missing Unity Editor path is rejected before any scene-generation claim.
- GREEN: independent QA Unity scene preparation review -> PASS, no blocking findings; actual Unity scene generation remains unverified until Unity and a real imported head-model asset are available.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL, `import_unity_head_model.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 4 tests.
- RED: independent QA Unity head model import review -> FAIL, unsafe Windows/Unity `:` paths were accepted.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL after adding colon/ADS path coverage.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 4 tests after rejecting `:` paths.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 34 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 181 tests.
- GREEN: Unity head-model import fail-fast probe -> PASS, missing source head model path is rejected before import.
- GREEN: independent QA Unity head model import re-review -> PASS, colon/ADS path probes rejected and no scoped no-fallback/no-mock findings.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> FAIL, `prepare_unity_client.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> PASS, 21 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 184 tests.
- GREEN: Unity client preparation fail-fast probe -> PASS, missing Unity Editor is rejected before importing a head model.
- GREEN: independent QA Unity client preparation orchestrator review -> PASS, no blocking findings; actual Unity batchmode scene generation remains unverified.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> FAIL after adding unsafe path coverage, because scene builder validation had not yet been tightened.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> FAIL after adding unsafe path coverage, because orchestrator imported before scene-path validation and cleanup-on-failure was not yet verified.
- RED: independent QA Unity prepare hardening review -> FAIL, unsafe scene path and unsafe Unity target path were not rejected early enough.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL after adding source-missing plus unsafe target path coverage.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> PASS, 5 tests after path hardening.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> PASS, 5 tests after preflight and cleanup fixes.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 5 tests after target-path validation moved before source lookup.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> PASS, 25 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 188 tests.
- GREEN: independent QA Unity prepare hardening re-review -> PASS, no blocking findings; actual Unity batchmode scene generation remains unverified.
- GREEN: independent QA UnityClient project scaffold review -> PASS, no blocking findings; Unity runtime/build remains unverified until Unity/UWP tooling is available.
- GREEN: independent QA UnityClient head model loader source slice review -> PASS, no blocking findings; Unity runtime/model asset import remains unverified until prerequisites are available.
- GREEN: production no-fallback/no-mock audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and local prerequisite config.
- GREEN: vendored fork configure probes -> PASS, `HL2SSStreamSession.configure()` produced PV RGB + Long Throw or AHAT depth + Spatial Input plans with `streaming=False`.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and local prerequisite config.
- GREEN: production no-fallback/no-mock audit -> PASS, no matches.
- GREEN: independent QA backing-file gate review -> PASS, manifest file references and prerequisite reporting accepted.
- GREEN: independent QA subagent -> PASS for prior gates / BLOCKED for real HoloLens 2 E2E prerequisites.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, `RegistrationService/session_runner.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 9 tests after evidence-mode, Unity fault-send, and field-source token hardening.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_service.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 53 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 197 tests.
- GREEN: independent QA third session runner review -> PASS for the unit-boundary slice; real `FieldSession` and outdoor E2E remain blocked.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> FAIL, `RegistrationService/field_session_inputs.py` did not exist.
- RED: independent QA FieldSession input/provider review -> FAIL, duplicate dynamic loading split `HL2SSFrameRecord` class identity and source tokens between runner and input builder.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 17 tests after canonical stream-module attachment.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 53 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 205 tests.
- GREEN: independent QA FieldSession input/provider re-review -> PASS for this code slice; real `FieldSession` and outdoor E2E remain blocked.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py` -> FAIL, `RegistrationService/hl2ss_payload_decoder.py` did not exist.
- RED: explorer subagent payload-decoder review -> FAIL, initial decoder treated raw bytes as the primary path even though current stream configuration uses decoded PV/depth payload objects.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 10 tests after decoded/raw mode separation and `float32[2]` calibration validation.
- RED: independent QA payload-decoder review -> FAIL, tests did not cover `RAW_AHAT` missing decoder or `RAW_AHAT` with Long Throw mode mismatch.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 10 tests after adding AHAT coverage.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 58 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 210 tests.
- GREEN: production no-fallback/no-mock audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and local prerequisite config.

- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py` -> FAIL, `RegistrationService/hl2ss_calibration.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 23 tests after adding the local-only calibration loader, per-pixel scale-grid decoder validation, and M0 calibration file gate.
- RED: independent QA calibration-boundary review -> FAIL, non-uniform per-pixel scale/depth coverage and AHAT `FACTOR` fail-fast coverage needed.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 76 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 216 tests.
- GREEN: production no-fallback/no-mock/download audit -> PASS, no matches in scoped production paths.
- GREEN: independent QA calibration-boundary re-review -> PASS; real HoloLens calibration-backed decoding and outdoor E2E remain blocked by missing prerequisites.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, `RegistrationService/markerless_landmark_provider.py` did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 4 tests after adding the provider and local landmark correspondence map boundary.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, PV image landmarks outside the frame were accepted.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, M0 did not require facemark/model-map prerequisites.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 8 tests after adding image-bound checks, prerequisite-config provider assembly, and explicit ROI detector requirement.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 14 tests.
- RED: independent QA markerless landmark provider review -> FAIL, M0 facemark loadability, correspondence source, degenerate geometry, and ROI semantic checks needed hardening.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, mismatched correspondence source and bbox-only ROI evidence were accepted.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, M0 did not verify facemark model loadability.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 10 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 15 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 51 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 228 tests.
- GREEN: production no-fallback/no-mock/download audit -> PASS, no scoped production-path matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS as fail-fast behavior; command exits non-zero and reports missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.

## Field Acceptance Workflow Entry Update

- Added `apps/hololens2-head-registration/Verification/run_field_acceptance.py` as the strict operator-facing acceptance entry.
- It runs M0 prerequisites first, then prepares the UnityClient from the validated subject head model in `prereqs.local.json`, runs the Unity UWP build wrapper, runs the connected PC FieldSession, and requires finished report/media evidence before returning `ok=true`.
- It stops before Unity/PC work when prerequisites are missing, stops before build/FieldSession when Unity preparation fails, and refuses report claims without `finish_at`, media references, report output evidence, positive registered transform count, and matching frame count.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, `run_field_acceptance.py` did not exist.
- RED: independent QA field acceptance workflow review -> FAIL, report output file existence and non-empty media references were not enforced before `ok=true`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, added tests reproduced acceptance of absent report file and empty report media.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 7 tests.
- GREEN: related workflow/command/Unity/prereq/task-artifact tests -> PASS, 51 tests.
- GREEN: full Verification discovery -> PASS, 259 tests.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON with missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and local config.
- GREEN: independent QA field acceptance workflow re-review -> PASS, confirmed M0 gate order, Unity prepare-stop behavior, report path/file checks, non-empty media checks, no static transform/default pass, and BDD/RED/GREEN evidence.
- Remaining blocker: real outdoor no-marker E2E still requires actual Unity/UWP tooling, HoloLens device config, target conda runtime, Open3D, calibration files, detector/facemark/model-map assets, subject head model, outdoor RGB/depth/pose evidence, and screenshot/recording media.

## Unity UWP Build Artifact Gate Update

- Strengthened `apps/hololens2-head-registration/Verification/build_unity_client.py` so a zero Unity batchmode return code is not enough.
- The build wrapper now returns `UnityBuildRecord` only after the generated output contains a `.sln` file and `Package.appxmanifest`.
- `run_field_acceptance.py` now consumes that build record and stops before PC FieldSession if Unity build evidence is missing or mismatched.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, `run_build()` had no process runner seam and no artifact verification.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 9 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance could continue after an empty Unity builder return.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 9 tests.
- GREEN: related Unity/acceptance/task-artifact tests -> PASS, 31 tests.
- GREEN: full Verification discovery -> PASS, 263 tests.
- GREEN: independent QA Unity UWP build artifact gate review -> PASS; QA-suggested manifest-only regression was added so `.sln` without `Package.appxmanifest` is covered by formal tests.
- Remaining blocker: the actual Unity batchmode run, MSBuild packaging, app deployment, and device launch still require Unity/UWP tooling and HoloLens access.

## UWP App Package Gate Update

- Added `apps/hololens2-head-registration/Verification/package_unity_uwp.py`.
- It runs MSBuild against the Unity-generated UWP `.sln` and `Package.appxmanifest`, targeting Release ARM64 sideload bundle generation.
- MSBuild return code 0 is not sufficient; package output must contain exactly one primary `.appx/.appxbundle/.msix/.msixbundle` app package outside dependency folders.
- `run_field_acceptance.py` now runs the package step after Unity build evidence and before PC FieldSession.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py` -> FAIL, package entry did not exist.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py` -> PASS, 4 tests.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance had no MSBuild/package evidence step.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 9 tests.
- GREEN: related package/build/acceptance/task-artifact tests -> PASS, 26 tests.
- GREEN: full Verification discovery -> PASS, 268 tests.
- GREEN: independent QA UWP app package gate review -> PASS, confirmed package evidence is enforced before FieldSession and no default-pass/static-transform path was introduced.
- Remaining blocker: HoloLens install/start still requires Device Portal or deployment tooling plus the real device.

## Cleanup Preview

- `task-closeout-cleanup` preview was run again after the command-level media evidence slice, QA re-review, docs, and final verification update.
- Apply was not run because the task is blocked rather than completed.
- Preview would keep only `task.md` and `execution-log.md` by default and delete `request-analysis.md`, `prd.md`, `dev-plan.md`, `test-plan.md`, `task-state.json`, `test-report.md`, `bug-regression-evidence.md`, and `verification-report.md`; those files are required durable outputs for this user-requested workflow and must be retained.
- Python `__pycache__` directories created by verification were cleaned after tests.
- Latest preview after the Device Portal running-process gate returned `status: ready`; apply was not run because the project is still blocked on real HoloLens/Unity/Open3D prerequisites and the listed planning/test documents must remain available.

## HoloLens Device Portal Deploy Gate Update

- Added `apps/hololens2-head-registration/Verification/deploy_hololens_app.py`.
- It uploads the MSBuild app package to HoloLens Device Portal, polls install state, verifies the installed PackageFamilyName/PackageFullName, and launches the UWP app through Device Portal.
- `run_field_acceptance.py` now requires device deploy evidence between MSBuild package evidence and PC FieldSession.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> FAIL, deploy entry did not exist.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance had no device deploy gate.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 5 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py` -> PASS, 4 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 10 tests.
- GREEN: related deploy/package/build/acceptance/task-artifact tests -> PASS, 32 tests.
- GREEN: full Verification discovery -> PASS, 278 tests.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON at prerequisite gate.
- RED: independent QA HoloLens Device Portal deploy gate review -> FAIL, install-state HTTP 200 with `Success=false` could still proceed to package query and app launch.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> FAIL, added regression reproduced failed install-state continuation.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 6 tests after rejecting failed install-state bodies before package query.
- GREEN: focused deploy/workflow regression -> PASS, 14 tests.
- GREEN: full Verification discovery -> PASS, 279 tests.
- Remaining blocker: real HoloLens install/start still needs a built app package, Device Portal credentials/trusted certificate, physical HoloLens access, and the existing real field prerequisites.

## Device Portal Prerequisite Config Gate Update

- M0 now treats Device Portal deployment settings as explicit local prerequisites:
  - `device_portal.url`
  - `device_portal.username`
  - `device_portal.password_env`
  - `device_portal.package_family_name`
  - `device_portal.app_id`
  - `device_portal.process_image_name`
  - `device_portal.install_poll_count`
- `prereqs.example.json` now documents the Device Portal section and keeps the secret out of config by using an environment variable name.
- `run_field_acceptance.py` can read deployment settings from `prereqs.local.json`; conflicting CLI/config values stop before deployment.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, M0 did not enforce Device Portal config/password env evidence.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, workflow could not deploy from config-only Device Portal evidence.
- GREEN: focused prereq tests -> PASS, 17 tests.
- GREEN: focused field acceptance tests -> PASS, 12 tests.
- GREEN: field-session assembly regression -> PASS with updated config evidence.
- GREEN: related prereq/acceptance/deploy/task-artifact tests -> PASS, 42 tests.
- GREEN: independent QA Device Portal prerequisite config gate review -> PASS, no blocking findings.
- Remaining blocker: this still needs a real Device Portal URL, trusted certificate, password env var, app package identity, physical HoloLens access, and the existing Unity/Open3D/live-data prerequisites for actual field acceptance.

## Device Portal Running Process Gate Update

- Added `device_portal.process_image_name` to local prerequisite config and `prereqs.example.json`.
- `deploy_hololens_app.py` now treats app launch as incomplete until Device Portal `/api/resourcemanager/processes` contains the configured Unity process image name with a positive process id.
- `run_field_acceptance.py` now carries `process_image_name`, `process_id`, and `running=true` deploy evidence into the acceptance record and stops before PC FieldSession if that evidence is missing or mismatched.
- RED: focused deploy/prereq/workflow tests failed because production config and evidence records did not yet know `process_image_name`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 7 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py` -> PASS, 4 tests.
- GREEN: focused prereq/workflow/assembly regression -> PASS, 33 tests.
- GREEN: full Verification discovery -> PASS, 283 tests.
- GREEN: independent QA Device Portal running-process gate review -> PASS, no blocking findings.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- Remaining blocker: real process visibility still needs a built Unity app package, Device Portal credentials/trusted certificate, physical HoloLens access, and the existing field prerequisites.

## Field Media Signature Gate Update

- `SessionEvidenceWriter.add_media_reference()` now validates media file signatures after checking file existence and supported extension.
- `Verification/session_report.py` now revalidates media signatures while building a report, so edited `session.json` evidence cannot bypass the writer gate.
- Screenshots must expose PNG or JPEG signatures; recordings must expose MP4/MOV `ftyp` or MKV EBML signatures.
- RED: focused session evidence/report tests failed because invalid `.png`/`.mp4` byte signatures were accepted.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 3 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 7 tests.
- GREEN: related field-session/acceptance/session-runner regression -> PASS, 43 tests.
- GREEN: full Verification discovery -> PASS, 284 tests.
- GREEN: independent QA Field Media Signature Gate review -> PASS, no blocking findings.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- Remaining blocker: real media evidence still needs the live HoloLens/Unity session and actual screenshot/recording capture.

## Field Acceptance Report Output Consistency Gate Update

- `run_field_acceptance.py` now reads the actual `report_output` JSON file after FieldSession returns.
- The report file must be a JSON object and must contain every field/value returned in the FieldSession `report` evidence.
- Extra fields are rejected so the exported report cannot include stale session evidence beyond the returned summary.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, stale report-output JSON with mismatched `registered_transform_count` was accepted.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 13 tests.
- GREEN: related field-session/report/evidence regression -> PASS, 23 tests.
- GREEN: full Verification discovery -> PASS, 285 tests.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- Remaining blocker: real report-output consistency still needs a live FieldSession that writes the actual outdoor report.
- GREEN: independent QA Field Acceptance Report Output Consistency Gate review -> PASS, no blocking findings.

## Field Acceptance Requested Media Gate Update

- `run_field_acceptance.py` now verifies that every requested screenshot and recording path is represented in the returned field report media evidence.
- It also verifies that every returned report media reference corresponds to a screenshot or recording path passed into this acceptance run.
- Absolute input paths can match relative report references by suffix, so `D:/.../media/overlay.png` matches `media/overlay.png`.
- Stale or unrelated media names, extra unrequested media references, and longer old-session paths such as `old/session/media/overlay.png` fail before `ok=true`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, report media `media/old-overlay.png` was accepted for requested screenshot `media/overlay.png`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 14 tests.
- RED: independent QA requested media review -> FAIL, extra stale report media could pass when requested media was also present and suffix matching was too broad.
- RED: focused workflow regression -> FAIL, added extra unrequested media test and reproduced missing `FieldAcceptanceError`.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 16 tests after bidirectional matching and longer stale-path coverage.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 39 tests.
- GREEN: full Verification discovery -> PASS, 288 tests.
- GREEN: current-environment acceptance CLI probe -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Requested Media Gate re-review -> PASS, no blocking findings.
- Remaining blocker: real requested-media matching still needs live HoloLens/Unity media output.

## Field Acceptance Report Quality Schema Gate Update

- `session_report.py` now exports transform age and consecutive-pass-frame summary fields alongside ROI confidence, valid depth points, ICP fitness, PnP reprojection error, ICP RMSE, latency, failure, and media evidence.
- `run_field_acceptance.py` now rejects skeletal report evidence before `ok=true`.
- The acceptance workflow requires full latency average/max, `latency.record_count == completed_frame_count`, positive failure events, matching failure code counts, quality/error summaries, and threshold compliance through `SharedContracts.DEFAULT_THRESHOLDS`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> FAIL, report quality summary did not export `max_transform_age_ms`.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, skeletal report evidence without quality/errors/full latency was accepted.
- GREEN: focused report tests -> PASS, 7 tests.
- GREEN: focused field acceptance workflow tests -> PASS, 20 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 43 tests.
- GREEN: task artifact tests -> PASS, 4 tests.
- GREEN: full Verification discovery -> PASS, 292 tests.
- GREEN: current-environment acceptance CLI and prerequisite probes -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Report Quality Schema Gate review -> PASS, no blocking findings.
- Remaining blocker: real report quality schema acceptance still needs a live outdoor FieldSession with real HoloLens RGB/depth, transform, latency, failure, and media evidence.

## Field Acceptance Registered Count Gate Update

- `run_field_acceptance.py` now rejects reports where `registered_transform_count` is below `SharedContracts.DEFAULT_THRESHOLDS.consecutive_pass_frames`.
- `run_field_acceptance.py` now rejects reports where `registered_transform_count` exceeds `completed_frame_count`.
- The positive field acceptance fixture now reports three registered transforms for three completed frames and three consecutive passing frames.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, two registered transforms for a three-frame run and four registered transforms for a three-frame run were accepted.
- GREEN: focused field acceptance workflow tests -> PASS, 22 tests.
- GREEN: focused session report tests -> PASS, 7 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 45 tests.
- GREEN: task artifact tests -> PASS, 4 tests.
- GREEN: full Verification discovery -> PASS, 294 tests.
- GREEN: current-environment acceptance CLI and prerequisite probes -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Registered Count Gate review -> PASS, no blocking findings.
- Remaining blocker: real registered-count acceptance still needs live HoloLens RGB/depth frames producing registered transform logs from the actual outdoor session.

## Field Acceptance Frame Results Evidence Gate Update

- `run_field_acceptance.py` now requires returned FieldSession evidence to carry `status=FrameSequenceSent` and `evidence_mode=FieldSession`.
- `start_sequence_id` must match the requested `sequence_id`.
- `frame_results` must be a list whose length matches `completed_frame_count`.
- Per-frame sequence ids must be contiguous, per-frame Unity bytes must be positive, top-level `unity_bytes_sent` must equal the per-frame sum, and top-level `latency_ms` must equal max per-frame latency.
- RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, missing frame results, non-contiguous sequence IDs, and mismatched Unity bytes were accepted.
- GREEN: focused field acceptance workflow tests -> PASS, 25 tests.
- RED: independent QA frame-results evidence review -> FAIL, production rejected all requested invalid paths but saved regression tests were incomplete.
- GREEN: focused field acceptance workflow tests -> PASS, 31 tests after adding saved coverage for wrong status, wrong evidence mode, start sequence mismatch, frame count mismatch, non-positive per-frame bytes, and latency mismatch.
- GREEN: focused FieldSession command tests -> PASS, 13 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 54 tests.
- GREEN: task artifact tests -> PASS, 4 tests.
- GREEN: full Verification discovery -> PASS, 303 tests.
- GREEN: current-environment acceptance CLI and prerequisite probes -> expected non-zero JSON at prerequisite gate.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Frame Results Evidence Gate re-review -> PASS, no blocking findings.
- Remaining blocker: real per-frame acceptance still needs live HoloLens RGB/depth frames and Unity transport sends from the actual outdoor session.

## Field Acceptance Session Manifest Evidence Gate Update

- `run_field_acceptance.py` now requires returned FieldSession evidence to include `session_manifest`.
- The `session_manifest` must point to an existing `session.json`.
- Field acceptance rebuilds the canonical report from `session_manifest` and rejects returned reports that do not exactly match the rebuilt report.
- The exported `report_output` file must exactly match the returned report evidence; extra stale fields are rejected.
- Direct FieldSession finish without report export now requires the returned `session_manifest` file to exist before returning finalized evidence.
- The positive field acceptance fixture now writes a real session evidence bundle with `session.json`, transform/latency/failure logs, outdoor recording manifest backing files, and media signature evidence.
- RED: focused manifest tests -> FAIL, missing `session_manifest`, missing manifest file, and manifest/report mismatch were accepted.
- RED: focused report-output exact-match test -> FAIL, an extra `stale_extra_field` in the report output file was accepted.
- RED: focused direct-finish test -> FAIL, direct FieldSession finish accepted a missing `session_manifest` file.
- GREEN: focused manifest tests -> PASS, 3 tests.
- GREEN: focused report-output exact-match test -> PASS, 1 test.
- GREEN: focused direct-finish test -> PASS, 1 test.
- GREEN: focused field acceptance workflow tests -> PASS, 35 tests.
- GREEN: focused FieldSession command tests -> PASS, 14 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 59 tests.
- GREEN: full Verification discovery -> PASS, 308 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Session Manifest Evidence Gate review -> PASS, no blocking findings.
- Remaining blocker: real manifest-bound acceptance still needs live HoloLens RGB/depth frames, Unity transport sends, and field media from the actual outdoor session.

## Field Acceptance Session Output Directory Binding Update

- `run_field_acceptance.py` now requires `session.output_dir` from the prerequisite config used by the acceptance run.
- The configured `session.output_dir` must exist as a directory.
- Returned `session_manifest` must resolve exactly to `session.output_dir/session.json`.
- A complete old-session manifest from another directory is rejected even when it can regenerate the returned report.
- RED: focused stale-manifest test -> FAIL, old-directory `session_manifest` was accepted.
- GREEN: focused stale-manifest test -> PASS, 1 test.
- GREEN: focused field acceptance workflow tests -> PASS, 36 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 60 tests.
- GREEN: full Verification discovery -> PASS, 309 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Session Output Directory Binding review -> PASS, no blocking findings.
- Remaining blocker: real session-output binding still needs live HoloLens RGB/depth frames, Unity transport sends, and a finalized session from the actual outdoor run.

## Field Acceptance Requested Media Signature Gate Update

- `run_field_acceptance.py` now validates requested screenshot/recording paths from the current acceptance command after report-media matching succeeds.
- Requested media must exist, use a supported screenshot/recording suffix, expose valid PNG/JPEG or MP4/MOV/MKV signature bytes, and resolve to the same actual file as report media under the configured `session.output_dir`.
- Valid report/session media can no longer stand in for a missing, invalid, unsupported, or same-named outside-session media file passed to this run.
- The positive field acceptance fixtures now request the actual session media file and use signature-valid PNG/MP4 bytes for media evidence, while missing/invalid requested-media cases remain covered as negative tests.
- RED: focused requested-media tests -> FAIL, missing requested screenshot files and invalid requested screenshot/recording signatures were accepted.
- GREEN: focused requested-media tests -> PASS, 9 tests.
- RED: independent QA requested-media signature review -> FAIL, suffix-only matching accepted same trailing media paths outside `session.output_dir`, and durable coverage missed unsupported suffix, missing recording, and invalid JPEG/MOV/MKV requested signatures.
- RED: same-file focused regression -> FAIL, a valid outside-session same-name screenshot was accepted.
- GREEN: same-file focused regression -> PASS, 1 test.
- GREEN: focused field acceptance workflow tests -> PASS, 43 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 67 tests.
- GREEN: full Verification discovery -> PASS, 316 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Requested Media Signature Gate re-review -> PASS, no blocking findings.
- Remaining blocker: real requested-media signature acceptance still needs live HoloLens/Unity screenshot or recording files from the actual outdoor run.

## Field Acceptance Recording Manifest Binding Update

- `run_field_acceptance.py` now requires `test_data.outdoor_recording_manifest` from the prerequisite config used by the acceptance run.
- The returned field report's `recording_manifest` must resolve to that same configured file, whether the report stores it as a relative session path or an absolute path.
- A different but valid recording manifest can no longer be written into `session.json` and returned as current-run evidence.
- RED: focused recording-manifest mismatch test -> FAIL, a different valid recording manifest was accepted.
- GREEN: focused recording-manifest mismatch test -> PASS, 1 test.
- GREEN: focused field acceptance workflow tests -> PASS, 44 tests.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 68 tests.
- GREEN: full Verification discovery -> PASS, 317 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Field Acceptance Recording Manifest Binding review -> PASS, no blocking findings.
- Remaining blocker: real recording-manifest binding still needs the actual outdoor HoloLens RGB/depth/pose manifest and backing files from the field run.

## Field Acceptance Session Metadata Binding Update

- `run_field_acceptance.py` now requires final report/session `session_id` to match configured `session.session_id`.
- Final report/session `started_at` must match configured `session.started_at`.
- Final report/session `ended_at` must match the requested `finish_at` for the current acceptance command.
- A stale but internally consistent `session.json`, returned report, and report output can no longer satisfy the current run when its identity or timestamps come from an old session.
- The existing session-manifest report mismatch regression now mutates latency evidence instead of metadata, keeping that gate independent from the new metadata checks.
- RED: focused metadata mismatch tests -> FAIL, stale but internally consistent `session_id`, `started_at`, and `ended_at` were accepted.
- GREEN: focused metadata mismatch tests -> PASS, 3 tests.
- RED: focused field acceptance workflow regression -> FAIL, the older manifest/report mismatch test used `session_id` and was masked by the new metadata gate.
- GREEN: focused field acceptance workflow tests -> PASS, 47 tests after moving the manifest/report mismatch regression to non-metadata latency drift.
- GREEN: related field-session/report/evidence/workflow regression -> PASS, 71 tests.
- GREEN: full Verification discovery -> PASS, 320 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- RED: independent QA Field Acceptance Session Metadata Binding review -> FAIL, docs still described the prior recording-manifest slice.
- GREEN: independent QA Field Acceptance Session Metadata Binding re-review -> PASS, docs now record session metadata binding, TC-M8-27, and 47/71/320-test evidence.
- Remaining blocker: real session-metadata binding still needs the actual outdoor HoloLens run, finalized session manifest, and real report/media evidence from the field run.

## Recording Manifest Session Identity Binding Update

- `recording_manifest.validate_manifest_file()` now accepts an expected session id and fails when manifest JSON `session_id` differs.
- `check_prereqs.py` now emits `test_data.outdoor_recording_manifest.session_id` when a structurally valid real recording manifest belongs to a different configured session.
- `run_field_acceptance.py` now revalidates the final bound recording manifest against configured `session.session_id`, so same-file stale recording evidence cannot pass by path alone.
- RED: focused field acceptance recording-manifest session-id test -> FAIL, same-path manifest with stale internal `session_id` was accepted.
- RED: focused M0 recording-manifest session-id test -> FAIL, M0 did not report `test_data.outdoor_recording_manifest.session_id`.
- GREEN: focused workflow and M0 recording-manifest session-id tests -> PASS, 1 test each.
- GREEN: focused field acceptance workflow tests -> PASS, 48 tests.
- GREEN: related recording/prereq/report/workflow regression -> PASS, 78 tests.
- GREEN: full Verification discovery -> PASS, 322 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Recording Manifest Session Identity Binding review -> PASS, no blocking findings.
- Remaining blocker: real recording-manifest identity binding still needs the actual outdoor HoloLens RGB/depth/pose manifest and backing files from the field run.

## Recording Manifest Completed Frame Coverage Update

- `recording_manifest.validate_manifest_file()` and `validate_manifest()` now accept `expected_min_frame_count`.
- RGB, depth, and pose `frame_count` values must cover the expected frame count when the validator is called with one.
- `run_field_acceptance.py` now passes FieldSession `completed_frame_count` into final recording-manifest revalidation.
- RED: focused recording manifest expected-frame-count test -> FAIL, validator had no expected frame-count gate.
- RED: focused field acceptance frame-count test -> FAIL, three completed frames passed with a one-frame RGB/depth/pose recording manifest.
- GREEN: focused manifest and workflow frame-count tests -> PASS, 1 test each.
- GREEN: focused field acceptance workflow tests -> PASS, 49 tests.
- GREEN: related recording/prereq/report/workflow regression -> PASS, 80 tests.
- GREEN: full Verification discovery -> PASS, 324 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Recording Manifest Completed Frame Coverage review -> PASS, no blocking findings.
- Remaining blocker: real completed-frame coverage still needs actual outdoor HoloLens RGB/depth/pose recordings from the field run.

## Recording Manifest Depth Mode Binding Update

- `recording_manifest.validate_manifest_file()` and `validate_manifest()` now accept `expected_depth_mode`.
- Recording manifest `device.depth_modes` must include the configured depth mode when the validator is called with one.
- `check_prereqs.py` now emits `test_data.outdoor_recording_manifest.depth_mode` for a structurally valid recording manifest that does not match configured `streams.depth_mode`.
- `run_field_acceptance.py` now loads `streams.depth_mode` from prerequisite config and passes it into final recording-manifest revalidation.
- RED: focused recording manifest expected-depth-mode test -> FAIL, validator had no expected depth-mode gate.
- RED: focused field acceptance depth-mode test -> FAIL, AHAT config accepted LONG_THROW-only manifest evidence.
- RED: focused M0 depth-mode test -> FAIL, M0 did not report `test_data.outdoor_recording_manifest.depth_mode`.
- GREEN: focused manifest, workflow, and M0 depth-mode tests -> PASS, 1 test each.
- GREEN: focused field acceptance workflow tests -> PASS, 50 tests.
- GREEN: related recording/prereq/report/workflow regression -> PASS, 83 tests.
- GREEN: full Verification discovery -> PASS, 327 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Recording Manifest Depth Mode Binding review -> PASS, no blocking findings.
- Remaining blocker: real depth-mode binding still needs actual AHAT or Long Throw HoloLens recording evidence from the field run.

## Unity Scene Artifact Gate Update

- `prepare_unity_scene.py` now requires the generated `.unity` scene asset and non-empty Unity scene log after a zero Unity process return code.
- `prepare_unity_client.py` now fails and removes imported head-model files if scene generation returns without the required scene/log artifacts.
- `run_field_acceptance.py` now validates UnityClient prepare evidence, imported files, generated scene asset, requested scene log path, and non-empty scene log before build/package/deploy/FieldSession.
- RED: focused Unity scene prepare tests -> FAIL, scene generation had no injectable process runner or generated artifact gate.
- RED: focused UnityClient prepare tests -> FAIL, scene generation could return without required scene artifacts.
- RED: focused field acceptance scene-evidence test -> FAIL, missing scene evidence reached later device configuration checks.
- RED: independent QA Unity Scene Artifact Gate review -> FAIL, missing durable coverage for missing/empty scene-log gates.
- GREEN: focused scene prepare tests -> PASS, 9 tests.
- GREEN: focused UnityClient prepare tests -> PASS, 8 tests.
- GREEN: focused field acceptance workflow tests -> PASS, 53 tests.
- GREEN: related Unity/deploy/field-acceptance regression -> PASS, 98 tests.
- GREEN: full Verification discovery -> PASS, 337 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Unity Scene Artifact Gate re-review -> PASS, no blocking findings.
- Remaining blocker: real scene artifact proof still needs Unity Editor/UWP toolchain, HoloLens runtime deployment, and a real imported head-model asset.

## Unity Display Timeout And Invalid Message Fault Gate Update

- `RegistrationMessageReceiver.cs` now exposes `MarkTransformExpired()` to hide the head model and report `Paused/TRANSFORM_EXPIRED`.
- `RegistrationTcpListener.cs` now starts a 300 ms watchdog only after valid registered messages and expires stale registered overlays through the receiver.
- `RegistrationMessageReceiver.cs` now exposes `MarkFaulted()` so invalid JSON, transform, or quality messages after a valid registration hide the model and set an explicit `Fault`.
- `RegistrationTcpListener.cs` now routes invalid message exceptions through `receiver.MarkFaulted(...)`, clears timeout tracking, and updates the HUD.
- RED: focused UnityClient source tests -> FAIL, no transform-expiration API or listener watchdog existed.
- GREEN: focused UnityClient source tests -> PASS, 14 tests after adding expiration behavior.
- RED: independent QA Unity Display Timeout Gate review -> FAIL, invalid messages after a registered transform could leave the model visible.
- RED: focused UnityClient source test after QA finding -> FAIL, no `MarkFaulted()` API and listener catch path did not hide the model through the receiver.
- GREEN: focused UnityClient source tests -> PASS, 16 tests.
- GREEN: related Unity/deploy/field workflow regression -> PASS, 119 tests.
- GREEN: full Verification discovery -> PASS, 341 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Unity Display Timeout Gate re-review -> PASS, no blocking findings.
- Remaining blocker: Unity runtime behavior still needs PlayMode or HoloLens deployment after the Unity/UWP toolchain is available.

## Unity Wire JSON Finite Gate Update

- SharedContracts now reject non-numeric, non-finite, and non-integer count quality evidence for non-registered `Warning`, `Paused`, and `Fault` results before Unity serialization.
- Non-registered results can still carry finite low-quality metrics; the threshold quality gate remains blocking only for `Registered` overlays.
- `UnityMessageEncoder` now emits strict JSON with `allow_nan=False`, so `NaN` and `Infinity` cannot be sent over the Unity TCP wire path.
- RED: focused SharedContracts non-registered quality test -> FAIL, `NaN/Infinity` failure-state quality evidence was accepted.
- RED: focused Unity transport non-finite failure quality test -> FAIL, encoder did not reject non-finite failure quality before output.
- GREEN: focused SharedContracts/Unity transport tests -> PASS, 35 tests.
- GREEN: related Unity transport/session tests -> PASS, 23 tests.
- GREEN: related contract/transport/session/field workflow regression -> PASS, 128 tests.
- GREEN: full Verification discovery -> PASS, 344 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Unity Wire JSON Finite Gate review -> PASS, no blocking findings.
- Remaining blocker: Unity runtime parsing still needs real Unity TCP receive validation on HoloLens or PlayMode.

## Unity Wire Timestamp Int64 Gate Update

- `RegistrationMessageReceiver.cs` now uses C# `long` for Unity wire `sent_timestamp_ms` and result `timestamp_ms` fields, preventing PC epoch-millisecond values from overflowing 32-bit DTO fields.
- SharedContracts now routes frame, pose, transform, failure, Unity sequence, and Unity sent timestamp values through a shared non-negative integer validator that rejects Python boolean values.
- `UnityMessageEncoder` tests now prove registered transform and non-registered failure payloads preserve epoch-millisecond timestamp values larger than `Int32.MaxValue`.
- RED: focused UnityClient source tests -> FAIL, Unity DTOs still used `int sent_timestamp_ms` and `int timestamp_ms`.
- RED: focused SharedContracts/Unity transport timestamp tests -> FAIL, boolean timestamp evidence was accepted because Python `bool` is an `int` subclass.
- GREEN: focused UnityClient source, SharedContracts, and Unity transport tests -> PASS, 56 tests.
- GREEN: related Unity transport/session/display/field workflow regression -> PASS, 149 tests.
- GREEN: full Verification discovery -> PASS, 349 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Unity Wire Timestamp Int64 Gate review -> PASS, no blocking findings.
- Remaining blocker: Unity runtime deserialization still needs PlayMode or HoloLens deployment after the Unity/UWP toolchain is available.

## Manual Coarse Alignment Audit Gate Update

- `InitialPoseRecord.to_dict()` now carries `marker_points_used`, so accepted PnP and manual initial-pose records preserve markerless evidence.
- `SessionEvidenceWriter` now creates `logs/initial_pose.jsonl`, exposes `append_initial_pose()`, validates initial-pose rows through the production initial-pose contract, and writes `initial_pose_log` into `session.json`.
- `session_runner.py` now appends initial-pose evidence before each registered transform in both single-frame and multi-frame session paths.
- `session_report.py` now requires initial-pose evidence, enforces one initial-pose row per registered transform, and exports initial-pose mode counts plus manual coarse alignment timestamp/operator/reason/`marker_points_used=false` evidence.
- RED: focused initial-pose/session evidence/session report/session runner tests -> FAIL, no durable initial-pose log/report chain existed.
- GREEN: focused initial-pose/session evidence/session report/session runner tests -> PASS, 39 tests.
- GREEN: related session/report/field acceptance workflow regression -> PASS, 103 tests.
- GREEN: full Verification discovery -> PASS, 353 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- RED: independent QA Manual Coarse Alignment Audit Gate review -> FAIL, final report manual records omitted `marker_points_used=false`.
- GREEN: focused session evidence/session report tests after QA finding -> PASS, 14 tests.
- GREEN: final focused initial-pose/session evidence/session report/session runner tests -> PASS, 39 tests.
- GREEN: final related session/report/field acceptance workflow regression -> PASS, 103 tests.
- GREEN: final full Verification discovery -> PASS, 353 tests.
- GREEN: independent QA Manual Coarse Alignment Audit Gate re-review -> PASS, no blocking findings.
- Remaining blocker: live operator-driven manual coarse alignment still needs Unity/HoloLens runtime and real outdoor session evidence.

## Explicit Manual Initial Pose Input Gate Update

- `MarkerlessRegistrationPipelineInput` now accepts an explicit `manual_initial_pose` evidence object and uses it only when supplied.
- PnP failure without explicit manual evidence still fails before ICP, preserving the no-fallback default.
- `HoloLensFrameInputBuilder` can build a pipeline input from explicit manual initial-pose evidence without calling the landmark provider.
- `field_session_assembly.py` loads optional prerequisite config `initial_pose` evidence into the production frame builder, requiring `ManualCoarseAlignment`, `MODEL -> W_PC`, finite `reprojection_error_px`, operator id, manual reason, and `marker_points_used=false`.
- RED: focused pipeline/field input tests -> FAIL, no `manual_initial_pose` input path existed.
- RED: focused field assembly tests -> FAIL, prerequisite config `initial_pose` was ignored.
- GREEN: focused registration pipeline, field-session input, and field-session assembly tests -> PASS, 20 tests.
- GREEN: related registration/field-session/field-acceptance regression -> PASS, 105 tests.
- GREEN: full Verification discovery -> PASS, 360 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- RED: independent QA Explicit Manual Initial Pose Input Gate review -> FAIL, marker evidence was silently coerced to false and non-finite manual reprojection evidence could reach ICP validation.
- GREEN: focused regression tests after QA fixes -> PASS, 20 tests.
- GREEN: final related initial-pose/PnP/Open3D/ICP/pipeline/field-session/field-acceptance regression -> PASS, 127 tests.
- GREEN: final full Verification discovery -> PASS, 360 tests.
- GREEN: independent QA Explicit Manual Initial Pose Input Gate re-review -> PASS, no blocking findings.
- Remaining blocker: Unity/HoloLens operator UI for collecting manual alignment still needs real runtime work and field evidence.

## Unity Manual Coarse Alignment Operator Control Gate Update

- Added `ManualCoarseAlignmentController.cs` to expose explicit Unity-side operator APIs for beginning manual alignment, applying finite translation/rotation deltas, setting the required `W_HL -> W_PC` mapping, and capturing manual initial-pose JSON.
- Capture now composes the displayed `MODEL -> W_HL` head-model pose through the supplied display-to-control mapping and exports `ManualCoarseAlignment` evidence as `MODEL -> W_PC` with `marker_points_used=false`.
- `RegistrationHeadModelLoader`, `HoloLensSceneBuilder`, and `HoloLensSceneValidator` now bind and validate the manual controller so generated scenes cannot omit it silently.
- RED: focused Unity source/scene tests -> FAIL, manual controller source, loader binding, and scene builder component were missing.
- GREEN: focused Unity source, scene, and build-entry tests -> PASS, 38 tests.
- GREEN: related Unity/source/scene/build/project/transport/shared-contract/field-acceptance regression -> PASS, 142 tests.
- GREEN: full Verification discovery -> PASS, 363 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: independent QA Unity ManualCoarseAlignment source-level review -> PASS, no blocking findings.
- Remaining blocker: actual HoloLens operator UI, Unity compilation/PlayMode, HoloLens deployment, real head model, and live outdoor manual capture evidence are still unavailable.

## Unity Manual Pose Operator Panel And TCP Send Gate Update

- Added `ManualInitialPoseTcpSender.cs` so Unity can send captured `ManualCoarseAlignment` JSON to a configured PC endpoint over newline-delimited TCP.
- Added `ManualCoarseAlignmentOperatorPanel.cs` to wire operator id, manual reason, reprojection input, begin/capture buttons, nudge buttons, and yaw buttons to the manual alignment controller and sender.
- `HoloLensSceneBuilder.cs` now requires `--manual-pose-host`, `--manual-pose-port`, and `--manual-pose-timeout-s`, creates the sender/panel/UI controls, and serializes all required bindings.
- `HoloLensSceneValidator.cs` now requires sender/panel components, PC endpoint fields, and operator panel references before build.
- `prepare_unity_scene.py`, `prepare_unity_client.py`, `run_field_acceptance.py`, and `prereqs.example.json` now carry `manual_initial_pose_transport` evidence into scene generation.
- RED: focused Unity source/scene/prepare/build tests -> FAIL, sender/panel scripts and endpoint config fields were missing.
- GREEN: focused Unity source, scene prepare, prepare client, and build-entry tests -> PASS, 50 tests.
- GREEN: related field-acceptance/check-prereq/Unity regression -> PASS, 122 tests.
- GREEN: full Verification discovery -> PASS, 367 tests.
- GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- RED: independent QA review -> FAIL, `HoloLensSceneValidator.cs` missed the eight nudge/yaw button bindings consumed by the operator panel.
- GREEN: focused validator regression after QA fix -> PASS, 9 tests.
- GREEN: QA-scope Unity/manual/field regression after QA fix -> PASS, 126 tests.
- GREEN: final full Verification discovery -> PASS, 367 tests.
- GREEN: final scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- Remaining blocker: PC service still needs a live manual-pose receive/orchestration path, and real Unity/HoloLens runtime proof remains unavailable.

## PC Manual Initial Pose TCP Receive And FieldSession Orchestration Gate Update

- Added `manual_initial_pose_transport.py` so the PC can receive one newline-delimited UTF-8 Unity manual initial-pose JSON record.
- The receiver accepts only explicit `ManualCoarseAlignment` `MODEL -> W_PC` markerless evidence with finite `reprojection_error_px`, required timestamp/landmark/operator/reason fields, newline framing, UTF-8 decoding, and configured payload length.
- `field_session_assembly.py` now supports `registration.initial_pose_source=manual_tcp`, requires `manual_initial_pose_transport.listen_host`, `pc_port`, `receive_timeout_s`, and `max_payload_bytes`, rejects static `initial_pose` mixed with `manual_tcp`, and passes accepted evidence into `HoloLensFrameInputBuilder.config.manual_initial_pose`.
- `prereqs.example.json` now documents the PC listener host, receive timeout, and required payload size limit.
- RED: focused manual transport/assembly tests -> FAIL, receiver module and manual TCP assembly path were missing.
- GREEN: focused manual transport/assembly tests -> PASS, 15 tests.
- GREEN: related manual transport/field assembly/input/registration pipeline/field acceptance/prereq regression -> PASS, 101 tests.
- GREEN: full Verification discovery -> PASS, 376 tests.
- RED: independent QA review -> FAIL, `max_payload_bytes` had an implicit default and test coverage missed invalid UTF-8, required-field omissions, and non-selected receiver proof.
- RED: focused max-payload regression after QA finding -> FAIL, missing `manual_initial_pose_transport.max_payload_bytes` reached receiver construction.
- GREEN: focused manual transport/assembly tests after QA fix -> PASS, 18 tests.
- GREEN: related regression after QA fix -> PASS, 104 tests.
- GREEN: final full Verification discovery -> PASS, 379 tests.
- GREEN: final scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- GREEN: final production default-value audit -> PASS, no `default_value`, `_optional_positive_integer`, or hard-coded `8192` default remains in `RegistrationService`.
- GREEN: independent QA re-review -> PASS, no blocking findings.
- Remaining blocker: live Unity-to-PC send/receive proof still requires Unity/UWP tooling, HoloLens deployment, PC/HoloLens network setup, and real outdoor field evidence.
