# Test Report

## Test Pass: Device Portal Package Identity Binding Gate

- task id or phase id: T7/T8 partial / HoloLens Device Portal package identity evidence
- tested cases:
  - Device Portal deploy rejects an installed package whose `PackageFamilyName` matches the request but whose `PackageFullName` belongs to a different package identity.
  - Device Portal deploy rejects same-family malformed values such as `PackageFullName == PackageFamilyName`, missing version/architecture segments, and missing the full-name resource-id separator.
  - The deploy wrapper stops before `/api/taskmanager/app` launch when package identity evidence is inconsistent.
  - Field acceptance rejects injected HoloLens deploy evidence whose `PackageFullName` does not match the requested `PackageFamilyName` or is only family-name-shaped.
  - Field acceptance stops before PC FieldSession execution when deploy identity evidence is inconsistent.
- actual result: Focused deploy and field-acceptance tests, related regression, full Verification discovery, scoped production audit, and QA-fix regression passed.
- expected result: HoloLens deployment evidence must bind the installed `PackageFullName` to the requested `PackageFamilyName` before launch and before a real field session can claim acceptance.
- pass or fail: PASS for Device Portal wrapper and field-acceptance evidence gates; BLOCKED for real HoloLens install/launch proof.
- evidence:
  - RED: focused deploy and field-acceptance tests -> FAIL, mismatched package full-name evidence was accepted.
  - GREEN: focused deploy and field-acceptance tests -> PASS, 62 tests.
  - GREEN: related deploy/prereq/field-acceptance regression -> PASS, 88 tests.
  - GREEN: full Verification discovery -> PASS, 385 tests.
  - GREEN: scoped production no-fallback/no-mock/default-success audit -> PASS, no matches.
  - RED: independent QA review -> FAIL, the first predicate accepted family-name-shaped `PackageFullName` evidence and lacked malformed same-family coverage.
  - RED: focused deploy and field-acceptance tests after QA finding -> FAIL, malformed same-family full-name evidence was accepted.
  - GREEN: focused deploy and field-acceptance tests after QA fix -> PASS, 64 tests.
  - GREEN: related deploy/prereq/field-acceptance/task-artifact regression after QA fix -> PASS, 94 tests.
  - GREEN: final full Verification discovery after QA fix -> PASS, 387 tests.
  - GREEN: final scoped production no-fallback/no-mock/default-success audit after QA fix -> PASS, no matches.
- blockers: Unity/UWP tooling, generated HoloLens app package, Device Portal credentials/trust, reachable HoloLens 2 device, real runtime process evidence, and outdoor field prerequisites remain unavailable.
- unresolved issues: This slice proves deployment identity evidence handling; it does not install or launch the app on a physical HoloLens.

## Test Pass: Manual TCP Prerequisite And Assembly Early Gate

- task id or phase id: T0/T4/T6/T8 partial / M0 manual TCP receiver config and FieldSession early assembly gate
- tested cases:
  - M0 reports unknown `registration.initial_pose_source` values
  - M0 requires explicit receiver evidence only when `registration.initial_pose_source=manual_tcp`
  - required manual TCP receiver evidence includes `listen_host`, `pc_host`, `pc_port`, `connect_timeout_s`, `receive_timeout_s`, and `max_payload_bytes`
  - sender-only `manual_initial_pose_transport` config does not require receiver fields unless `manual_tcp` is selected
  - FieldSession assembly stops before HL2SS module loading and 3D CV calibration loading when `manual_tcp` config is missing, invalid, or unknown
- actual result: Focused prereq/assembly tests, related regression, full Verification discovery, scoped production audit, and production payload default-value audit passed.
- expected result: Invalid manual TCP initial-pose receiver configuration fails at M0 or FieldSession preflight before runtime boundaries or receiver startup can occur.
- pass or fail: PASS for prereq/assembly source and unit-boundary coverage; BLOCKED for live Unity-to-PC socket proof, HoloLens deployment, and real outdoor session evidence.
- evidence:
  - RED: focused prereq and assembly tests -> FAIL, M0 did not validate manual TCP receiver config and FieldSession assembly loaded HL2SS/3D CV boundaries before invalid manual TCP config failed.
  - GREEN: focused prereq and field-session assembly tests -> PASS, 35 tests.
  - GREEN: related manual transport, field assembly, prereq, field acceptance, and Unity preparation regression -> PASS, 103 tests.
  - GREEN: full Verification discovery -> PASS, 383 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: production payload default-value audit -> PASS, no `default_value`, `max_payload_bytes=8192`, or hard-coded `8192` receiver default remains in `RegistrationService`.
  - RED: independent QA review -> FAIL, code behavior passed but BDD/TDD evidence for this new gate was missing from `execution-log.md` and `test-report.md`.
- blockers: Unity/UWP tooling, HoloLens Device Portal access, live HoloLens app runtime, live Unity-to-PC socket proof, real HL2SS streams, Open3D target runtime, detector/facemark/model-map files, head model asset, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice proves prereq and assembly gate order; it does not prove a deployed HoloLens app can send the manual pose to the PC during a live outdoor session.

## Test Pass: PC Manual Initial Pose TCP Receive And FieldSession Orchestration Gate

- task id or phase id: T4/T6/T8 partial / PC-side manual initial-pose receive and FieldSession assembly
- tested cases:
  - PC receiver accepts one newline-delimited UTF-8 Unity manual initial-pose JSON record
  - payload validation rejects non-`ManualCoarseAlignment`, non-`W_PC`, marker-based, non-finite, malformed, empty, missing-field, oversized, and no-newline evidence before it can seed ICP
  - FieldSession assembly listens only when `registration.initial_pose_source=manual_tcp`
  - FieldSession assembly rejects `manual_tcp` mixed with static `initial_pose`
  - accepted receiver evidence is passed into `HoloLensFrameInputBuilder.config.manual_initial_pose`
- actual result: Focused manual transport/assembly tests, related regression, full Verification discovery, and scoped production audit passed.
- expected result: PC can consume HoloLens operator-captured manual coarse alignment evidence during a real FieldSession without using a static transform or silent substitute.
- pass or fail: PASS for PC receive/orchestration source and unit-boundary coverage; BLOCKED for live Unity-to-PC socket proof, HoloLens deployment, and real outdoor session evidence.
- evidence:
  - RED: focused manual transport and assembly tests -> FAIL, receiver module and `manual_tcp` assembly path were missing.
  - GREEN: focused manual transport and field-session assembly tests -> PASS, 15 tests.
  - GREEN: related manual transport/field assembly/input/registration pipeline/field acceptance/prereq regression -> PASS, 101 tests.
  - GREEN: full Verification discovery -> PASS, 376 tests.
  - RED: independent QA review -> FAIL, `max_payload_bytes` had an implicit `8192` default and missing-field/invalid UTF-8/non-selected-receiver tests were incomplete.
  - RED: focused assembly regression after QA finding -> FAIL, missing `manual_initial_pose_transport.max_payload_bytes` reached receiver construction.
  - GREEN: focused manual transport and field-session assembly tests after QA fix -> PASS, 18 tests.
  - GREEN: related manual transport/field assembly/input/registration pipeline/field acceptance/prereq regression after QA fix -> PASS, 104 tests.
  - GREEN: final full Verification discovery -> PASS, 379 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: production default-value audit -> PASS, no `default_value`, `_optional_positive_integer`, or hard-coded `8192` default remains in `RegistrationService`.
  - GREEN: independent QA re-review -> PASS, no blocking findings.
- blockers: Unity/UWP tooling, HoloLens Device Portal access, live HoloLens app runtime, real HL2SS streams, Open3D target runtime, detector/facemark/model-map files, head model asset, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice proves PC source and socket boundary behavior with local TCP tests; it does not prove a deployed HoloLens app can send the manual pose in a live outdoor session.

## Test Pass: Unity Manual Pose Operator Panel And TCP Send Gate

- task id or phase id: T7/T8 partial / HoloLens operator panel and Unity-to-PC manual initial-pose send boundary
- tested cases:
  - Unity has a `ManualInitialPoseTcpSender` that requires explicit PC host, port, and positive timeout
  - Unity sender validates captured JSON contains `ManualCoarseAlignment`, `MODEL -> W_PC`, and `marker_points_used=false` before sending
  - Unity has a `ManualCoarseAlignmentOperatorPanel` that wires begin, capture, nudge, yaw, operator id, reason, and reprojection input to the manual controller and sender
  - scene builder creates sender/panel components, UI inputs/buttons, and serialized sender/panel bindings
  - scene validator requires sender/panel components plus PC endpoint and operator panel references before build
  - scene prepare and Unity client prepare require manual pose PC endpoint configuration
  - field acceptance reads `manual_initial_pose_transport` from prerequisite config and passes it into Unity scene generation
- actual result: Focused Unity source/scene/prepare/build tests, related field-acceptance/check-prereq/Unity regression, full Verification discovery, and scoped production audit passed.
- expected result: The HoloLens app source can expose an operator-driven manual capture path that sends markerless manual initial-pose evidence to a configured PC endpoint; missing endpoint config fails before build or acceptance.
- pass or fail: PASS for source-level UI/send/config boundary; BLOCKED for real PC listener integration, Unity PlayMode, HoloLens deployment, and live send/receive evidence.
- evidence:
  - RED: focused Unity source/scene/prepare/build tests -> FAIL, sender/panel scripts and endpoint config fields were missing.
  - GREEN: focused Unity source, scene prepare, prepare client, and build-entry tests -> PASS, 50 tests.
  - GREEN: related field-acceptance/check-prereq/Unity regression -> PASS, 122 tests.
  - GREEN: full Verification discovery -> PASS, 367 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - RED: independent QA review -> FAIL, scene validator missed nudge/yaw button bindings used by the operator panel.
  - GREEN: focused validator regression after QA fix -> PASS, 9 tests.
  - GREEN: QA-scope Unity/manual/field regression after QA fix -> PASS, 126 tests.
  - GREEN: final full Verification discovery -> PASS, 367 tests.
  - GREEN: final scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- blockers: Unity/UWP toolchain, Unity PlayMode/HoloLens runtime proof, PC-side live manual-pose receive orchestration, HoloLens Device Portal access, real head model asset, and outdoor field evidence remain unavailable.
- unresolved issues: This slice sends operator-captured JSON from Unity; the PC service still needs a live listener/orchestration path to consume it during a real session instead of using prerequisite-file manual pose evidence.

## Test Pass: Unity Manual Coarse Alignment Operator Control Gate

- task id or phase id: T7/T8 partial / Unity operator-driven manual coarse alignment evidence API
- tested cases:
  - `ManualCoarseAlignmentController.cs` exists and exposes explicit operator-driven alignment/capture APIs
  - manual capture requires a configured head model, operator id, manual reason, and explicit `W_HL -> W_PC` display-to-control mapping
  - manual capture exports `mode=ManualCoarseAlignment`, `source_frame=MODEL`, `target_frame=W_PC`, `marker_points_used=false`, operator metadata, timestamp, reprojection error, and 4x4 matrix evidence
  - Unity scene builder adds the manual controller and binds it through `RegistrationHeadModelLoader`
  - Unity scene validator requires the manual controller and serialized loader binding before build
  - no source-level default success, empty catch, `Matrix4x4.identity`, primitive model, or display-frame control path was introduced
- actual result: Focused Unity source/scene/build tests, related Unity/transport/shared-contract/field-acceptance regression, full Verification discovery, scoped production audit, and independent source-level QA review passed.
- expected result: HoloLens-side manual coarse alignment is an explicit operator action that can produce PC control-frame initial-pose evidence, not a silent fallback or registered overlay success.
- pass or fail: PASS for Unity source-level operator control boundary; BLOCKED for real Unity UI invocation, PlayMode, HoloLens deployment, and outdoor manual capture proof.
- evidence:
  - RED: focused Unity source and scene tests -> FAIL, manual controller file, loader binding, and scene builder component were missing.
  - GREEN: focused Unity source, scene, and build-entry tests -> PASS, 38 tests.
  - GREEN: related Unity/source/scene/build/project/transport/shared-contract/field-acceptance regression -> PASS, 142 tests.
  - GREEN: full Verification discovery -> PASS, 363 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity ManualCoarseAlignment source-level review -> PASS, no blocking findings.
- blockers: Unity Editor/UWP tooling, Unity PlayMode/HoloLens runtime proof, actual operator UI controls, real HoloLens app deployment, real head model asset, and live outdoor field evidence remain unavailable.
- unresolved issues: The controller exposes public APIs and is wired into generated scenes, but no hand/menu UI has been implemented to call those APIs on-device.

## Test Pass: Explicit Manual Initial Pose Input Gate

- task id or phase id: T6/T8 partial / explicit manual coarse alignment input to PC pipeline
- tested cases:
  - pipeline accepts explicit `ManualCoarseAlignment` evidence and seeds ICP without PnP landmarks
  - PnP landmark failure still fails when no manual evidence is supplied
  - field-session frame builder can build pipeline input with explicit manual pose and without calling landmark provider
  - field-session assembly loads explicit `initial_pose` config and passes it into the production builder
  - `initial_pose.marker_points_used=true`, invalid matrices, missing operator/reason, boolean timestamps, and non-finite manual reprojection evidence fail before ICP/runtime
- actual result: Focused registration pipeline, field-session input, and field-session assembly tests, related registration/field-session/field-acceptance regression, full Verification discovery, scoped production audit, and independent QA re-review passed.
- expected result: Manual coarse alignment is an explicit operator-provided input path, not an automatic or silent fallback after PnP failure.
- pass or fail: PASS for explicit manual initial-pose input gate; BLOCKED for live Unity/HoloLens operator UI proof.
- evidence:
  - RED: focused pipeline/field input tests -> FAIL, no `manual_initial_pose` input path existed.
  - RED: focused field assembly tests -> FAIL, prerequisite config `initial_pose` was ignored.
  - GREEN: focused registration pipeline, field-session input, and field-session assembly tests -> PASS, 20 tests.
  - GREEN: related registration/field-session/field-acceptance regression -> PASS, 105 tests.
  - GREEN: full Verification discovery -> PASS, 360 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - RED: independent QA Explicit Manual Initial Pose Input Gate review -> FAIL, marker evidence could be coerced to false and non-finite reprojection evidence passed until ICP.
  - GREEN: focused regression tests after QA fixes -> PASS, 20 tests.
  - GREEN: final related regression -> PASS, 127 tests.
  - GREEN: final full Verification discovery -> PASS, 360 tests.
  - GREEN: independent QA Explicit Manual Initial Pose Input Gate re-review -> PASS, no blocking findings.
- blockers: Unity/HoloLens operator interaction, actual manual coarse alignment controls, and live field session proof remain unavailable.
- unresolved issues: This slice wires the PC input/config path; it does not yet implement the HoloLens UI for collecting operator manual alignment.

## Test Pass: Manual Coarse Alignment Audit Gate

- task id or phase id: T6/T8 partial / explicit initial-pose evidence and manual coarse alignment audit
- tested cases:
  - accepted initial-pose records include `marker_points_used=false`
  - session evidence creates and references `logs/initial_pose.jsonl`
  - single-frame and multi-frame session runners write initial-pose evidence before registered transform evidence
  - session reports require initial-pose evidence and enforce its count matches registered transforms
  - manual coarse alignment report records include timestamp, operator id, reason, and `marker_points_used=false`
  - invalid or metadata-free manual coarse alignment evidence fails before report export
- actual result: Focused initial-pose/session evidence/session report/session runner tests, related session/report/field acceptance regression, full Verification discovery, scoped production audit, and independent QA re-review passed.
- expected result: Manual coarse alignment is an explicit logged mode, not a silent fallback; final session reports preserve markerless evidence for every registered transform.
- pass or fail: PASS for manual coarse alignment audit gate; BLOCKED for live outdoor manual-alignment operator workflow proof.
- evidence:
  - RED: focused initial-pose/session evidence/session report/session runner tests -> FAIL, no durable initial-pose log/report chain existed.
  - RED: independent QA Manual Coarse Alignment Audit Gate review -> FAIL, report-level manual records omitted `marker_points_used=false`.
  - GREEN: focused session evidence/session report tests after QA finding -> PASS, 14 tests.
  - GREEN: final focused initial-pose/session evidence/session report/session runner tests -> PASS, 39 tests.
  - GREEN: final related session/report/field acceptance workflow regression -> PASS, 103 tests.
  - GREEN: full Verification discovery -> PASS, 353 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Manual Coarse Alignment Audit Gate re-review -> PASS, no blocking findings.
- blockers: Real operator-driven manual coarse alignment still requires Unity/HoloLens runtime, real head model, and live outdoor session evidence.
- unresolved issues: This slice proves evidence/reporting gates, not the actual user interaction for manual coarse alignment inside Unity.

## Test Pass: Unity Wire Timestamp Int64 Gate

- task id or phase id: T3/T4/T7 partial / PC-to-Unity epoch millisecond timestamp wire contract
- tested cases:
  - Unity receiver DTOs use C# `long` for `sent_timestamp_ms` and result `timestamp_ms` fields
  - registered display transform payloads preserve epoch-millisecond timestamps larger than `Int32.MaxValue`
  - non-registered failure payloads preserve epoch-millisecond failure timestamps larger than `Int32.MaxValue`
  - boolean transform, failure, and sent timestamp evidence is rejected before Unity JSON output
  - existing strict finite JSON and display-frame gates remain covered
- actual result: Focused UnityClient source, SharedContracts, and Unity transport tests, related Unity transport/session/display/field workflow regression, full Verification discovery, scoped production audit, and independent QA passed.
- expected result: PC epoch-millisecond values cannot overflow Unity DTO fields or be represented by boolean JSON evidence on the Unity wire path.
- pass or fail: PASS for Unity wire timestamp Int64 gate; BLOCKED for live Unity runtime deserialization proof.
- evidence:
  - RED: focused UnityClient source test -> FAIL, `sent_timestamp_ms` and result `timestamp_ms` were C# `int`.
  - RED: focused SharedContracts/Unity transport timestamp tests -> FAIL, Python bool timestamp evidence was accepted.
  - GREEN: focused UnityClient source, SharedContracts, and Unity transport tests -> PASS, 56 tests.
  - GREEN: related Unity transport/session/display/field workflow regression -> PASS, 149 tests.
  - GREEN: full Verification discovery -> PASS, 349 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity Wire Timestamp Int64 Gate review -> PASS, no blocking findings.
- blockers: Unity Editor/UWP build, Unity PlayMode or HoloLens runtime receive proof, and real HoloLens Device Portal access remain unavailable.
- unresolved issues: This slice validates source, contract, and transport behavior but does not execute Unity `JsonUtility` in a real Unity runtime.

## Test Pass: Unity Wire JSON Finite Gate

- task id or phase id: T3/T4/T7 partial / PC-to-Unity strict JSON payload
- tested cases:
  - non-registered `Warning`, `Paused`, and `Fault` results still require finite numeric quality evidence before Unity serialization
  - finite but low-quality failure-state metrics remain allowed for non-registered results
  - Unity message encoder rejects non-finite failure quality before JSON output
  - Unity message encoder uses strict JSON output and does not emit `NaN` or `Infinity`
  - existing registered transform, display-frame, and TCP sender gates remain covered
- actual result: Focused SharedContracts/Unity transport tests, related Unity transport/session tests, full Verification discovery, scoped production audit, and independent QA passed.
- expected result: No PC-to-Unity message can contain non-standard JSON numeric tokens that Unity `JsonUtility` may reject or parse inconsistently.
- pass or fail: PASS for Unity wire JSON finite gate; BLOCKED for live Unity TCP runtime proof.
- evidence:
  - RED: focused SharedContracts non-registered quality test -> FAIL, failure-state `NaN/Infinity` quality evidence was accepted.
  - RED: focused Unity transport non-finite failure quality test -> FAIL, encoder did not reject non-finite failure quality before output.
  - GREEN: focused SharedContracts/Unity transport tests -> PASS, 35 tests.
  - GREEN: related Unity transport/session tests -> PASS, 23 tests.
  - GREEN: related contract/transport/session/field workflow regression -> PASS, 128 tests.
  - GREEN: full Verification discovery -> PASS, 344 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity Wire JSON Finite Gate review -> PASS, no blocking findings.
- blockers: Real Unity TCP receive/runtime proof remains blocked by missing Unity/UWP toolchain and HoloLens runtime.
- unresolved issues: This slice proves contract and transport serialization, not Unity runtime parsing on device.

## Test Pass: Unity Display Timeout And Invalid Message Fault Gate

- task id or phase id: T7/T8 partial / Unity overlay stale-transform failure state
- tested cases:
  - Unity receiver exposes an explicit transform-expiration API that hides the head model and reports `Paused/TRANSFORM_EXPIRED`
  - Unity TCP listener starts a 300 ms watchdog only after a valid `Registered` message
  - stale `Registered` network state expires through the receiver and updates the HUD instead of leaving the model visible
  - invalid messages after a registered overlay call `MarkFaulted()`, hide the head model, clear timeout tracking, and update the HUD
  - timeout does not fire for non-registered failure states
- actual result: Focused UnityClient source tests, related Unity/deploy/field workflow regression, full Verification discovery, scoped production audit, and independent QA re-review passed.
- expected result: The HoloLens overlay cannot keep showing an old head model after PC messages stop or after an invalid/low-quality message follows a registered transform.
- pass or fail: PASS for Unity display timeout/fault gate; BLOCKED for real Unity PlayMode/HoloLens runtime proof.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> FAIL, no `MarkTransformExpired()` API or listener watchdog existed.
  - RED: independent QA Unity Display Timeout Gate review -> FAIL, invalid messages after a valid registered transform could fault the listener without hiding the previously visible head model.
  - RED: focused UnityClient source test after QA finding -> FAIL, no `MarkFaulted()` API and listener catch path did not call receiver fault handling.
  - GREEN: focused UnityClient source tests -> PASS, 16 tests.
  - GREEN: related Unity/deploy/field workflow regression -> PASS, 119 tests.
  - GREEN: full Verification discovery -> PASS, 341 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity Display Timeout Gate re-review -> PASS, no blocking findings.
- blockers: Unity Editor PlayMode, HoloLens runtime deployment, and live PC-to-Unity message transport remain unavailable.
- unresolved issues: This slice proves source-level behavior and regression coverage but does not execute the Unity scripts inside the Unity runtime.

## Test Pass: Unity Scene Artifact Gate

- task id or phase id: T7/T8 partial / Unity scene artifact-backed preparation
- tested cases:
  - Unity scene preparation rejects a zero Unity process return code unless the generated `.unity` scene asset exists
  - Unity scene preparation rejects missing or empty scene logs even when the scene asset exists
  - UnityClient preparation removes imported head-model files when scene generation produces no scene, no log, or an empty log
  - field acceptance rejects UnityClient prepare evidence with missing scene, empty scene log, or a log path that does not match the current command before build/package/deploy/FieldSession
- actual result: Focused scene/client/field-acceptance tests, related Unity/deploy/field-acceptance regression, full Verification discovery, scoped production audit, and independent QA re-review passed.
- expected result: A Unity batchmode return code or prepare record cannot start build/package/deploy/FieldSession unless it is backed by the current generated registration scene and non-empty scene log.
- pass or fail: PASS for Unity scene artifact gate; BLOCKED for real Unity/UWP/HoloLens runtime execution.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> FAIL, `run_prepare_scene()` had no injected process runner or generated scene/log artifact gate.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> FAIL, UnityClient preparation did not fail when the scene runner returned without generated artifacts.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_unity_prepare_evidence_requires_generated_scene_before_build` -> FAIL, field acceptance continued past missing scene evidence to later device configuration checks.
  - RED: independent QA Unity Scene Artifact Gate review -> FAIL, implementation passed but durable coverage did not separately prove missing/empty scene-log gates.
  - GREEN: focused scene prepare tests -> PASS, 9 tests.
  - GREEN: focused UnityClient prepare tests -> PASS, 8 tests.
  - GREEN: focused field acceptance workflow tests -> PASS, 53 tests.
  - GREEN: related Unity/deploy/field-acceptance regression -> PASS, 98 tests.
  - GREEN: full Verification discovery -> PASS, 337 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity Scene Artifact Gate re-review -> PASS, no blocking findings.
- blockers: Unity/UWP tooling, HoloLens Device Portal access, built app package, and a real imported head-model asset remain unavailable for runtime proof.
- unresolved issues: This slice does not run Unity Editor or deploy a generated scene on HoloLens.

## Test Pass: Recording Manifest Depth Mode Binding

- task id or phase id: T0/T8 partial / recording-manifest-depth-mode-bound acceptance
- tested cases:
  - recording manifest validation rejects device `depth_modes` that do not include an explicit expected depth mode
  - M0 rejects a structurally valid real outdoor recording manifest whose depth mode evidence differs from configured `streams.depth_mode`
  - field acceptance rejects a manifest-bound report/session when the final recording manifest uses a different HoloLens depth mode than the current config
  - existing session-id and completed-frame-count recording manifest gates remain covered
- actual result: Focused manifest, M0, and workflow depth-mode tests, full field acceptance workflow, related recording/prereq/report/workflow regression, full Verification discovery, and scoped production audit passed.
- expected result: The current acceptance run cannot pair AHAT/Long Throw config and calibration with real recording evidence captured in another depth mode.
- pass or fail: PASS for recording manifest depth-mode binding; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_recording_manifest.RecordingManifestTests.test_manifest_depth_mode_must_match_expected_depth_mode` -> FAIL, validator had no expected depth-mode gate.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_recording_manifest_depth_mode_must_match_prereq_config_after_field_session` -> FAIL, AHAT config accepted LONG_THROW-only manifest evidence.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_check_prereqs.CheckPrereqsTests.test_recording_manifest_depth_mode_must_match_config_depth_mode` -> FAIL, M0 did not report `test_data.outdoor_recording_manifest.depth_mode`.
  - GREEN: focused manifest, workflow, and M0 depth-mode commands -> PASS, 1 test each.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 50 tests.
  - GREEN: related recording/prereq/report/workflow regression -> PASS, 83 tests.
  - GREEN: full Verification discovery -> PASS, 327 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Recording Manifest Depth Mode Binding review -> PASS, no blocking findings; QA confirmed expected-depth-mode manifest validation, M0 `test_data.outdoor_recording_manifest.depth_mode`, final field acceptance revalidation before `ok=true`, durable AHAT-vs-LONG_THROW regressions, preserved session-id/frame-count gates, TC-M8-30, 83-test related pass, 327-test full pass, task artifact pass, and clean no-fallback/mock scan.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens streams or complete outdoor E2E acceptance.

## Test Pass: Recording Manifest Completed Frame Coverage

- task id or phase id: T8 partial / recording-manifest-frame-count-bound acceptance
- tested cases:
  - recording manifest validation rejects RGB/depth stream frame counts below an explicit expected frame count
  - field acceptance rejects a manifest-bound report/session when the recording manifest has fewer RGB/depth/pose frames than completed FieldSession frames
  - existing recording manifest, prerequisite, session report, and field acceptance workflow gates remain covered
- actual result: Focused manifest and workflow tests, full field acceptance workflow, related recording/prereq/report/workflow regression, full Verification discovery, and scoped production audit passed.
- expected result: The current acceptance run cannot claim more completed HoloLens frames than the bound real RGB/depth/pose recording manifest can support.
- pass or fail: PASS for recording manifest completed-frame coverage; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_recording_manifest.RecordingManifestTests.test_manifest_stream_counts_must_cover_expected_frame_count` -> FAIL, validator had no expected frame-count gate.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_recording_manifest_frame_counts_must_cover_completed_frames_after_field_session` -> FAIL, a three-frame acceptance passed with one-frame RGB/depth/pose manifest evidence.
  - GREEN: both focused commands -> PASS, 1 test each.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 49 tests.
  - GREEN: related recording/prereq/report/workflow regression -> PASS, 80 tests.
  - GREEN: full Verification discovery -> PASS, 324 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Recording Manifest Completed Frame Coverage review -> PASS, no blocking findings; QA confirmed expected-min-frame validation, final field acceptance revalidation using `completed_frame_count`, durable one-frame-manifest regression, preserved session-id gate, TC-M8-29, 80-test related pass, 324-test full pass, task artifact pass, and clean no-fallback/mock scan.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens streams or complete outdoor E2E acceptance.

## Test Pass: Recording Manifest Session Identity Binding

- task id or phase id: T0/T8 partial / recording-manifest-session-id-bound acceptance
- tested cases:
  - M0 rejects a valid real outdoor recording manifest whose JSON `session_id` differs from configured `session.session_id`
  - field acceptance rejects a manifest-bound report/session when the configured recording manifest file exists and matches by path but its internal `session_id` belongs to an old recording
  - existing recording manifest, prerequisite, session report, and field acceptance workflow gates remain covered
- actual result: Focused M0 and workflow metadata tests, full field acceptance workflow, related recording/prereq/report/workflow regression, full Verification discovery, and scoped production audit passed.
- expected result: The current acceptance run cannot pair a current `session.session_id` with real RGB/depth/pose recording evidence from a different session.
- pass or fail: PASS for recording manifest session identity binding; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_recording_manifest_session_id_must_match_prereq_config_after_field_session` -> FAIL, same manifest path with stale manifest `session_id` was accepted.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_check_prereqs.CheckPrereqsTests.test_recording_manifest_session_id_must_match_config_session_id` -> FAIL, M0 did not report `test_data.outdoor_recording_manifest.session_id`.
  - GREEN: both focused commands -> PASS, 1 test each.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 48 tests.
  - GREEN: related recording/prereq/report/workflow regression -> PASS, 78 tests.
  - GREEN: full Verification discovery -> PASS, 322 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Recording Manifest Session Identity Binding review -> PASS, no blocking findings; QA confirmed expected-session-id manifest validation, M0 `test_data.outdoor_recording_manifest.session_id`, final field acceptance revalidation, durable stale-session regressions, TC-M8-28, 78-test related pass, 322-test full pass, and clean no-fallback/mock scan.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens streams or complete outdoor E2E acceptance.

## Test Pass: Field Acceptance Session Metadata Binding

- task id or phase id: T8 partial / session-metadata-bound field acceptance
- tested cases:
  - field acceptance config contains explicit `session.session_id` and `session.started_at`
  - requested `finish_at` is treated as the only accepted final `ended_at`
  - completed FieldSession evidence is rejected when `session.json`, returned report, and report output are internally consistent but carry stale `session_id`, stale `started_at`, or stale `ended_at`
  - existing session-manifest report mismatch coverage still rejects non-metadata report drift
- actual result: Focused metadata mismatch tests, full field acceptance workflow, related field-session/report/evidence regression, full Verification discovery, and scoped production audit passed.
- expected result: Field acceptance cannot return `ok=true` unless the final report/session identity and timestamps match the current run's configured session metadata and requested finish time.
- pass or fail: PASS for session metadata binding; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_id_must_match_prereq_config_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_started_at_must_match_prereq_config_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_ended_at_must_match_requested_finish_time_after_field_session` -> FAIL, stale session metadata was accepted.
  - GREEN: same focused metadata command -> PASS, 3 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, older manifest/report mismatch test used `session_id` and was now masked by the more specific metadata gate.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 47 tests, after moving the manifest/report mismatch regression to non-metadata latency drift.
  - GREEN: related field-session/report/evidence/workflow regression -> PASS, 71 tests.
  - GREEN: full Verification discovery -> PASS, 320 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Field Acceptance Session Metadata Binding re-review -> PASS, no blocking findings after docs were refreshed with session-metadata, 47/71/320-test evidence, and TC-M8-27.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens streams or complete outdoor E2E acceptance.

## Test Pass: Field Acceptance Recording Manifest Binding

- task id or phase id: T8 partial / recording-manifest-bound field acceptance
- tested cases:
  - field acceptance config contains explicit `test_data.outdoor_recording_manifest`
  - a completed FieldSession whose `session.json` and returned report reference a different valid recording manifest is rejected
  - existing session-manifest binding, report-output equality, requested media, quality, registered-count, and frame-results gates remain covered
- actual result: Focused recording-manifest mismatch test, full field acceptance workflow, related field-session/report/evidence regression, full Verification discovery, and scoped production audit passed.
- expected result: Field acceptance cannot return `ok=true` unless the final report/session recording manifest is the same file configured as `test_data.outdoor_recording_manifest` for this run.
- pass or fail: PASS for recording-manifest binding; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_recording_manifest_must_match_prereq_config_after_field_session` -> FAIL, different valid recording manifest was accepted.
  - GREEN: same focused command -> PASS, 1 test.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 44 tests.
  - GREEN: related field-session/report/evidence/workflow regression -> PASS, 68 tests.
  - GREEN: full Verification discovery -> PASS, 317 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Field Acceptance Recording Manifest Binding review -> PASS, no blocking findings; QA confirmed configured recording manifest loading, final report manifest resolved-file equality, regenerated session-report equality, durable stale-recording regression, focused workflow/full Verification pass, and clean no-fallback/mock/default-success scan.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens streams or complete outdoor E2E acceptance.

## Test Pass: Field Acceptance Requested Media Signature Gate

- task id or phase id: T8 partial / requested-media-signature field acceptance
- tested cases:
  - a requested screenshot path that matches report media but does not exist is rejected
  - a requested screenshot path with invalid PNG bytes is rejected
  - a requested recording path with invalid MP4 bytes is rejected even when the manifest/report media contains a valid recording reference
  - a same-named requested screenshot outside `session.output_dir` is rejected instead of matching by path suffix
  - unsupported requested screenshot suffixes are rejected
  - missing requested recording files are rejected
  - invalid requested JPEG, MOV, and MKV signatures are rejected
  - existing bidirectional requested/report media matching, manifest binding, report-output equality, quality, registered-count, and frame-results gates remain covered
- actual result: Focused requested-media tests, full field acceptance workflow, related field-session/report/evidence regression, full Verification discovery, and scoped production audit passed after an independent QA finding on suffix-only path matching was reproduced and fixed.
- expected result: Field acceptance cannot return `ok=true` by relying on a valid report/session media reference when the media path passed into the current command is missing, invalid, unsupported, or a different same-named file outside the configured session output directory.
- pass or fail: PASS for requested-media file/signature gating; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py -k requested` -> FAIL, missing requested screenshot files and invalid requested screenshot/recording signatures were accepted.
  - GREEN: same focused command -> PASS, 9 tests.
  - RED: independent QA review -> FAIL, suffix-only matching accepted same trailing media paths outside `session.output_dir` and durable coverage missed unsupported suffix, missing recording, and invalid JPEG/MOV/MKV requested signatures.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_requested_screenshot_must_be_same_file_as_report_media_after_field_session` -> FAIL, valid outside-session same-name screenshot was accepted.
  - GREEN: same focused same-file command -> PASS, 1 test.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 43 tests.
  - GREEN: related field-session/report/evidence/workflow regression -> PASS, 67 tests.
  - GREEN: full Verification discovery -> PASS, 316 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Field Acceptance Requested Media Signature Gate re-review -> PASS, no blocking findings; QA confirmed resolved-file matching under `session.output_dir`, durable coverage for same trailing path outside session, unsupported suffix, missing recording, invalid JPEG/MOV/MKV signatures, focused 43-test pass, full 316-test pass, and clean no-fallback/mock/default-success scan.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not capture live HoloLens media or complete outdoor E2E acceptance.

## Test Pass: Field Acceptance Session Output Directory Binding

- task id or phase id: T8 partial / session-output-dir-bound field acceptance
- tested cases:
  - prerequisite config used by field acceptance includes explicit `session.output_dir`
  - `session.output_dir` must exist before acceptance can trust returned session evidence
  - a returned `session_manifest` from an old but otherwise valid session directory is rejected
  - existing manifest/report equality, report-output equality, media, quality, registered-count, and frame-results gates remain covered
- actual result: Focused stale-manifest test, full field acceptance workflow, related field-session/report/evidence regression, full Verification discovery, and scoped production audit passed.
- expected result: Field acceptance can no longer satisfy the current run with an old valid `session.json`; the manifest must be the `session.json` in the configured output directory for this run.
- pass or fail: PASS for session output directory binding; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_manifest_must_match_configured_session_output_after_field_session` -> FAIL, old-directory manifest was accepted.
  - GREEN: same focused command -> PASS, 1 test.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 36 tests.
  - GREEN: related field-session/report/evidence/workflow regression -> PASS, 60 tests.
  - GREEN: full Verification discovery -> PASS, 309 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Field Acceptance Session Output Directory Binding review -> PASS, no blocking findings; QA confirmed the configured output directory requirement, stale-manifest rejection, and no scoped fallback/mock/default-success violation.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: Field Acceptance Session Manifest Evidence Gate

- task id or phase id: T8 partial / session-manifest-bound field acceptance
- tested cases:
  - missing `session_manifest` is rejected after FieldSession execution
  - `session_manifest` pointing to a missing file is rejected
  - returned report evidence that does not match the report regenerated from `session_manifest` is rejected
  - `report_output` files with extra stale fields are rejected instead of accepted as a subset
  - direct `run_field_session_from_config(finish_at=..., report_output_path=None)` fails if the returned session manifest file does not exist
  - existing quality, media, registered-count, frame-results, session report, and session evidence gates remain covered
- actual result: Focused manifest, field acceptance, FieldSession command, related report/evidence regression, full Verification discovery, and scoped production audit passed.
- expected result: Field acceptance can no longer return `ok=true` from a floating report object or stale report file; both the returned report and report output file must be backed by a real finalized `session.json`.
- pass or fail: PASS for manifest-bound acceptance hardening; BLOCKED for live outdoor HoloLens E2E.
- evidence:
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_manifest_is_required_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_manifest_file_must_exist_after_field_session apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_session_manifest_must_match_returned_report_after_field_session` -> FAIL, invalid manifest evidence was accepted.
  - GREEN: same focused manifest command -> PASS, 3 tests.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_acceptance_workflow.FieldAcceptanceWorkflowTests.test_report_output_file_rejects_extra_fields_after_field_session` -> FAIL, extra stale report-output fields were accepted.
  - GREEN: same report-output exact-match command -> PASS, 1 test.
  - RED: `python -m unittest apps.hololens2-head-registration.Verification.tests.test_field_session_app.FieldSessionAppTests.test_finish_without_report_requires_existing_session_manifest` -> FAIL, direct finish accepted a missing `session_manifest` file.
  - GREEN: same direct-finish command -> PASS, 1 test.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 35 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 14 tests.
  - GREEN: related field-session/report/evidence/workflow regression -> PASS, 59 tests.
  - GREEN: full Verification discovery -> PASS, 308 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Field Acceptance Session Manifest Evidence Gate review -> PASS, no blocking findings; QA ran focused field acceptance and FieldSession command tests with 49 tests passing and found no scoped fallback/mock/default-success violation.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, real outdoor RGB/depth/pose evidence, and real HoloLens screenshot/recording media remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: T0 / M0 Prerequisite Gate

- task id or phase id: T0 / M0 prerequisite gate
- tested cases: TC-M0-01, TC-M0-02
- actual result: Unit tests passed. Real prerequisite check failed fast with exact missing prerequisites.
- expected result: Unit tests pass; real prerequisite check fails with exact missing prerequisites in the current environment.
- pass or fail: PASS for M0 gate behavior; BLOCKED for downstream implementation.
- evidence:
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 7 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing `tool.unity`, `tool.visual_studio_uwp`, `tool.cmake`, and `config.file`.
  - no-fallback audit over production paths -> PASS, no matches.
  - independent QA subagent -> PASS / BLOCKED; M0 gate accepted and M1-M9 confirmed not GREEN.
- blockers: Unity/UWP, Visual Studio/MSBuild, CMake, HoloLens 2 device setup, upstream fork, head model, and real RGB/depth data are not yet available.
- unresolved issues: M1-M9 implementation remains blocked until prerequisites pass.

## Test Pass: T3 Shared Contracts

- task id or phase id: T3 / SharedContracts
- tested cases:
  - frame packet requires known stream type, non-negative index/timestamp, and known source frame
  - depth frame requires real HoloLens depth mode, positive dimensions, meter unit, and data path
  - pose requires known frame, meter position, non-zero quaternion, timestamp, and known quality
  - registered result requires transform and passing quality
  - low ROI confidence and stale transform fail the quality gate
  - control transform cannot target `W_HL`
  - display transform from `W_PC` to `W_HL` is allowed
  - non-registered result requires failure state
  - unknown coordinate frame fails validation
  - non-finite quality values fail validation
  - non-finite count/timing quality values fail validation
  - non-integer count/timing quality values fail validation
  - boolean quality evidence fails as non-numeric before registered transform validation
  - non-finite transform matrix values fail validation
  - production contracts do not expose default-passing quality constructors
- actual result: Contract tests passed; production no-fallback/no-mock audit passed.
- expected result: Invalid success states, unknown coordinate frames, control use of `W_HL`, and missing failure details are rejected.
- pass or fail: PASS for T3 contract slice; BLOCKED for downstream real-device implementation.
- evidence:
  - independent QA first pass -> FAIL, non-finite values and default-passing helper found.
  - independent QA second pass -> FAIL, non-finite `valid_depth_points`, `transform_age_ms`, and `consecutive_pass_frames` found.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 29 tests after fixes, upstream lock test, service startup tests, and recording manifest tests.
  - inline non-finite quality probe -> PASS, registered result rejected.
  - no-fallback/default-success audit over production paths -> PASS, no matches.
  - independent QA final T3 review -> PASS, no remaining T3 contract blockers.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> FAIL, boolean quality values were not rejected as non-numeric.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 19 tests after boolean quality hardening.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 29 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 148 tests.
  - independent QA boolean quality review -> PASS, added direct coverage that `TransformRecord`, `Registered`, and `UnityDisplayMessage` cannot pass with boolean quality evidence.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 22 tests after independent QA coverage.
  - RED: independent QA display-transform review -> FAIL, direct Unity encoder path accepted boolean matrix values because SharedContracts matrix validation treated `bool` as numeric.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> FAIL, boolean matrix values were accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 24 tests after boolean matrix hardening.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 8 tests after direct encoder regression coverage.
  - independent QA boolean matrix regression fix review -> PASS, direct `UnityMessageEncoder.encode()` probe with `True` in `matrix4x4` is rejected with `Transform matrix values must be numeric`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 10 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 159 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Real `hl2ss` stream adapter usage remains blocked until upstream/source/device evidence is available.
- unresolved issues: T4-T8 remain blocked by missing real HoloLens 2 setup and data.

## Test Pass: T2 Upstream Lock Preparation

- task id or phase id: T2 / Upstream lock preparation
- tested cases:
  - upstream lock mismatch fails when a configured local checkout does not match the expected commit
  - real prerequisite check remains fail-fast when local config is absent
- actual result: Upstream lock test passed; real local checkout is still missing.
- expected result: A local upstream checkout must match the locked commit before downstream `hl2ss` integration can proceed.
- pass or fail: PASS for lock validation behavior; BLOCKED for actual upstream checkout.
- evidence:
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 22 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because `prereqs.local.json` and local checkout are not available.
- blockers: Local `prereqs.local.json` is missing, so the M0 gate cannot yet validate the local checkout through the default config.
- unresolved issues: Actual PC stream integration remains blocked by HoloLens 2 device setup and real RGB/depth data.

## Test Pass: T4 Registration Service Startup Skeleton

- task id or phase id: T4 partial / Startup skeleton
- tested cases:
  - service startup blocks when prerequisites are missing
  - failure is represented as contract-validated `FailureState`
  - passing prerequisites only move to `PrerequisitesReady`, not streaming or registered
  - `current_registration()` refuses before a real HoloLens stream exists
- actual result: Startup skeleton tests passed; real stream integration remains blocked.
- expected result: The service must fail fast on missing prerequisites and must not claim registration before real stream data exists.
- pass or fail: PASS for startup skeleton; BLOCKED for real RGB/depth stream integration.
- evidence:
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 25 tests.
  - no-fallback/default-success audit over production paths -> PASS, no matches.
  - independent QA T2/T4 review -> PASS / downstream BLOCKED.
- blockers: HoloLens 2 device config, Research Mode, local prerequisite config, head model, and real RGB/depth data are still missing.
- unresolved issues: The actual `hl2ss` stream adapter cannot be implemented or verified until real device prerequisites are available.

## Test Pass: Real Outdoor Recording Manifest Gate

- task id or phase id: T0/T8 prerequisite hardening
- tested cases:
  - valid real markerless HoloLens 2 manifest passes
  - synthetic or marker-based manifest fails
  - RGB/depth/pose stream indexes are required
  - depth stream unit must be meters
  - static photo path and zero depth frames are rejected
  - manifest stream/head model references must point to existing files
  - `check_prereqs` reports invalid manifests when backing files are missing
- actual result: Manifest validation tests passed and prerequisite gate now validates manifest structure and backing files when a local manifest path exists.
- expected result: E2E evidence cannot be represented by synthetic, marker-based, static-media, incomplete, or fileless recording manifests.
- pass or fail: PASS for manifest gate behavior; BLOCKED for actual real dataset availability.
- evidence:
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_recording_manifest.py` -> PASS, 5 tests.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 31 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because local config and real data are not available.
  - independent QA backing-file gate review -> PASS, no issues found.
- blockers: A real outdoor or semi-outdoor RGB/depth/pose recording manifest and matching backing files are still missing.
- unresolved issues: E2E session validation remains blocked until real HoloLens 2 recording data exists.

## Test Pass: Field Session Report Export Gate

- task id or phase id: T8 partial / session evidence report
- tested cases:
  - report exports registered transform count, quality/error metrics, latency summary, failure codes, and media references
  - missing recording, transform, latency, failure, or media files block report generation
  - sessions without registered transform evidence are rejected
  - sessions without failure-event evidence are rejected
  - invalid latency values are rejected
- actual result: Session report tests passed; full E2E remains blocked until a real HoloLens 2 session is available.
- expected result: The exporter writes a report only from complete and contract-valid field evidence.
- pass or fail: PASS for report export gate behavior; BLOCKED for real outdoor E2E validation.
- evidence:
  - independent QA first pass -> FAIL, missing negative-test proof for absent transform, latency, failure, and media evidence files.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 6 tests after coverage fix.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 37 tests.
  - independent QA second pass -> PASS, no remaining issues for the report gate.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens 2 device session, Unity/UWP toolchain, head model asset, and field capture evidence are still missing.
- unresolved issues: Real Unity overlay, `hl2ss` streaming, ROI, point cloud, PnP, ICP, and field E2E validation are not implemented or verified yet.

## Test Pass: PC-to-Unity Display Message Contract

- task id or phase id: T3/T7 partial / display message contract
- tested cases:
  - registered Unity overlay message accepts only composed `MODEL` to `W_HL` transform with purpose `DISPLAY`
  - raw `W_PC` to `W_HL` display mappings are rejected as registered overlay payloads
  - control transform payloads are rejected for Unity overlay
  - stale transform quality is rejected
  - paused overlay state carries an explicit `FailureState`
- actual result: Contract tests passed; Unity build and HoloLens deployment remain blocked by missing tooling.
- expected result: Unity receives only quality-gated `MODEL` to `W_HL` display transforms or explicit failure states.
- pass or fail: PASS for contract behavior; BLOCKED for actual Unity runtime implementation.
- evidence:
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 18 tests.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 41 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA PC-to-Unity display contract review -> PASS, no remaining issues for the original display envelope slice.
  - RED: focused display-transform regression -> FAIL, `RegistrationService/unity_display_adapter.py` did not exist and production still treated a raw `W_PC` to `W_HL` mapping as the registered overlay payload.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 42 tests.
  - RED: independent QA display-transform review -> FAIL, direct Unity encoder path accepted boolean matrix values because `bool` passed the matrix numeric check.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> FAIL, boolean matrix values were accepted by `TransformRecord.validate()` and `UnityMessageEncoder.encode()`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 24 tests after boolean matrix hardening.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 8 tests after direct encoder regression coverage.
- blockers: Unity Editor with UWP/HoloLens support, Visual Studio UWP tooling, and real transform stream are still missing.
- unresolved issues: Unity scene, receiver, model loader, HUD, device deployment, and screenshot verification remain unimplemented.

## Test Pass: PC-to-Unity TCP Sender Boundary

- task id or phase id: T4/T7 partial / transport boundary
- tested cases:
  - encoder emits newline-delimited `UnityDisplayMessage` JSON
  - control-transform payloads are rejected before send
  - connection config requires host, valid TCP port, and positive timeout
  - sender writes the payload to a TCP receiver
  - connection failure raises `UnityTransportError`
- actual result: Transport tests passed; real Unity receiver remains blocked by Unity/UWP tooling.
- expected result: PC service can only send SharedContracts-valid Unity payloads, and transport failure is explicit.
- pass or fail: PASS for PC-side transport boundary; BLOCKED for Unity runtime receiver and deployment.
- evidence:
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 5 tests.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 46 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA PC-to-Unity TCP sender review -> PASS, no remaining issues for this slice.
- blockers: Unity receiver, HoloLens deployment, and real transform stream are still unavailable.
- unresolved issues: End-to-end Unity overlay cannot be verified until Unity/HoloLens prerequisites pass.

## Test Pass: UnityClient Receiver Source Slice

- task id or phase id: T7 partial / Unity receiver source
- tested cases:
  - receiver and overlay-state scripts exist
  - receiver exposes `ApplyMessageJson` and explicit registered/warning/paused/fault/disconnected states
  - registered payloads are gated on composed `MODEL` to `W_HL` display transforms before model movement
  - receiver source does not use `Matrix4x4.identity`, empty catches, or empty payloads as registered state
  - overlay state tracks quality, failure, and sequence evidence
  - PC sender flattens the composed display matrix into 16 float values for Unity JSON parsing after contract validation
- actual result: Source/static contract tests passed. Unity compile/runtime tests are still blocked by missing Unity tooling.
- expected result: The Unity source slice encodes the display-only safety boundary and does not claim runtime completion.
- pass or fail: PASS for source contract behavior; BLOCKED for Unity PlayMode/UWP/HoloLens validation.
- evidence:
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 5 tests.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 6 tests.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 52 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA UnityClient receiver source review -> PASS, no remaining issues for this slice.
- blockers: Unity Editor with UWP/HoloLens support and Visual Studio UWP tooling remain missing, so the scripts are not compile-verified in Unity yet.
- unresolved issues: Unity scene wiring, TCP receiver MonoBehaviour, model asset loading, HUD, PlayMode tests, device deployment, and screenshot verification remain open.

## Test Pass: UnityClient Status HUD Source Slice

- task id or phase id: T7 partial / Unity status HUD source
- tested cases:
  - HUD script exists and exposes `UpdateFromState(RegistrationOverlayState state)`
  - HUD requires status, quality, and failure text bindings
  - registered states render ROI, depth-point count, PnP reprojection error, ICP fitness/RMSE, transform age, and consecutive-frame evidence
  - non-registered states render explicit failure code and message
  - TCP listener requires `RegistrationStatusHud` and updates it when `LastNetworkState` changes
  - HUD and listener source do not use empty catches, `Matrix4x4.identity`, direct registered assignment, or default-pass branches
- actual result: Source/static HUD tests passed. Unity compile/runtime tests are still blocked by missing Unity tooling.
- expected result: Unity client has a visible state surface for registration quality and failure evidence instead of only storing state internally.
- pass or fail: PASS for source contract behavior; BLOCKED for Unity PlayMode/UWP/HoloLens validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> FAIL, `RegistrationStatusHud.cs` did not exist and listener did not require/update a HUD.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 10 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 46 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 161 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA UnityClient status HUD source slice review -> PASS, no blocking findings; runtime scene/prefab binding remains unverified without Unity/UWP tooling.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity Editor with UWP/HoloLens support, Visual Studio UWP tooling, HoloLens device setup, head model asset, and real field evidence remain missing.
- unresolved issues: The HUD source is not compile-verified in Unity, wired into a scene/prefab, deployed to HoloLens, or screenshot-verified on device.

## Test Pass: UnityClient Head Model Loader Source Slice

- task id or phase id: T7 partial / Unity head model loader source
- tested cases:
  - receiver exposes `ConfigureHeadModel(GameObject configuredHeadModel)`
  - null head model binding fails before overlay application
  - loader requires explicit `headModelPrefab`, `modelRoot`, and `RegistrationMessageReceiver`
  - loader instantiates only the configured prefab under the configured root
  - loaded head model is inactive until registration passes
  - loader binds the loaded model to the receiver
  - loader source does not create primitive or default model geometry
- actual result: Source/static loader tests passed. Unity compile/runtime and actual asset import remain blocked by missing Unity tooling and head-model asset.
- expected result: The Unity client has an explicit head-model loading boundary instead of relying only on a private inspector field.
- pass or fail: PASS for source contract behavior; BLOCKED for Unity PlayMode/UWP/HoloLens validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> FAIL, `RegistrationHeadModelLoader.cs` did not exist and receiver lacked explicit head-model binding API.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 12 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 48 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 163 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA UnityClient head model loader source slice review -> PASS, no blocking findings; Unity compile/runtime and actual model asset import remain unverified without Unity/UWP tooling and assets.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity Editor with UWP/HoloLens support, Visual Studio UWP tooling, scene/prefab serialized bindings, real head model asset, HoloLens device setup, and field evidence remain missing.
- unresolved issues: The loader is not compile-verified in Unity, wired to an actual prefab/root/receiver in a scene, deployed to HoloLens, or screenshot-verified with a real head model.

## Test Pass: UnityClient Project Scaffold

- task id or phase id: T7 partial / Unity project scaffold
- tested cases:
  - project version file exists and matches locked upstream Unity `2020.3.46f1`
  - package manifest declares Microsoft Mixed Reality OpenXR, Unity OpenXR, UGUI, test framework, Visual Studio integration, and required Unity modules
  - file-based package dependencies resolve inside `UnityClient/Packages`
  - manifest does not depend on upstream MRTK demo/example package assets
- actual result: Static project scaffold tests passed. Unity Editor package import and build remain blocked by missing Unity/UWP tooling.
- expected result: The Unity client can be opened as a pinned Unity project scaffold rather than only a scripts folder.
- pass or fail: PASS for static scaffold behavior; BLOCKED for Unity package restore, compile, UWP build, and HoloLens deployment.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py` -> FAIL, Unity project version and manifest files were missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 52 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 167 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA UnityClient project scaffold review -> PASS, no blocking findings; Unity package restore, compile, PlayMode, UWP build, deployment, and serialized bindings remain unverified without Unity/UWP tooling.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity Editor with UWP/HoloLens support, Visual Studio UWP tooling, package restore in Unity, UWP build, HoloLens device setup, and field evidence remain missing.
- unresolved issues: The scaffold has not been opened in Unity, package-restored, compiled, built for UWP, deployed, or screenshot-verified.

## Test Pass: Unity UWP Build Entry

- task id or phase id: T7 partial / Unity UWP build entry
- tested cases:
  - Unity editor build script configures WSA/UWP D3D ARM64 HoloLens build target
  - Unity editor build script requires enabled scenes and explicit `--build-output`
  - Python build wrapper fails fast when Unity Editor executable is missing
  - Python build wrapper fails fast when project scaffold or editor build script is missing
  - Python build wrapper emits Unity batchmode `-executeMethod HoloLensUwpBuild.Build` command
- actual result: Static build-entry and wrapper tests passed. The wrapper correctly fails fast on this workstation because Unity Editor is missing.
- expected result: There is a deterministic UWP/HoloLens build command path that cannot report a build without Unity, project files, scenes, and output prerequisites.
- pass or fail: PASS for build-entry behavior; BLOCKED for actual Unity build, Visual Studio deploy, and HoloLens validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, build entry files were missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 56 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 171 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - GREEN: `python apps\hololens2-head-registration\Verification\build_unity_client.py --unity-editor C:\Missing\Unity.exe --project-path apps\hololens2-head-registration\UnityClient --build-output apps\hololens2-head-registration\UnityClientBuild\HoloLensUwp --log-file apps\hololens2-head-registration\UnityClientBuild\unity-build.log` -> expected non-zero fail-fast result; Unity Editor executable is missing.
  - independent QA Unity UWP build entry review -> PASS, no blocking findings; Unity compile/build/deploy remains unverified without Unity/UWP tooling.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity Editor with UWP/HoloLens support, enabled Unity scene, package restore, Visual Studio UWP tooling, HoloLens device setup, and field evidence remain missing.
- unresolved issues: The build script has not been compiled by Unity, no scene is enabled in Build Settings, no UWP package was produced, and no HoloLens deployment occurred.

## Test Pass: Unity Scene Wiring Build Gate

- task id or phase id: T7 partial / Unity scene wiring build gate
- tested cases:
  - Unity build entry calls scene validation before `BuildPipeline.BuildPlayer`
  - enabled scene list is required
  - enabled scene path and backing file are required
  - `RegistrationTcpListener`, `RegistrationMessageReceiver`, `RegistrationStatusHud`, and `RegistrationHeadModelLoader` are required in the open scene
  - listener, HUD, and head-model loader serialized object references are required before build
  - validator source has no empty catches or default true pass
- actual result: Static source tests passed and independent QA accepted the scene-wiring gate. Unity Editor execution is still unavailable on this workstation.
- expected result: A HoloLens UWP build cannot be reported unless the overlay scene contains the required registration components and references.
- pass or fail: PASS for scene-wiring gate source behavior; BLOCKED for real Unity scene execution, package restore, build, deployment, and visual overlay verification.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, scene validator and build-entry call were missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 58 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 173 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - independent QA Unity scene validation build gate review -> PASS, no blocking findings; Unity Editor and scene/build settings assets remain unavailable.
- blockers: Unity Editor with UWP/HoloLens support, actual `.unity` scene asset, `EditorBuildSettings.asset`, real head-model prefab/asset metadata, Visual Studio UWP tooling, HoloLens device setup, and field evidence remain missing.
- unresolved issues: The validator has not been compiled or executed inside Unity, no actual scene has been generated by Unity, and no UWP/HoloLens deployment has occurred.

## Test Pass: Unity Registration Scene Preparation

- task id or phase id: T7 partial / Unity registration scene preparation
- tested cases:
  - scene builder source creates the registration scene through Unity Editor APIs
  - scene builder adds receiver, TCP listener, HUD, and head-model loader components
  - listener, HUD, and head-model loader serialized references are assigned before scene save
  - scene builder saves the scene, writes `EditorBuildSettings.scenes`, and runs the scene validator
  - Python wrapper requires real Unity executable, project scaffold, scene builder script, explicit scene asset path, explicit head model asset path, existing head model asset file, and log parent
  - missing Unity executable fails before any scene-generation success can be reported
- actual result: Static source tests and wrapper fail-fast tests passed. Unity scene generation itself is still unavailable on this workstation.
- expected result: When Unity and a real head model asset are available, the client has a deterministic command path to generate its own minimal markerless-registration scene rather than copying the external demo scene.
- pass or fail: PASS for scene-preparation command/source behavior; BLOCKED for actual Unity execution, generated `.unity` scene asset, generated `EditorBuildSettings.asset`, UWP build, HoloLens deploy, and visual verification.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> FAIL, scene builder and Python wrapper were missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 62 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 177 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\prepare_unity_scene.py --unity-editor C:\Missing\Unity.exe --project-path apps\hololens2-head-registration\UnityClient --scene-path Assets/Scenes/MarkerlessHeadRegistration.unity --head-model-asset Assets/HeadModels/SubjectHead.obj --log-file apps\hololens2-head-registration\UnityClientBuild\unity-scene.log` -> expected non-zero fail-fast result; Unity Editor executable is missing.
  - independent QA Unity scene preparation review -> PASS, no blocking findings; actual Unity Editor execution remains unavailable.
- blockers: Unity Editor with UWP/HoloLens support, real imported Unity head-model asset under `Assets/`, generated `.unity` and `EditorBuildSettings.asset`, Visual Studio UWP tooling, HoloLens device setup, and field evidence remain missing.
- unresolved issues: Unity has not executed the scene builder, no actual scene asset exists in `UnityClient`, and no build/deploy/screenshot verification has occurred.

## Test Pass: Unity Head Model Import Gate

- task id or phase id: T5/T7 partial / validated head model import for Unity display
- tested cases:
  - a valid meter-scale OBJ head model with accepted metadata is copied into `UnityClient/Assets/HeadModels`
  - imported metadata is rewritten to point to the Unity asset and preserve source asset/source metadata evidence
  - imported metadata revalidates through the existing `head_model_asset` gate
  - non-OBJ source assets are rejected for Unity display import
  - Unity asset paths outside `Assets/`, backslash paths, wrong suffixes, traversal, existing asset/metadata collisions, and Windows/Unity unsafe `:` paths are rejected
  - missing source head model asset fails before any import record is emitted
- actual result: Import gate tests passed after independent QA found and the implementation fixed unsafe `:` path acceptance.
- expected result: Unity scene preparation can receive only an explicitly imported, metadata-preserving OBJ head model asset under `Assets/`.
- pass or fail: PASS for import gate behavior; BLOCKED for importing a real subject model, Unity asset database import, generated scene, UWP build, HoloLens deploy, and visual verification.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL, importer file was missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_project_scaffold.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 34 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 181 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\import_unity_head_model.py --source-asset D:\Missing\subject_head.obj --source-metadata D:\Missing\subject_head.metadata.json --unity-project apps\hololens2-head-registration\UnityClient --unity-asset-path Assets/HeadModels/SubjectHead.obj` -> expected non-zero fail-fast result; source head model asset is missing.
  - independent QA Unity head model import review -> FAIL, unsafe `:` paths were accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL after adding colon/ADS path regression coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 4 tests after path validation fix.
  - independent QA Unity head model import re-review -> PASS, no blocking findings.
- blockers: Real subject head model OBJ with accepted meter/orientation metadata, Unity Editor import, generated scene, UWP build, HoloLens setup, and field evidence remain missing.
- unresolved issues: The repository still has no real imported subject head model asset under UnityClient because the required real model asset is not available.

## Test Pass: Unity Client Preparation Orchestrator

- task id or phase id: T7 partial / ordered UnityClient preparation
- tested cases:
  - missing Unity executable fails before importing the head model
  - missing scene log parent fails before importing the head model
  - valid preflight imports the validated head model, then passes the imported Unity asset path into scene generation
  - focused related regressions for head-model import, scene preparation, build entry, and head-model metadata still pass
- actual result: The orchestrator source and tests passed. Actual Unity batchmode scene generation remains unavailable because Unity is missing.
- expected result: Operators get one ordered command for UnityClient preparation without partial copied assets when Unity prerequisites are missing.
- pass or fail: PASS for orchestration behavior; BLOCKED for actual Unity execution, real model import, generated scene, UWP build, HoloLens deploy, and field verification.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> FAIL, orchestrator file was missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> PASS, 21 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 184 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\prepare_unity_client.py --unity-editor C:\Missing\Unity.exe --source-asset D:\Missing\subject_head.obj --source-metadata D:\Missing\subject_head.metadata.json --unity-project apps\hololens2-head-registration\UnityClient --unity-asset-path Assets/HeadModels/SubjectHead.obj --scene-path Assets/Scenes/MarkerlessHeadRegistration.unity --scene-log apps\hololens2-head-registration\UnityClientBuild\unity-scene.log` -> expected non-zero fail-fast result; Unity executable is missing before import.
  - independent QA Unity client preparation orchestrator review -> PASS, no blocking findings.
- blockers: Unity Editor, real subject OBJ with accepted metadata, Unity scene-generation execution, UWP toolchain, HoloLens setup, and field evidence remain missing.
- unresolved issues: No actual `Assets/HeadModels` asset or `.unity` scene has been generated in this workspace because required real prerequisites are missing.

## Test Pass: Unity Prepare Hardening

- task id or phase id: T7 partial / path hardening and cleanup
- tested cases:
  - unsafe scene paths containing `:` or traversal are rejected before import side effects
  - unsafe Unity head-model target paths containing `:` are rejected before source asset lookup
  - scene builder path validation rejects unsafe scene/head model assets consistently
  - scene-generation failure removes only imported Unity head-model files and preserves unrelated project/source files
  - cleanup refuses to touch paths outside the Unity project
- actual result: The path hardening and cleanup tests passed after a red-green plus independent QA fix cycle. Unity execution remains unavailable.
- expected result: No partial UnityClient asset import remains when scene generation fails, and unsafe path evidence is rejected as early as possible.
- pass or fail: PASS for path hardening and cleanup behavior; BLOCKED for actual Unity batchmode scene generation and later HoloLens deploy.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> FAIL after adding unsafe path coverage.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> FAIL after adding unsafe path coverage.
  - independent QA Unity prepare hardening review -> FAIL, unsafe scene path and unsafe Unity target path were not rejected early enough.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> FAIL after adding source-missing plus unsafe target path coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py` -> PASS, 5 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py` -> PASS, 5 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py` -> PASS, 5 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_head_model_import.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> PASS, 25 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 188 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA Unity prepare hardening re-review -> PASS, no blocking findings.
- blockers: Unity Editor, real subject OBJ with accepted metadata, Unity batchmode scene execution, UWP toolchain, HoloLens setup, and field evidence remain missing.
- unresolved issues: The workspace still cannot produce a real Unity-generated scene or deployment because Unity is not installed.

## Test Pass: PC-to-Unity Display Transform Adapter

- task id or phase id: T3/T7 regression / display transform composition
- tested cases:
  - accepted PC registration output remains `MODEL` to `W_PC` with purpose `CONTROL`
  - explicit `W_PC` to `W_HL` display mapping is composed with the control transform
  - Unity overlay output is `MODEL` to `W_HL` with purpose `DISPLAY`
  - raw world-to-HoloLens mappings, wrong control frames, invalid homogeneous matrices, and boolean timestamps are rejected before transport encoding
  - Unity source requires `MODEL` to `W_HL` display payloads before moving the model
- actual result: Adapter, SharedContracts, transport, and Unity source tests passed. Unity compile/runtime and real HoloLens overlay remain blocked by missing tooling and device prerequisites.
- expected result: PC-side control evidence is never sent directly as Unity overlay, and `W_PC` to `W_HL` is used only as a display mapping input.
- pass or fail: PASS for display-transform composition behavior; BLOCKED for actual Unity runtime implementation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> FAIL, `RegistrationService/unity_display_adapter.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 42 tests.
  - RED: independent QA display-transform review -> FAIL, direct Unity encoder path accepted boolean matrix values and serialized them as floats.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> FAIL, boolean matrix values were accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests after shared matrix validator hardening.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 44 tests after direct encoder regression coverage.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 159 tests.
  - independent QA boolean matrix regression fix review -> PASS, focused shared/transport, display-chain, full Verification discovery, production scan, and direct encoder bool-matrix probe all passed.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity/UWP tooling, HoloLens device setup, target conda runtime, Open3D, detector assets, head model asset, and real outdoor session data remain unavailable.
- unresolved issues: The composed display payload has not been compiled in Unity, deployed to HoloLens, or verified against a live outdoor subject.

## Test Pass: UnityClient TCP Listener Source Slice

- task id or phase id: T7 partial / Unity TCP listener source
- tested cases:
  - listener script exists
  - listener uses `TcpListener`, `AcceptTcpClient`, line-based `ReadLine`, and `ConcurrentQueue<string>`
  - listener queues messages for `RegistrationMessageReceiver.ApplyMessageJson` on `Update()`
  - listener reports socket, IO, and disposal errors as explicit fault states
  - listener source does not use empty catches, `Matrix4x4.identity`, or direct registered assignment
- actual result: Source/static listener tests passed. Unity compile/runtime tests are still blocked by missing Unity tooling.
- expected result: Unity source has a display-only TCP receive boundary and does not silently alter overlay state on network failure.
- pass or fail: PASS for source contract behavior; BLOCKED for Unity PlayMode/UWP/HoloLens validation.
- evidence:
  - independent QA first pass -> FAIL, static test did not prove `ApplyMessageJson` was called inside `Update()`.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py` -> PASS, 8 tests after strengthening the `Update()` method-body assertion.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 55 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA second pass -> PASS, no remaining issues for this slice.
- blockers: Unity Editor with UWP/HoloLens support, Visual Studio UWP tooling, and HoloLens device setup remain missing.
- unresolved issues: Unity compile, scene/prefab wiring, PlayMode tests, UWP package, HoloLens deployment, and visual screenshot verification remain open.

## Test Pass: PC Stream Metrics Recorder

- task id or phase id: T4 partial / stream timing metrics
- tested cases:
  - report includes session id, stream id, depth mode, frame count, fps, dropped frame count/rate, and P95 latency
  - out-of-order frames are rejected
  - depth mode changes inside one stream report are rejected
  - negative latency and invalid depth modes are rejected
  - report requires at least two frames
  - JSON export writes the same report returned by the recorder
- actual result: Stream metrics tests passed. Real HoloLens frame acquisition remains blocked by device/config prerequisites.
- expected result: The PC service has a strict metrics evidence sink ready for real streams without claiming stream integration.
- pass or fail: PASS for metrics recorder behavior; BLOCKED for real HoloLens stream validation.
- evidence:
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_stream_metrics.py` -> PASS, 5 tests.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 60 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA PC stream metrics review -> PASS, no remaining issues for this slice.
- blockers: HoloLens 2 device IP/trust/Research Mode and real RGB/depth stream setup are still missing.
- unresolved issues: The recorder is not yet connected to `hl2ss`; real frame timing evidence has not been captured.

## Test Pass: Depth ROI To Point Cloud Converter

- task id or phase id: T5 partial / point-cloud conversion
- tested cases:
  - valid meter-scale ROI converts to `W_PC` point cloud and reports point count, ROI confidence, depth values, and coordinates
  - non-meter units are rejected
  - low ROI confidence is rejected
  - out-of-bounds ROI and invalid intrinsics are rejected
  - insufficient valid depth points are rejected
  - non-finite depth values are rejected
  - depth dimensions must match camera intrinsics
- actual result: Point-cloud conversion tests passed. Real ROI detection and real HoloLens depth frame input remain blocked.
- expected result: The conversion utility emits point-cloud evidence only from valid meter-scale ROI input.
- pass or fail: PASS for point-cloud conversion utility; BLOCKED for real outdoor ROI and depth-frame validation.
- evidence:
  - independent QA first pass -> FAIL, negative depth values were skipped instead of rejected and `bounds_m` lacked test coverage.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_point_cloud.py` -> PASS, 6 tests after rejecting negative depth and asserting `bounds_m`.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 66 tests.
  - independent QA second pass -> PASS, no remaining issues for this slice.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real RGB/depth stream, ROI detector, and outdoor recording data are still missing.
- unresolved issues: The converter is not yet connected to `hl2ss` frames or a real markerless head ROI detector.

## Test Pass: Head Model Asset Metadata Gate

- task id or phase id: T0 / T5 / T6 partial
- tested cases:
  - valid `.ply` head model plus metadata is accepted
  - missing asset, missing metadata, and invalid suffix are rejected
  - metadata must specify `unit=m`, `orientation=RAS/LPS`, `coordinate_frame=MODEL`, `scale_to_m=1.0`, and non-empty source
  - metadata `asset_path` must match the configured model path
  - invalid metadata JSON is rejected
  - prerequisite checks require `assets.head_model_metadata_path` and reject invalid metadata
- actual result: Head model asset and metadata gate tests passed.
- expected result: Model point-cloud preparation cannot proceed unless the subject head model has explicit meter-scale unit and orientation metadata.
- pass or fail: PASS for metadata gate behavior; BLOCKED for real subject head model acquisition.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> FAIL, `head_model_asset.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_model_asset.py` -> PASS, 4 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, invalid metadata did not block prerequisites.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 9 tests.
  - independent QA first pass -> FAIL, missing metadata files did not emit `head_model.metadata.valid`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, added missing metadata semantic failure coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 9 tests after semantic failure fix.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 97 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 98 tests after missing metadata semantic failure fix.
  - independent QA second pass -> PASS, no remaining issues for this slice.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real subject head model asset and metadata are not present in local config.
- unresolved issues: This validates model evidence; it does not acquire or generate a subject head model.

## Test Pass: Markerless Head ROI Gate

- task id or phase id: T5 partial / ROI validation
- tested cases:
  - valid markerless head ROI returns accepted ROI metrics
  - low confidence ROI is rejected
  - marker-point-based ROI is rejected
  - boolean confidence evidence is rejected
  - non-head category is rejected
  - out-of-bounds ROI is rejected
  - too-small ROI is rejected
  - invalid frame dimensions and missing detector name are rejected
  - missing category evidence is rejected
- actual result: ROI gate tests passed. OpenCV DNN detector boundary now exists, while live outdoor detector validation remains blocked.
- expected result: Only markerless, high-confidence, in-frame head ROI evidence can enter point-cloud generation.
- pass or fail: PASS for ROI gate behavior; BLOCKED for real detector/runtime integration.
- evidence:
  - independent QA first pass -> FAIL, `HeadRoiObservation.category` defaulted to `head` and allowed omitted category evidence.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> PASS, 4 tests after making `category` required and explicit.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 70 tests.
  - independent QA second pass -> PASS, no remaining issues for this slice.
  - independent QA T5 detector-boundary review -> FAIL, direct ROI evidence accepted `confidence=True` as 1.0.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> PASS, 4 tests after rejecting boolean confidence evidence.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens RGB/depth stream, outdoor recording data, and detector model/config files are still missing.
- unresolved issues: This gate validates detector output contracts; real outdoor detector accuracy is covered by the OpenCV DNN detector boundary and still requires field data.

## Test Pass: OpenCV DNN RGB Head ROI Detector Boundary

- task id or phase id: T5 partial / RGB detector boundary
- tested cases:
  - OpenCV DNN face detection output becomes markerless head ROI evidence
  - no detections are rejected
  - low confidence detections are rejected by the ROI quality gate
  - confidence above 1.0 is rejected as non-normalized
  - invalid normalized coordinates are rejected
  - invalid BGR frame shape is rejected
  - missing DNN model/config paths are rejected by the loader and by M0 prerequisite checks
  - missing DNN net is rejected as an explicit detector boundary failure
  - detector model/config suffixes are rejected by M0 when not `.caffemodel` and `.prototxt`
- actual result: Detector boundary and prerequisite tests passed. This validates the PC-side detector interface without claiming real outdoor detection evidence.
- expected result: RGB/PV frame processing can enter point-cloud generation only through explicit, markerless, normalized head ROI evidence.
- pass or fail: PASS for detector boundary behavior; BLOCKED for live HoloLens PV frames and real outdoor detector validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> FAIL, `rgb_head_detector.py` did not exist.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> FAIL, direct ROI evidence with `confidence=1.01` was accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, missing DNN detector model/config files were not reported by M0.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 11 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 134 tests.
  - independent QA T5 detector-boundary review -> FAIL, missing DNN net raised `AttributeError`, boolean ROI confidence was accepted, and detector suffix coverage was absent.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> FAIL, missing DNN net did not raise `RgbHeadDetectorError`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> FAIL, boolean confidence was accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_rgb_head_detector.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_head_roi.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 12 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 135 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites and `prereqs.local.json` are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens PV/depth stream, local detector model/config files, real outdoor recording data, and field detector validation remain unavailable.
- unresolved issues: This slice does not prove detector accuracy on real outdoor human heads and does not wire detector output to live depth ROI conversion.

## Test Pass: Observed Head Point Cloud From RGB ROI And Aligned Depth

- task id or phase id: T5 partial / observed head point-cloud builder
- tested cases:
  - RGB DNN detector ROI plus aligned meter-scale depth frame produces `W_PC` observed head point-cloud evidence
  - RGB/depth dimension mismatch is rejected before ROI coordinates are applied to depth
  - RGB/depth alignment rejection runs before detector execution when the detector boundary is invalid
  - detector failure is surfaced as explicit observed-head point-cloud failure
  - depth unit failure is surfaced as explicit observed-head point-cloud failure
  - point-cloud conversion rejects boolean ROI confidence, non-normalized ROI confidence, boolean depth values, and boolean `min_points`
- actual result: Observed head point-cloud builder tests passed using deterministic BGR/depth arrays without claiming live HoloLens frame capture. Independent QA added alignment-before-detector order coverage.
- expected result: Accepted RGB ROI evidence can feed depth ROI point-cloud generation only when depth is already aligned to the RGB frame.
- pass or fail: PASS for observed-head point-cloud builder behavior; BLOCKED for live HoloLens aligned RGB/depth input.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py` -> FAIL, `observed_head_point_cloud.py` did not exist.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_point_cloud.py` -> FAIL, boolean ROI confidence and boolean depth values were accepted by point-cloud conversion.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_point_cloud.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 138 tests.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites and `prereqs.local.json` are still missing.
  - RED: independent QA T5 observed head point-cloud review -> FAIL, no focused test proved the alignment gate executes before detector failure.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py` -> PASS, 4 tests after adding alignment-before-detector coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_point_cloud.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 139 tests.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites and `prereqs.local.json` are still missing.
- blockers: Live HoloLens PV/depth stream, explicit RGB-depth alignment evidence, detector files, real outdoor recording data, and field validation remain unavailable.
- unresolved issues: This slice does not decode live HL2SS payloads or perform RGB-depth registration; it consumes already-aligned arrays only.

## Test Pass: Initial Pose Evidence Gate

- task id or phase id: T6 partial / initial pose evidence
- tested cases:
  - valid PnP evidence requires markerless input, enough landmarks, reprojection error <= 8 px, finite matrix, and `MODEL` to `W_PC`
  - PnP rejects high reprojection error, too few landmarks, and marker-point usage
  - PnP rejects omitted markerless evidence
  - explicit manual coarse alignment requires operator id and reason
  - manual coarse alignment rejects missing or whitespace operator id, missing or whitespace reason, marker-point usage, and omitted markerless evidence
  - unknown modes, non-finite matrices, and HoloLens display frame as target are rejected
- actual result: Initial pose evidence gate tests passed. Actual landmark extraction and solvePnP computation remain blocked.
- expected result: ICP can only receive initial pose evidence from valid PnP or explicit manual coarse alignment records.
- pass or fail: PASS for evidence gate behavior; BLOCKED for real PnP/manual UI runtime integration.
- evidence:
  - independent QA first pass -> FAIL, omitted markerless evidence and whitespace manual metadata were accepted.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> PASS, 5 tests after strict marker flag and manual metadata fix.
  - independent QA second pass -> FAIL, accepted manual coarse alignment records still returned untrimmed operator/reason metadata.
  - `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> PASS, 6 tests after returning normalized manual metadata.
  - `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 76 tests.
  - independent QA third pass -> PASS, confirmed strict markerless flag, normalized manual metadata, unknown-mode rejection, `W_PC` target enforcement, and no production mock/fallback/default-pass matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real RGB/depth stream, head landmarks, operator UI, and solvePnP/OpenCV integration are still missing.
- unresolved issues: This is not a PnP solver yet; it validates evidence before ICP.

## Test Pass: Python Algorithm Dependency Gate

- task id or phase id: T0 / T6 partial
- tested cases:
  - prerequisite checks require `cv2`, `numpy`, and `open3d`
  - missing `open3d` blocks prerequisite completion even when config, upstream path, model asset, and recording manifest are otherwise valid
  - live prerequisite command reports installed `cv2` and `numpy` but missing `open3d`
- actual result: Python algorithm dependency checks passed in tests; the live workstation still fails fast on missing Open3D.
- expected result: ICP implementation cannot be entered unless Open3D is available in the runtime.
- pass or fail: PASS for dependency gate behavior; BLOCKED for actual Open3D ICP execution on this workstation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, missing `open3d` was not checked.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 89 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result with missing `python.open3d`, Unity/UWP, CMake, local config, and real field data.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA pass -> PASS, no remaining issues for this slice.
- blockers: Open3D Python package is missing, along with Unity/UWP tooling, local config, real head model asset, and real outdoor recording.
- unresolved issues: This does not run ICP; it prevents the service from reaching ICP without its required runtime package.

## Test Pass: Python 3.9.16 Conda Environment Gate

- task id or phase id: T0 / T6 partial
- tested cases:
  - prerequisite checks require Conda availability
  - prerequisite checks require exact Python 3.9.16 for RegistrationService
  - prerequisite checks require an active conda environment
  - live prerequisite command reports the current workstation as wrong runtime instead of continuing toward PnP/ICP
- actual result: Python runtime environment checks passed in tests; the live workstation still fails fast on missing Conda, wrong Python version, inactive conda environment, and missing Open3D.
- expected result: RegistrationService cannot start real PnP/ICP unless it is running inside the planned Python 3.9.16 conda environment.
- pass or fail: PASS for runtime environment gate behavior; BLOCKED for actual configured Python 3.9.16 conda runtime on this workstation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, runtime environment preconditions were not checked.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 90 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result with missing Conda, Python 3.9.16 mismatch, inactive conda env, missing `python.open3d`, Unity/UWP, CMake, local config, and real field data.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA pass -> PASS, no remaining issues for this slice.
- blockers: Conda is missing or not on PATH, the active Python is not 3.9.16, no conda environment is active, and Open3D is missing.
- unresolved issues: This does not create the conda environment yet; it prevents running the RegistrationService under the wrong runtime.

## Test Pass: RegistrationService Conda Environment Manifest

- task id or phase id: T0 / T6 partial
- tested cases:
  - environment manifest exists at `RegistrationService/environment.yml`
  - manifest declares `hl2ss-head-registration`, `conda-forge`, `python=3.9.16`, `pip`, and pip dependencies
  - manifest includes every locked Python requirement from `external/HL2SS-Depth-Registration/requirements.txt`
  - Open3D, OpenCV, and NumPy pins are present in the manifest
- actual result: Environment manifest tests passed. Live environment is still not created or active.
- expected result: A developer can recreate the planned RegistrationService runtime from a checked-in conda manifest, while live startup remains gated by actual runtime checks.
- pass or fail: PASS for manifest coverage; BLOCKED for live conda environment creation and activation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_environment.py` -> FAIL, `environment.yml` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_environment.py` -> PASS, 2 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 92 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because the live environment is still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Conda is missing or not on PATH, the active Python is not 3.9.16, no conda environment is active, and Open3D is missing.
- unresolved issues: This does not install dependencies; it records the required environment so setup can be executed explicitly.

## Test Pass: ICP Quality Gate

- task id or phase id: T6 partial / ICP quality gate
- tested cases:
  - valid ICP evidence returns a `Registered` SharedContracts result and `MODEL` to `W_PC` control transform
  - low ROI confidence, insufficient depth points, high PnP reprojection error, low ICP fitness, high ICP RMSE, stale transform age, and insufficient consecutive frames are rejected
  - non-positive ICP elapsed time, non-finite elapsed time, zero iterations, and negative timestamp are rejected
  - marker-point use, omitted markerless evidence, and unknown initial pose mode are rejected
  - invalid source/target frames and non-finite matrix values are rejected
- actual result: ICP quality gate tests passed. Actual Open3D ICP computation remains blocked.
- expected result: Only markerless ICP evidence meeting all thresholds can create a registered `MODEL` to `W_PC` transform.
- pass or fail: PASS for ICP evidence gate behavior; BLOCKED for real Open3D ICP runtime integration.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> FAIL, `icp_quality.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 5 tests.
  - independent QA first pass -> FAIL, boolean values were accepted as numeric ICP quality evidence.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> FAIL, added boolean numeric evidence rejection tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 6 tests after rejecting bool numeric/integer evidence.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 81 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 82 tests after bool evidence fix.
  - independent QA second pass -> PASS, no remaining issues for this slice.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real point clouds, head model asset/metadata, Open3D runtime wiring, and field data remain missing.
- unresolved issues: This is not an ICP solver yet; it validates ICP result evidence before transform emission.

## Test Pass: OpenCV solvePnP Initial Pose

- task id or phase id: T6 partial / OpenCV solvePnP initial pose
- tested cases:
  - synthetic 3D model landmarks projected through OpenCV produce an accepted `MODEL` to `W_PC` initial pose
  - marker-point usage and omitted markerless evidence are rejected
  - too few landmarks, mismatched model/image point counts, malformed point dimensions, and non-finite image points are rejected
  - invalid camera matrix, invalid distortion coefficients, and invalid `RGB_CAMERA` to `W_PC` matrix are rejected
  - high reprojection error is rejected before ICP
- actual result: OpenCV solvePnP tests passed using the installed OpenCV runtime.
- expected result: PnP initialization produces only accepted world-frame pose evidence with reprojection error <= 8 px.
- pass or fail: PASS for solvePnP computation boundary; BLOCKED for real landmark detector and real HoloLens frame integration.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py` -> FAIL, `solve_pnp.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py` -> PASS, 5 tests.
  - independent QA first pass -> FAIL, non-canonical camera matrix, non-homogeneous `RGB_CAMERA` to `W_PC` matrix, and bool numeric initial-pose evidence were accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py` -> FAIL, added camera bottom-row and camera-to-world last-row rejection tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> FAIL, added bool numeric evidence rejection tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py` -> PASS, 5 tests after stricter camera matrix validation.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> PASS, 7 tests after stricter initial-pose numeric validation.
  - independent QA second pass -> FAIL, shared initial-pose gate still accepted non-homogeneous `matrix4x4` evidence.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> FAIL, added non-homogeneous matrix rejection coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_initial_pose.py` -> PASS, 7 tests after enforcing homogeneous matrix last row.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 87 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 88 tests after QA fixes.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 88 tests after shared matrix homogeneity fix.
  - independent QA final pass -> PASS, no remaining issues for this slice.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because Unity/UWP, CMake, local config, and real field data are not available.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real RGB frames, real face/head landmarks, HoloLens RGB camera to `W_PC` pose, and field recording data remain missing.
- unresolved issues: This is not detector integration; it computes PnP after landmark and calibration evidence already exists.

## Test Pass: Head Model Geometry Extraction

- task id or phase id: T5 / T6 partial
- tested cases:
  - OBJ vertices produce meter-scale `MODEL` point-cloud evidence
  - ASCII PLY vertices produce meter-scale `MODEL` point-cloud evidence
  - ASCII STL vertices produce meter-scale `MODEL` point-cloud evidence
  - metadata validation still gates geometry extraction
  - insufficient vertices, non-finite vertices, and invalid metadata are rejected
- actual result: Head model geometry extraction tests passed.
- expected result: The pipeline can derive model-side point evidence from a validated head model asset before entering ICP.
- pass or fail: PASS for geometry extraction behavior; BLOCKED for real subject head model asset acquisition.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_model_point_cloud.py` -> FAIL, `model_point_cloud.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_model_point_cloud.py` -> PASS, 5 tests.
  - independent QA first pass -> FAIL, binary PLY headers were accepted as ASCII PLY and bool `min_vertices` rejection lacked explicit test coverage.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_model_point_cloud.py` -> FAIL, added non-ASCII PLY rejection coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_model_point_cloud.py` -> PASS, 6 tests after PLY format fix and bool `min_vertices` coverage.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 103 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 104 tests after QA fixes.
  - independent QA second pass -> PASS, no remaining issues for this slice.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real subject head model asset and metadata remain unavailable in the local config.
- unresolved issues: This is geometry extraction only; it does not perform ICP or claim a clinical-quality fit.

## Test Pass: Session Evidence Writer

- task id or phase id: T8 partial / session evidence writer
- tested cases:
  - writer creates transform, latency, failure, media, and session manifest evidence that `session_report.py` can consume
  - registered results must pass the shared registration contract before being written
  - invalid latency values are rejected before they reach the report path
  - missing media files are rejected before session finish
  - out-of-session media files are rejected before session finish
  - boolean latency values in JSONL evidence are rejected by the report reader
  - non-registered results without explicit failure evidence are rejected
- actual result: Session evidence writer tests passed, and the generated session manifest was accepted by the existing report builder.
- expected result: Field-session evidence can be persisted as JSON/JSONL files without inventing transforms or hiding invalid evidence.
- pass or fail: PASS for session evidence writer behavior; BLOCKED for real outdoor HoloLens 2 session capture and Unity runtime validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> FAIL, `session_evidence.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 3 tests.
  - independent QA first pass -> FAIL, boolean latency values from JSONL evidence were accepted by `session_report.py`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> FAIL, added boolean latency cases reproduced the issue.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 6 tests after rejecting boolean latency values.
  - manual out-of-session media probe -> PASS, `SessionEvidenceWriter.add_media_reference()` rejected a real file outside `session_dir`.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 107 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA second pass -> PASS, no remaining issues for this slice.
- blockers: Real HoloLens device configuration, real outdoor RGB/depth/pose data, Unity/UWP toolchain, Conda Python 3.9.16 runtime, Open3D, and local prereq config remain unavailable.
- unresolved issues: This writer records evidence after the pipeline produces it; it does not perform stream capture, registration, or Unity overlay verification.

## Test Pass: HL2SS Stream Configuration Boundary

- task id or phase id: T4 partial / HL2SS stream configuration
- tested cases:
  - stream config rejects missing HoloLens IP, unsupported depth mode, and boolean buffer sizes
  - module loader rejects missing selected-fork `viewer` files
  - PV RGB, Long Throw depth, and Spatial Input producer ports are configured with expected HL2SS constants
  - AHAT depth mode configures AHAT port, H265 profile, bitrate, and expected depth dimensions
  - configured stream plan reports `streaming=False` and does not claim frame arrival
- actual result: Stream configuration boundary tests passed, and a vendored-fork configure probe produced a PV RGB + Long Throw depth + Spatial Input plan without starting capture.
- expected result: PC service has a validated bridge from local prereq config to HL2SS producer setup before real-device capture starts.
- pass or fail: PASS for configuration boundary behavior; BLOCKED for live HoloLens stream startup, frame capture, metrics from device data, and RegistrationService orchestration.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, `hl2ss_stream.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 111 tests.
  - vendored fork configure probe -> PASS, `HL2SSStreamPlan(... streaming=False)` with `PERSONAL_VIDEO`, `RM_DEPTH_LONGTHROW`, and `SPATIAL_INPUT`.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- independent QA finding and fix:
  - FAIL: `load_hl2ss_modules()` could reuse a previously imported `hl2ss` module from another viewer path, so selected fork constants were not guaranteed in a long-running process.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, cache-isolation test returned stale `hl2ss.SOURCE_MARKER`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 5 tests after loading `viewer/hl2ss.py` and `viewer/hl2ss_mp.py` directly from the configured fork path.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 112 tests.
  - vendored fork configure probes -> PASS for Long Throw and AHAT; both returned PV RGB + requested depth + Spatial Input with `streaming=False`.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not start network capture, create sinks, read frames, or mark T4 complete.

## Test Pass: HL2SS Stream Lifecycle Boundary

- task id or phase id: T4 partial / HL2SS start-stop lifecycle
- tested cases:
  - `start()` rejects calls before explicit `configure()`
  - start initializes and starts PV RGB, selected depth, and Spatial Input ports with the configured buffer size
  - start creates one sink per configured port and records attach responses without exposing frame payloads
  - `stop()` detaches all sinks and stops started ports in reverse order
  - start failure raises `HL2SSStreamError` and leaves `is_streaming=False`
  - partial start failure stops already-started ports before surfacing the error
- actual result: Stream lifecycle boundary tests passed after independent QA found and fixed a partial-start resource leak. The lifecycle owns producer/sink calls but still does not read frames or emit registration.
- expected result: PC stream integration has a tested lifecycle boundary ready for real HoloLens capture once device/runtime prerequisites are supplied.
- pass or fail: PASS for lifecycle boundary behavior; BLOCKED for live HoloLens network capture and real frame metrics.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, lifecycle API did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 115 tests.
  - independent QA lifecycle review -> FAIL, partial start failure left already-started HL2SS ports active while `is_streaming=False` prevented normal `stop()`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, partial-start cleanup test expected stop calls for already-started ports.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 9 tests after releasing started ports and created sinks on start failure.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 116 tests.
  - vendored fork configure probes -> PASS for Long Throw and AHAT; selected `external/HL2SS-Depth-Registration/viewer/hl2ss.py` was loaded directly.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not call live network capture in the current workstation and does not mark stream metrics or T4 complete.

## Test Pass: HL2SS Sink Frame Polling Boundary

- task id or phase id: T4 partial / HL2SS sink polling
- tested cases:
  - polling rejects calls before stream start
  - started sessions poll every attached sink with `get_most_recent_frame()`
  - polling rejects a missing attached sink for any configured port
  - polled RGB, depth, and pose items become shared `FramePacket` records with expected stream type and source frame
  - HL2SS 100 ns timestamps are converted to milliseconds
  - boolean timestamps, invalid frame stamps, missing or empty payloads, and invalid RGB/depth pose matrices are rejected
- actual result: Sink polling boundary tests passed after independent QA found and fixed invalid evidence acceptance. Polling returns validated frame evidence with raw payload and pose references, but no registration result.
- expected result: Once live HoloLens sinks are attached, the PC service can pull frame evidence into shared contracts before ROI, point cloud, PnP, or ICP steps run.
- pass or fail: PASS for sink polling boundary behavior; BLOCKED for live HoloLens frame capture and real stream metrics.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, `poll_most_recent()` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 11 tests.
  - independent QA sink polling review -> FAIL, empty byte payloads and non-matrix or invalid RGB/depth HL2SS pose evidence were accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, added invalid evidence test proved empty payload acceptance.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 12 tests after stricter payload and pose validation.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 119 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
  - independent QA sink polling review -> PASS after strict payload and pose validation fix; selected-fork loader and start/stop lifecycle coverage remain intact.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run live network polling on a device, convert payload images/depth arrays, or mark T4 complete.

## Test Pass: HL2SS Depth Frame Metrics Bridge

- task id or phase id: T4 partial / depth frame metrics bridge
- tested cases:
  - polled depth frame evidence is converted into `FrameTimingRecord`
  - two depth timing records update `StreamMetricsRecorder` frame count, dropped-frame count, drop rate, and latency max
  - missing depth frame evidence is rejected
  - duplicated depth frame evidence is rejected
  - boolean received timestamps are rejected before reaching metrics
  - unsupported depth modes are rejected
  - frame-like objects that are not `HL2SSFrameRecord` evidence are rejected
  - stream metrics recorder validation failures are surfaced as explicit HL2SS stream errors
- actual result: Depth frame timing bridge tests passed. The bridge links polled depth frame metadata to stream metrics without decoding payloads or emitting registration.
- expected result: Once live depth frames are polled, the PC service can produce the frame-rate, latency, and drop-rate evidence required by T4.
- pass or fail: PASS for depth frame metrics bridge behavior; BLOCKED for live HoloLens frame capture and real device metrics.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, depth timing bridge functions did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 14 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 121 tests.
  - independent QA depth metrics bridge review -> FAIL, direct calls to `record_depth_frame_timing()` accepted frame-like objects that were not polled `HL2SSFrameRecord` evidence.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, added `FrameLike(packet=...)` coverage reproduced the unpolled evidence defect.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 15 tests after strict `HL2SSFrameRecord` evidence checks.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 122 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run a live HoloLens session, decode RGB/depth arrays, or mark T4 complete.

## Test Pass: RegistrationService Stream Connection Orchestration

- task id or phase id: T4 partial / service stream orchestration
- tested cases:
  - stream connection rejects calls before prerequisite gate reaches `PrerequisitesReady`
  - stream connection calls the supplied stream boundary's `configure()` and `start()`
  - connected streams move service state to `Streaming`
  - streaming service still refuses to emit a registration result before downstream registration evidence exists
  - stream start failure raises `StreamConnectionBlocked` with `STREAM_CONNECTION_FAILED`
  - stream stop requires a started stream and returns state to `PrerequisitesReady`
  - stream stop failure raises `StreamConnectionBlocked` with `STREAM_STOP_FAILED` and leaves service state as `StreamFault`
- actual result: RegistrationService stream orchestration tests passed. The service now owns stream state without treating streaming as registration.
- expected result: PC service can move from prerequisite-ready state to explicit stream connection state while preserving no-transform-before-registration behavior.
- pass or fail: PASS for service stream orchestration behavior; BLOCKED for live HoloLens stream connection and real device metrics.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_service.py` -> FAIL, stream connection orchestration API did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_service.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 127 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run a live HoloLens stream.

## Test Pass: HL2SS Stream Config From Prereqs

- task id or phase id: T4 partial / stream config from local prerequisites
- tested cases:
  - local prerequisite config without `streams.depth_mode` is rejected before HL2SS producer configuration
  - local prerequisite config with explicit HoloLens IP, upstream fork path, depth mode, RGB source, buffer size, PV settings, AHAT bitrate, and decoded format creates a validated `HoloLensStreamConfig`
  - M0 prerequisite gate now reports missing `config.streams.depth_mode`
  - M0 prerequisite gate rejects unsupported depth modes such as `SHORT_THROW`
  - Direct `HoloLensStreamConfig` construction requires an explicit depth mode and no longer carries a constructor-level Long Throw default
- actual result: Stream config construction from local prerequisites passed without opening a live device connection.
- expected result: PC stream integration can derive its HL2SS config from `prereqs.local.json` while failing fast on missing stream mode input.
- pass or fail: PASS for config construction and prerequisite reporting; BLOCKED for live HoloLens stream startup and real frame capture.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> FAIL, `stream_config_from_prereq_config()` did not exist.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, missing `streams.depth_mode` was not reported by M0 prerequisite checks.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 17 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 129 tests.
  - independent QA review -> FAIL, constructor-level `depth_mode="LONG_THROW"` allowed direct config construction without an explicit mode choice, and invalid `SHORT_THROW` M0 coverage was missing.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py` -> PASS, 17 tests after requiring direct constructor depth mode.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 10 tests after adding invalid depth-mode coverage.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 130 tests.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites and `prereqs.local.json` are still missing.
  - production no-fallback/no-mock audit -> PASS, no matches.
- blockers: Real HoloLens IP/trust/Research Mode config, active Python 3.9.16 conda runtime, Open3D, Unity/UWP toolchain, local prerequisite config, and real outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice constructs configuration only; it does not start live network capture or mark T4 complete.

## Test Pass: Open3D Point-To-Plane ICP Execution Boundary

- task id or phase id: T6 partial / Open3D ICP execution
- tested cases:
  - valid markerless point-to-plane ICP input calls the Open3D registration boundary and returns an `IcpAccepted` / `Registered` record only after ICP quality validation
  - missing Open3D import is reported as a blocking `Open3dIcpError`
  - incomplete Open3D API boundary is rejected before transform emission
  - marker-point evidence, invalid homogeneous matrix evidence, and boolean `max_iteration` are rejected before registration
  - low ICP fitness from Open3D is surfaced as a quality-gate failure
- actual result: Open3D ICP execution boundary tests passed using an explicit Open3D module double. The local live prerequisite command still fails fast because the workstation lacks `python.open3d`.
- expected result: The registration service can call Open3D point-to-plane ICP only with valid markerless evidence and can emit a registered transform only through the existing quality gate.
- pass or fail: PASS for Open3D ICP boundary behavior; BLOCKED for real Open3D runtime execution and HoloLens field validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> FAIL, `RegistrationService/open3d_icp.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 143 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result because live prerequisites and Open3D are still missing.
- independent QA finding and fix:
  - FAIL: `run_point_to_plane_icp()` used truthiness to choose the Open3D boundary, so a falsey explicit boundary could be bypassed and the default real Open3D import attempted instead.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> FAIL, falsey explicit Open3D boundary raised missing real Open3D instead of incomplete boundary evidence.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 4 tests after importing real Open3D only when `open3d_module is None`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_icp_quality.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 143 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Real Open3D package in the planned Python 3.9.16 conda environment, real HoloLens RGB/depth/pose stream, real subject head model asset, and real outdoor point-cloud evidence remain unavailable.
- unresolved issues: This slice proves the Open3D call boundary and quality-gated transform emission path but does not run real Open3D on this workstation or mark T6 complete.

## Test Pass: Markerless Registration Pipeline Boundary

- task id or phase id: T5/T6 partial / PC-side automatic pipeline orchestration
- tested cases:
  - valid markerless RGB ROI, aligned depth point cloud, validated model geometry, OpenCV PnP initial pose, and Open3D ICP boundary produce a `Registered` result
  - the registered transform remains `MODEL` to `W_PC`
  - low-confidence ROI blocks before ICP runs
  - marker-point evidence blocks at initial pose before ICP runs
  - invalid Open3D boundary and low ICP fitness are surfaced as ICP-stage failures
- actual result: Pipeline boundary tests passed using existing module boundaries and an explicit Open3D boundary double. The local workstation still cannot run live Open3D or HoloLens field validation.
- expected result: The PC-side automatic registration path can orchestrate the existing ROI, point-cloud, PnP, ICP, and quality gates without bypassing stage failures or emitting a transform from incomplete evidence.
- pass or fail: PASS for pipeline orchestration behavior; BLOCKED for live HoloLens stream input, real Open3D runtime execution, Unity deployment, and outdoor E2E validation.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py` -> FAIL, `RegistrationService/registration_pipeline.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_observed_head_point_cloud.py apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py apps\hololens2-head-registration\Verification\tests\test_open3d_icp.py` -> PASS, 17 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 147 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - `task-state.json` parse check -> PASS.
  - independent QA pipeline boundary review -> PASS, no changed paths; focused pipeline, related T5/T6, full Verification discovery, production no-fallback/no-mock scan, and live prerequisite fail-fast check all passed with the expected real-prerequisite blockers.
- blockers: Real HoloLens PV/depth/pose frames, real detector files, real subject head model asset, Open3D in the planned conda runtime, Unity/UWP tooling, and real outdoor session evidence remain unavailable.
- unresolved issues: This slice does not decode live HL2SS payloads, run real Open3D on the workstation, send transforms to Unity, or mark T5/T6 complete for real-device acceptance.

## Test Pass: PC Single-Frame Session Runner Boundary

- task id or phase id: T4/T7/T8 partial / PC session runner
- tested cases:
  - runner rejects missing required boundaries before stream start
  - `FieldSession` mode rejects unit-boundary stream/sender/evidence objects before stream start
  - `FieldSession` mode rejects missing frame input and display mapping field-source tokens before stream start
  - one accepted frame polls HL2SS evidence, records depth timing, runs the markerless pipeline, sends a composed Unity display result, writes registration and latency evidence, and stops streams
  - frame conversion failure writes `SESSION_RUN_FAILED`, sends Unity `Fault` without transform, and stops streams
  - ICP quality failure writes `SESSION_RUN_FAILED`, sends Unity `Fault` without transform, does not write registered transform evidence, and stops streams
  - invalid Unity display mapping writes `SESSION_RUN_FAILED`, sends Unity `Fault` without transform, and stops streams
  - stream-stop failure after a registered send writes and sends an additional `Fault`
- actual result: Runner unit-boundary tests and related regression tests passed. The real field-session path remains blocked by the explicit `FieldSession` gate and missing device/tool/data prerequisites.
- expected result: The runner must not fabricate transforms, bypass ROI/PnP/ICP quality gates, or let unit-boundary GREEN stand in for field acceptance.
- pass or fail: PASS for unit-boundary orchestration behavior; BLOCKED for real HoloLens field session.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, `RegistrationService/session_runner.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 5 tests.
  - independent QA first pass -> FAIL, requested BDD/RED/GREEN evidence, field/session separation, Unity failure-state sends, and runner-level ICP failure coverage.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL after adding evidence-mode and failure-send coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 7 tests after evidence-mode and Unity fault-send hardening.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL after adding stronger `FieldSession` field-source token coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 9 tests after module-owned field-source token checks.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_service.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 53 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 197 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - independent QA third review -> PASS for unit-boundary slice; real `FieldSession` and outdoor E2E remain blocked.
- blockers: Real `FieldSession` remains blocked until Unity/UWP, HoloLens IP/trust/Research Mode, Python 3.9.16 conda runtime, Open3D, real head model metadata, real detector files, real HL2SS frame conversion, real display mapping, and outdoor RGB/depth/pose evidence are present.
- unresolved issues: No Unity runtime screenshot, no actual TCP receiver on HoloLens, no live frame decode, and no outdoor field report have been produced.

## Test Pass: FieldSession HL2SS Input And Display Mapping Boundaries

- task id or phase id: T4/T8 partial / live field input boundaries
- tested cases:
  - production frame input builder converts one RGB, one DEPTH, and one POSE `HL2SSFrameRecord` tuple into `MarkerlessRegistrationPipelineInput`
  - pipeline accepts the produced input and emits a registered `MODEL` to `W_PC` result when supplied valid detector, landmark, model, and Open3D boundaries
  - field input builder rejects non-tuple frames, missing roles, duplicate roles, non-`HL2SSFrameRecord` objects, invalid RGB shape or dtype, RGB/depth dimension mismatch, non-2D depth, nonnumeric depth values, invalid RGB/DEPTH pose evidence, and marker-point landmarks
  - display mapping provider requires explicit homogeneous `W_PC` to `W_HL` matrix, POSE frame evidence, Spatial Input unpacking, and valid head pose
  - `FieldSession` runner gate rejects token-bearing non-production frame/display providers
  - runner and field input modules share the same canonical `hl2ss_stream` module identity so real stream frames can enter the production builder/provider
- actual result: Focused field input and runner tests passed after fixing duplicate module identity. Real device execution remains blocked by external prerequisites.
- expected result: FieldSession input boundaries move closer to live HoloLens operation without widening test-double or fallback paths.
- pass or fail: PASS for input/provider boundary behavior; BLOCKED for real field session and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> FAIL, `field_session_inputs.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 5 tests.
  - independent QA first pass -> FAIL, duplicate dynamic `hl2ss_stream.py` loading split `HL2SSFrameRecord` class identity and source tokens.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, production builder rejected frames from `session_runner.hl2ss_stream`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 17 tests after canonical module attachment.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 53 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 205 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - independent QA re-review -> PASS for this input/provider slice; real FieldSession/E2E remains blocked by prerequisites.
- blockers: Real PV/depth payload decoding against downloaded HoloLens calibration, Unity runtime receiver, HoloLens device access, target Python 3.9.16 conda runtime with Open3D, detector files, head model assets, and real outdoor capture are still unavailable.
- unresolved issues: This slice validates the live-frame boundary shape and gating, but does not yet run a real HoloLens frame through calibration-aware decoding or perform outdoor E2E.

## Test Pass: HL2SS PV/Depth Payload Decoder Boundary

- task id or phase id: T4/T8 partial / HL2SS payload decoding boundary
- tested cases:
  - `DECODED` PV/depth mode accepts decoded HL2SS payload objects and does not call raw PV or depth decoders
  - explicit `RAW_PACKED` PV plus `RAW_LONG_THROW` depth uses caller-supplied PV image and depth decoders
  - missing `unpack_pv`, missing `rm_depth_normalize`, missing raw PV image decoder, missing raw Long Throw decoder, and missing raw AHAT decoder fail before registration input
  - `RAW_LONG_THROW` with AHAT mode and `RAW_AHAT` with Long Throw mode fail before registration input
  - invalid decoded PV evidence, non-`float32[2]` focal/principal point evidence, zero focal length, and invalid depth values fail before registration input
  - `HoloLensFrameInputBuilder` uses explicit decoded output for BGR frame, meter-scale depth, intrinsics, and dynamic camera matrix when `payload_decoder` is supplied
- actual result: Focused decoder and FieldSession tests passed after adding explicit decoded/raw mode separation and QA-requested AHAT coverage. Real device execution remains blocked by external prerequisites.
- expected result: HL2SS payload decoding cannot silently re-decode decoded stream objects, cannot treat raw depth bytes as meter depth, and cannot use AHAT/Long Throw decoder paths interchangeably.
- pass or fail: PASS for payload decoder boundary behavior; BLOCKED for live HoloLens field-session and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py` -> FAIL, `RegistrationService/hl2ss_payload_decoder.py` did not exist.
  - RED: explorer subagent review -> FAIL, initial decoder treated raw bytes as the primary path even though current stream config uses decoded payload objects.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 10 tests after decoded/raw mode separation and `float32[2]` calibration validation.
  - RED: independent QA payload-decoder review -> FAIL, tests did not lock `RAW_AHAT` missing-decoder and `RAW_AHAT`/Long Throw mismatch paths.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py` -> PASS, 10 tests after adding AHAT coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 58 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 210 tests.
  - GREEN: production no-fallback/no-mock audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Real HoloLens decoded PV/depth payloads, downloaded device calibration, target conda runtime with Open3D, Unity/UWP runtime, detector files, head model assets, and real outdoor capture remain unavailable.
- unresolved issues: This slice does not run live HoloLens capture, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: HL2SS Local Depth Calibration Evidence Boundary

- task id or phase id: T0/T4/T8 partial / local HL2SS depth calibration evidence
- tested cases:
  - Long Throw calibration requires local `rm_depth_longthrow` files and does not require `alias.bin`
  - AHAT calibration requires local `rm_depth_ahat` files including `alias.bin`
  - calibration loading calls only local `_load_calibration_rm()` after file checks and never calls upstream `get_calibration_rm()`
  - intrinsics are extracted from the HL2SS 4x4 matrix at `[0,0]`, `[1,1]`, `[2,0]`, and `[2,1]`
  - Long Throw uses `calibration.scale`, AHAT uses `calibration.scale / Parameters_RM_DEPTH_AHAT.FACTOR`, and missing AHAT `FACTOR` fails fast
  - payload decoder accepts non-uniform per-pixel scale grids and supplies the exact grid to `rm_depth_normalize()`
  - M0 prerequisite gate requires `calibration.depth_root` and selected-mode calibration files
- actual result: Calibration boundary, payload decoder scale-grid regression, and M0 calibration file gate tests passed. The real calibration directory and live HoloLens payloads remain absent from this workstation.
- expected result: Raw depth decoding cannot proceed without explicit local HL2SS calibration evidence and cannot trigger an upstream download fallback.
- pass or fail: PASS for local calibration boundary behavior; BLOCKED for real HoloLens calibration and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py` -> FAIL, `RegistrationService/hl2ss_calibration.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 23 tests.
  - RED: independent QA calibration-boundary review -> FAIL, requested non-uniform per-pixel scale/depth evidence and AHAT `FACTOR` fail-fast coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hl2ss_calibration.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_payload_decoder.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_hl2ss_stream.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 76 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 216 tests.
  - GREEN: production no-fallback/no-mock/download audit -> PASS, no matches in scoped production paths.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA calibration-boundary re-review -> PASS; no real E2E success claim was found.
- blockers: Real local HoloLens calibration files, live decoded/raw PV/depth payloads, target Python 3.9.16 conda runtime with Open3D, Unity/UWP runtime, detector files, head model assets, and outdoor capture evidence remain unavailable.
- unresolved issues: This slice does not run live HoloLens depth capture, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: Production Markerless Landmark Provider Boundary

- task id or phase id: T5/T6/T8 partial / production markerless landmark evidence
- tested cases:
  - provider emits `MarkerlessLandmarkEvidence` from accepted markerless ROI, OpenCV LBF facemark output, and local head-model landmark correspondences
  - correspondence map requires `unit=m`, `coordinate_frame=MODEL`, unique non-negative indices, and at least six 3D model points
  - failed facemark fit, invalid correspondence metadata, mismatched source, duplicate or collinear model geometry, missing correspondence file, missing config paths, missing ROI detector, bbox-only ROI evidence, and out-of-bounds PV image landmarks fail before PnP
  - provider builder loads explicit DNN/facemark/model-map paths from prerequisite config and does not substitute a default ROI detector
  - M0 requires `landmarks.provider=opencv_lbf_68`, `landmarks.facemark_model_path`, `assets.head_model_landmark_map_path`, valid map JSON, and OpenCV LBF model loadability
- actual result: Focused provider tests, prerequisite tests, related registration tests, full Verification discovery, scoped production audit, QA-requested hardening, and current-environment fail-fast check passed.
- expected result: Production FieldSession can now assemble markerless PnP correspondence evidence from explicit local detector/model-map prerequisites without using synthetic landmarks or ROI-box geometry as success evidence.
- pass or fail: PASS for provider boundary behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, `RegistrationService/markerless_landmark_provider.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 4 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, out-of-bounds PV landmark points were accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, landmark provider prerequisites were not checked by M0.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 5 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 14 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, prerequisite-config provider builder did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 7 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, omitted ROI detector used a default module path.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 9 tests.
  - RED: independent QA markerless landmark provider review -> FAIL, M0 facemark loadability, correspondence source, degenerate geometry, and ROI semantic checks needed hardening.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> FAIL, mismatched correspondence source and bbox-only ROI evidence were accepted.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, M0 did not verify facemark model loadability.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py` -> PASS, 10 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 15 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_markerless_landmark_provider.py apps\hololens2-head-registration\Verification\tests\test_field_session_inputs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_registration_pipeline.py apps\hololens2-head-registration\Verification\tests\test_solve_pnp.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 51 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 228 tests.
  - GREEN: production no-fallback/no-mock/download audit -> PASS, no scoped production-path matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Real OpenCV LBF model, subject head-model landmark map, HoloLens PV/depth data, detector files, target Python 3.9.16 conda runtime with Open3D, Unity/UWP runtime, and outdoor capture evidence remain unavailable.
- unresolved issues: This slice does not run a live facemark detector on a HoloLens PV frame, does not prove real PnP accuracy, and does not satisfy outdoor E2E acceptance.

## Test Pass: FieldSession Runtime Assembly Boundary

- task id or phase id: T4/T8 partial / FieldSession runtime assembly
- tested cases:
  - assembler stops before HL2SS/OpenCV/Unity/session writer boundaries when M0 preflight fails
  - assembler builds the PC service, HL2SS stream session, calibration-backed payload decoder, production markerless landmark provider, frame input builder, display mapping provider, Unity TCP sender, session evidence writer, and stream metrics recorder from explicit prerequisite config
  - assembled runtime components share the same service, stream, FieldSession input, Unity TCP, and evidence module identities as the session runner
  - M0 validates every runtime config field consumed by the assembler, including payload modes, detector parameters, PV distortion, registration quality gates, Unity TCP, display mapping, and session output metadata
  - `session.output_dir` must be an existing directory, not merely an existing path
  - injected boundary loaders, injected probes, injected decoders, or an omitted upstream lock produce `UnitBoundary` evidence and cannot be used as real field acceptance
  - session evidence can preserve an external real recording manifest path while keeping media references inside the session output package
- actual result: Focused assembly/prerequisite/session tests, related registration boundary tests, full Verification discovery, scoped production audit, QA-requested hardening, and current-environment fail-fast check passed.
- expected result: Production FieldSession assembly cannot bypass M0 and cannot build a component graph from missing or unchecked runtime configuration.
- pass or fail: PASS for PC-side assembly boundary behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> FAIL, session evidence writer rejected an external real recording manifest path during assembly.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 6 tests.
  - RED: independent QA FieldSession assembly review -> FAIL, assembly-local class identities, file-valued `session.output_dir`, and injected-boundary `FieldSession` labeling needed hardening.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> FAIL, added tests reproduced injected-boundary field labeling and file-valued session output issues.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, added class-identity assertions showed dynamic reload split the runner service class.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 32 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 19 tests.
  - GREEN: related FieldSession/session/payload/calibration/landmark/Unity/prereq regression -> PASS, 68 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 233 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, real detector/facemark/model-map files, subject head model, and outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not start real streams, run live HoloLens payload decoding, deploy Unity, or generate an outdoor field report.

## Test Pass: FieldSession PC Command Entry

- task id or phase id: T4/T8 partial / PC command entry
- tested cases:
  - command-level function builds components from config and upstream lock paths, then invokes the single-frame runner with `FieldSession` evidence
  - `UnitBoundary` components are rejected before the session runner is called
  - missing prerequisite config produces non-zero JSON error output and no transform result
- actual result: Focused command tests, related assembly/runner/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast command probes passed.
- expected result: Operators have a real PC entry point for one FieldSession frame, and it cannot convert unit-boundary assembly into field execution.
- pass or fail: PASS for command-entry behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `RegistrationService/field_session_app.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 35 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 236 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json` -> expected non-zero fail-fast result with JSON error for missing prerequisites and config.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, and outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run a continuous session, real streams, Unity runtime, or outdoor field report.

## Test Pass: Connected Multi-Frame Session Runner

- task id or phase id: T4/T8 partial / connected session runner
- tested cases:
  - connected frame sequence configures/starts the stream once, polls twice for two frames, stops once, and records per-frame depth timing, registration evidence, latency, Unity send bytes, and sequence IDs
  - invalid `frame_count=0` is rejected before stream start
  - later-frame conversion failure publishes an explicit `Fault` result with no transform and `runner=frame_sequence`
  - later-frame failure followed by stream-stop failure publishes distinct Unity sequence IDs for the frame fault and stop fault
  - `FieldSession` rejects wrapped unit-boundary collaborators before stream start, including injected Open3D boundaries and non-active Spatial Input modules
- actual result: Focused session runner tests, related command/assembly/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast check passed.
- expected result: The PC-side runner now has a continuous-session boundary without restarting streams per frame, while still rejecting non-field evidence before real `FieldSession` execution and emitting explicit faults without transforms.
- pass or fail: PASS for connected-session boundary behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, `run_registration_frame_sequence()` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 14 tests after adding the connected sequence runner.
  - RED: independent QA sequence runner review -> FAIL, wrapped FieldSession collaborator acceptance and duplicate sequence ID on frame-plus-stop failure required fixes.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> FAIL, added tests reproduced the QA findings.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 18 tests after FieldSession collaborator hardening and stop-fault sequence fix.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 41 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 242 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA connected session re-review -> PASS, no blocking findings; the reviewer also ran the focused session-runner suite with bytecode disabled and passed 18 tests.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, and outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: Device Portal Running Process Gate

- task id or phase id: T7/T8 partial / HoloLens Device Portal running-process evidence
- tested cases:
  - deploy config requires an explicit expected process image name
  - package upload, install-state polling, installed package verification, and launch still run in order
  - deploy wrapper queries `/api/resourcemanager/processes` after launch
  - deploy wrapper rejects missing target `ImageName` after launch
  - M0 requires `device_portal.process_image_name`
  - field acceptance preserves `process_image_name`, `process_id`, and `running=true` evidence before PC FieldSession
- actual result: Focused deploy/prereq/workflow tests, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Operators cannot enter PC FieldSession from a launch HTTP 200 alone; the configured Unity app process must be visible in Device Portal process evidence.
- pass or fail: PASS for Device Portal running-process gating; BLOCKED for real HoloLens process verification and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> FAIL, `DevicePortalDeployConfig` did not accept `process_image_name`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py` -> FAIL, `HoloLensDeployConfig` did not accept `process_image_name`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> FAIL, M0 and field acceptance did not require or preserve running-process evidence.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> PASS, 33 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 283 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA Device Portal running-process gate review -> PASS, confirmed fail-fast process evidence, FieldAcceptance evidence preservation, M0 config requirements, production no-fallback/no-mock scan, focused 44-test pass, full 283-test pass, missing-prereq probe exit 2, and payload guards for process-image mismatch, missing process id, and `running=false`.
- blockers: Real Device Portal process verification remains blocked by missing built app package, Device Portal URL/credentials/trusted certificate, physical HoloLens access, and live field prerequisites.
- unresolved issues: This slice does not prove physical HoloLens installation, process visibility, Unity runtime overlay, or outdoor registration.

## Test Pass: Field Media Signature Gate

- task id or phase id: T8 partial / screenshot and recording evidence hardening
- tested cases:
  - `SessionEvidenceWriter` accepts screenshot and recording media only after file existence, extension, and byte-signature checks
  - `SessionEvidenceWriter` rejects `.png` and `.mp4` files with invalid byte signatures
  - `session_report` accepts media references with recognized PNG and MP4 signatures
  - `session_report` rejects invalid screenshot and recording signatures even when session evidence files exist
  - existing field-session command, field-acceptance workflow, and registration-session runner paths remain compatible
- actual result: Focused session evidence/report tests, related command/session/acceptance regression, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Field reports cannot use path-only or text-byte media references as evidence; screenshots and recordings must have recognizable media file signatures before the report can pass.
- pass or fail: PASS for media signature gating; BLOCKED for real HoloLens screenshot/recording capture and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> FAIL, invalid screenshot/recording byte signatures were accepted by `SessionEvidenceWriter`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> FAIL, invalid referenced screenshot/recording byte signatures were accepted by the report builder.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 3 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py` -> PASS, 43 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 284 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA Field Media Signature Gate review -> PASS, confirmed writer/report signature checks, fail-closed validation, focused 10-test pass, and no scoped production fallback/mock/default-pass hits.
- blockers: Real media evidence remains blocked by missing HoloLens runtime session and approved screenshot/recording capture.
- unresolved issues: This slice does not prove live Unity overlay appearance or outdoor registration quality.

## Test Pass: Field Acceptance Report Output Consistency Gate

- task id or phase id: T8 partial / field acceptance report-output evidence
- tested cases:
  - Field acceptance reads the actual `report_output` JSON file after FieldSession returns
  - stale report files with mismatched `registered_transform_count` are rejected
  - matching returned report evidence passes, and later TC-M8-22 hardening rejects additional stale fields
  - existing field-session command, report, evidence, and acceptance workflow regressions remain compatible
- actual result: Focused field-acceptance test, related command/session/report/evidence regression, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Field acceptance cannot return `ok=true` when the report object returned by the command and the report file on disk disagree; current hardening requires exact equality rather than subset matching.
- pass or fail: PASS for report-output consistency gating; BLOCKED for real HoloLens generated outdoor report evidence.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, stale report-output JSON with mismatched `registered_transform_count` was accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 13 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py` -> PASS, 23 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 285 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA Field Acceptance Report Output Consistency Gate review -> PASS for the earlier stale/mismatched report file rejection; later TC-M8-22 removed the former extra-field allowance.
- blockers: Real report-output consistency remains blocked by missing live HoloLens/Unity FieldSession.
- unresolved issues: This slice does not prove live Unity overlay appearance or outdoor registration quality.

## Test Pass: Field Acceptance Requested Media Gate

- task id or phase id: T8 partial / requested media evidence matching
- tested cases:
  - Field acceptance compares requested screenshot paths with returned report media screenshots
  - absolute requested paths can match relative report references by suffix
  - stale screenshot references with different filenames are rejected
  - extra unrequested media references are rejected even when the requested media is present
  - longer stale paths such as `old/session/media/overlay.png` are rejected for requested `media/overlay.png`
  - existing field-session command, report, evidence, and acceptance workflow regressions remain compatible
- actual result: Focused field-acceptance tests, related command/session/report/evidence regression, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Field acceptance cannot return `ok=true` unless every requested media path is represented in the report and every report media reference corresponds to a media path passed into this acceptance run.
- pass or fail: PASS for requested media evidence matching; BLOCKED for real HoloLens screenshot/recording output.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, report media `media/old-overlay.png` was accepted for requested screenshot `media/overlay.png`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 14 tests.
  - RED: independent QA requested media review -> FAIL, found extra stale media refs were accepted when requested media was also present and suffix matching accepted longer stale paths.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, added extra-media regression and `FieldAcceptanceError` was not raised.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 15 tests after bidirectional requested/report media matching.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 16 tests after longer stale-path regression coverage.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 39 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 288 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA Field Acceptance Requested Media Gate re-review -> PASS, confirmed bidirectional requested/report media matching, relative suffix acceptance, extra media rejection, longer stale-path rejection, focused 16-test pass, read-only probes, and no scoped fallback/mock/default-success violation.
- blockers: Real requested-media matching remains blocked by missing live HoloLens/Unity FieldSession media output.
- unresolved issues: This slice does not prove live Unity overlay appearance or outdoor registration quality.

## Test Pass: Field Acceptance Report Quality Schema Gate

- task id or phase id: T8 partial / field report quality schema
- tested cases:
  - session reports export latency average/max, failure event count/codes, quality summary, error summary, and media evidence
  - session reports include max transform age and min consecutive pass frames in quality evidence
  - field acceptance rejects missing quality/error report evidence
  - field acceptance rejects ICP fitness below `SharedContracts.DEFAULT_THRESHOLDS`
  - field acceptance rejects latency record counts that do not match completed frame count
  - field acceptance rejects failure-code count mismatches
  - existing field-session command, report, evidence, and acceptance workflow regressions remain compatible
- actual result: Focused report and acceptance tests, related command/session/report/evidence regression, task-artifact tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Field acceptance cannot return `ok=true` for a skeletal report or a report missing the V1 quality/error/latency/failure evidence needed to prove outdoor registration quality.
- pass or fail: PASS for report quality schema gating; BLOCKED for real HoloLens-generated report evidence.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> FAIL, report quality summary did not export `max_transform_age_ms`.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, skeletal report evidence without quality/errors/full latency was accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 20 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 43 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 292 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA Field Acceptance Report Quality Schema Gate review -> PASS, confirmed V1 report field export, `SharedContracts.DEFAULT_THRESHOLDS` enforcement, latency/frame-count consistency, missing-evidence and threshold probes, focused 27-test pass, SharedContracts 24-test pass, and no scoped fallback/default-success issue.
- blockers: Real report quality schema acceptance remains blocked by missing live HoloLens/Unity FieldSession evidence.
- unresolved issues: This slice does not prove live outdoor registration accuracy or Unity overlay appearance.

## Test Pass: Field Acceptance Registered Count Gate

- task id or phase id: T8 partial / registered transform count evidence
- tested cases:
  - field acceptance rejects reports where `registered_transform_count` is below the consecutive-pass threshold
  - field acceptance rejects reports where `registered_transform_count` exceeds `completed_frame_count`
  - successful field acceptance fixture reports three registered transforms for three completed frames
  - existing field-session command, report, evidence, and acceptance workflow regressions remain compatible
- actual result: Focused field acceptance tests, related command/session/report/evidence regression, task-artifact tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Field acceptance cannot return `ok=true` unless the report proves enough registered transforms for the V1 consecutive-pass gate and does not report more registered transforms than completed frames.
- pass or fail: PASS for registered transform count gating; BLOCKED for real HoloLens-generated transform logs.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, reports with two registered transforms for a three-frame run and reports with four registered transforms for a three-frame run were accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 22 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_session_report.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 45 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 294 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA Field Acceptance Registered Count Gate review -> PASS, confirmed count upper/lower bounds, positive three-frame fixture, focused 3-test pass, focused 22-test pass, and no scoped fallback/mock/default-success production violation.
- blockers: Real registered transform count acceptance remains blocked by missing live HoloLens/Unity FieldSession transform logs.
- unresolved issues: This slice does not prove live outdoor registration accuracy or Unity overlay appearance.

## Test Pass: Field Acceptance Frame Results Evidence Gate

- task id or phase id: T8 partial / per-frame FieldSession evidence
- tested cases:
  - field acceptance rejects missing `frame_results`
  - field acceptance rejects wrong status, wrong evidence mode, mismatched start sequence, and frame count mismatches
  - field acceptance rejects non-contiguous frame sequence IDs
  - field acceptance rejects non-positive per-frame Unity byte counts
  - field acceptance rejects top-level `unity_bytes_sent` mismatches against per-frame totals
  - field acceptance rejects top-level `latency_ms` mismatches against max per-frame latency
  - successful field acceptance fixture uses requested `sequence_id` and three contiguous frame results
  - existing field-session command, report, evidence, and acceptance workflow regressions remain compatible
- actual result: Focused field acceptance tests, command-entry tests, related command/session/report/evidence regression, task-artifact tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Field acceptance cannot return `ok=true` unless FieldSession evidence proves every completed frame was sent to Unity with contiguous sequence IDs, positive send bytes, and latency evidence matching the returned summary.
- pass or fail: PASS for per-frame FieldSession evidence gating; BLOCKED for real HoloLens/Unity per-frame sends.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, missing `frame_results`, non-contiguous sequence IDs, and mismatched top-level Unity bytes were accepted.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 25 tests.
  - RED: independent QA frame-results evidence review -> FAIL, production rejected all requested invalid paths but saved regression tests were missing wrong status, wrong evidence mode, start sequence mismatch, frame count mismatch, non-positive per-frame Unity bytes, and top-level latency mismatch.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 31 tests after adding all missing saved regression tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 13 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 54 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 303 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA Field Acceptance Frame Results Evidence Gate re-review -> PASS, confirmed saved coverage for every requested rejection path, focused 31-test pass, and no scoped fallback/mock/default-success production path.
- blockers: Real per-frame acceptance remains blocked by missing live HoloLens/Unity FieldSession sends.
- unresolved issues: This slice does not prove live outdoor registration accuracy or Unity overlay appearance.

## Test Pass: HoloLens Device Portal Deploy Gate

- task id or phase id: T7/T8 partial / HoloLens Device Portal install-start evidence
- tested cases:
  - deploy config requires explicit Device Portal URL, credentials, package path, expected package family, and app ID
  - package upload runs before install-state polling
  - install state must reach HTTP 200 before package list lookup
  - installed package list must contain the expected PackageFamilyName and PackageFullName
  - launch through `/api/taskmanager/app` must complete before FieldSession starts
  - field acceptance workflow rejects missing deploy evidence before PC FieldSession
- actual result: Focused deploy and field acceptance tests, related Unity package/build/acceptance/task-artifact tests, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Operators cannot enter PC FieldSession unless the packaged Unity app has been uploaded, installed, verified, and launched on HoloLens through Device Portal evidence.
- pass or fail: PASS for Device Portal deploy/start gating; BLOCKED for real HoloLens installation, launch, and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> FAIL, `deploy_hololens_app.py` did not exist.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance had no device deploy evidence fields or deploy step.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 5 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py` -> PASS, 4 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 10 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 32 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 278 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - RED: independent QA HoloLens Device Portal deploy gate review -> FAIL, install-state HTTP 200 with `Success=false` could still proceed to package query and app launch.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> FAIL, added regression reproduced failed install-state continuation.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_deploy_entry.py` -> PASS, 6 tests after rejecting failed install-state bodies before package query.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_hololens_device_deploy.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 14 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 279 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
- blockers: Real Device Portal deployment remains blocked by missing Unity-generated app package, Device Portal URL/credentials/trusted certificate, HoloLens device access, and live field prerequisites.
- unresolved issues: This slice does not prove installation or launch on physical HoloLens 2 hardware.

## Test Pass: Device Portal Prerequisite Config Gate

- task id or phase id: T0/T7/T8 partial / Device Portal local prerequisite evidence
- tested cases:
  - M0 requires Device Portal URL, username, password environment variable name, expected package family, app ID, and install poll count
  - M0 rejects invalid Device Portal URL shape, empty username, empty package/app identity, non-positive poll count, and absent password environment variable
  - `prereqs.example.json` records only the password environment variable name, not the password value
  - field acceptance can read Device Portal deploy settings from `prereqs.local.json`
  - CLI values that conflict with `prereqs.local.json` fail before deployment
- actual result: Focused prerequisite/workflow tests, field-session assembly regression, related deploy/acceptance/task-artifact tests, current-environment fail-fast probe, and scoped production audit passed.
- expected result: Device Portal deployment inputs are part of the explicit local field prerequisites and cannot be omitted or silently replaced when running field acceptance.
- pass or fail: PASS for local prerequisite/config-driven deploy gating; BLOCKED for real Device Portal install/start and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> FAIL, Device Portal config/password env evidence was not enforced by M0.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance did not read deploy settings from `prereqs.local.json`.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 17 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 12 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py` -> PASS, 21 tests.
  - GREEN: related prereq/acceptance/deploy/task-artifact tests -> PASS, 42 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA Device Portal prerequisite config gate review -> PASS, no blocking findings.
- blockers: Real Device Portal deployment remains blocked by missing Unity-generated app package, Device Portal credentials/trusted certificate, HoloLens device access, and live field prerequisites.
- unresolved issues: This slice does not prove physical HoloLens installation, launch, or outdoor registration.

## Test Pass: Unity UWP Build Artifact Gate

- task id or phase id: T7/T8 partial / Unity UWP build artifacts
- tested cases:
  - Unity build wrapper rejects a zero process return code when the generated UWP output lacks a `.sln`
  - Unity build wrapper returns explicit `build_output_path`, `solution_path`, `appx_manifest_path`, and `log_path` evidence when artifacts exist
  - field acceptance workflow rejects missing Unity build evidence before PC FieldSession
  - field acceptance workflow includes Unity build solution evidence in its output
- actual result: Focused Unity build and field acceptance tests, related Unity/acceptance/task-artifact tests, full Verification discovery, and scoped production audit passed.
- expected result: Operators cannot enter PC FieldSession from a Unity batchmode return code alone; generated UWP project artifacts are required.
- pass or fail: PASS for build artifact gating; BLOCKED for real Unity batchmode build, MSBuild packaging, HoloLens deployment, and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> FAIL, `run_build()` could not accept a process runner and did not verify generated UWP artifacts.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py` -> PASS, 9 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, acceptance workflow ignored build evidence and continued to FieldSession after an empty builder return.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_scene_prepare.py apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 31 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 263 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA Unity UWP build artifact gate review -> PASS, no blocking findings.
  - GREEN: QA-suggested manifest-only regression -> PASS, `.sln` without `Package.appxmanifest` is now a formal unit-test case.
- blockers: Unity Editor with UWP/HoloLens Build Support, Visual Studio UWP/MSBuild tooling, HoloLens deployment access, and real outdoor session prerequisites remain unavailable.
- unresolved issues: This slice does not package the generated UWP project into an app package or deploy/start it on HoloLens.

## Test Pass: UWP App Package Gate

- task id or phase id: T7/T8 partial / UWP app package evidence
- tested cases:
  - package command requires explicit MSBuild, solution, `Package.appxmanifest`, package output parent, and log parent
  - package command targets Release ARM64 sideload app bundle generation
  - zero MSBuild return code without a primary app package artifact fails
  - generated package evidence returns solution, manifest, package output, package path, and log path
  - field acceptance workflow rejects missing package evidence before PC FieldSession
- actual result: Focused package and field acceptance tests, related Unity package/build/acceptance/task-artifact tests, full Verification discovery, scoped production audit, and current-environment fail-fast probe passed.
- expected result: Operators cannot enter PC FieldSession unless the Unity-generated UWP project has been packaged into one primary app package artifact.
- pass or fail: PASS for package artifact gating; BLOCKED for real MSBuild package generation, HoloLens install/start, and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py` -> FAIL, `package_unity_uwp.py` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py` -> PASS, 4 tests.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, field acceptance had no MSBuild/package evidence fields or package step.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_package_entry.py apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 26 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 268 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result at prerequisite gate.
  - GREEN: independent QA UWP app package gate review -> PASS, no blocking findings.
- blockers: Real MSBuild package generation remains blocked by missing Unity-generated UWP project, Visual Studio UWP/MSBuild tooling, and HoloLens deployment access.
- unresolved issues: This slice does not install, launch, or verify the Unity app on HoloLens.

## Test Pass: Field Acceptance Workflow Entry

- task id or phase id: T7/T8 partial / field acceptance workflow
- tested cases:
  - prerequisite gate failure stops before Unity preparation, Unity build, and PC FieldSession
  - workflow prepares UnityClient, runs Unity build wrapper, runs connected FieldSession, and requires report evidence
  - report output without `finish_at` fails before prerequisite checking
  - Unity preparation failure stops before build and FieldSession
  - CLI emits non-zero JSON error output when real prerequisites are missing
- actual result: Focused workflow tests, related acceptance/command/Unity/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Operators have one strict acceptance command that cannot claim a field run until M0 prerequisites, UnityClient preparation, Unity UWP build, PC FieldSession, report export, and media evidence all pass.
- pass or fail: PASS for command orchestration behavior; BLOCKED for live HoloLens/Unity/Open3D outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, `run_field_acceptance.py` did not exist.
  - RED: independent QA field acceptance workflow review -> FAIL, `run_field_acceptance.py` accepted a missing report file and empty report media before returning success.
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> FAIL, added tests reproduced acceptance of absent report file and empty report media.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py` -> PASS, 7 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_acceptance_workflow.py apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_prepare_unity_client.py apps\hololens2-head-registration\Verification\tests\test_unity_build_entry.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py apps\hololens2-head-registration\Verification\tests\test_task_artifacts.py` -> PASS, 51 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 259 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - GREEN: independent QA field acceptance workflow re-review -> PASS, confirmed M0 gate order, Unity prepare-stop behavior, report output path/file checks, non-empty media checks, no static transform/default pass, and BDD/RED/GREEN evidence.
  - `python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor missing-Unity.exe --config missing-prereqs.local.json --lock missing-upstream.lock.json --finish-at 2026-06-01T12:00:00+08:00 --report-output reports\field-report.json --screenshot media\overlay.png` -> expected non-zero fail-fast result with JSON error for missing prerequisites and config.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, outdoor RGB/depth/pose evidence, and real screenshot/recording media remain unavailable.
- unresolved issues: This slice does not run Unity batchmode, deploy to HoloLens, capture live HoloLens frames, or complete the real outdoor no-marker acceptance session.

## Test Pass: FieldSession Command Report Export

- task id or phase id: T4/T8 partial / command-level report export
- tested cases:
  - `run_field_session_from_config(frame_count=2, finish_at=..., report_output_path=...)` finishes the session evidence and calls `write_session_report_file()` with the returned session manifest and explicit output path
  - report output without `finish_at` fails before component assembly
  - CLI `--finish-at ... --report-output ...` emits `session_manifest`, `report_output`, and report summary in JSON
  - existing one-frame and multi-frame command paths remain covered
  - missing prerequisite config still returns non-zero JSON error output without transform or report evidence
- actual result: Focused command tests, related report/assembly/runner/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Operators can now end a command-driven FieldSession and export the formal report from the same command path, while missing prerequisites or missing session end evidence fail before a report success can be claimed.
- pass or fail: PASS for command-level report-export behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `session_report`, `finish_at`, `report_output_path`, and CLI report options did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 9 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 53 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 248 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2 --finish-at 2026-06-01T11:15:00+08:00 --report-output report.json` -> expected non-zero fail-fast result with JSON error for missing prerequisites and config.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, outdoor RGB/depth/pose evidence, and real session media remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: FieldSession Command Media Evidence

- task id or phase id: T4/T8 partial / command-level media evidence
- tested cases:
  - direct API attaches screenshot and recording references before `finish()` and report export
  - media paths without `finish_at` fail before component assembly
  - runner failure with `finish_at` set does not attach media and does not call `finish()`
  - CLI `--screenshot` and `--recording` attach media before report export
  - missing prerequisite config with media/report arguments still returns non-zero JSON error output without transform or report evidence
- actual result: Focused command tests, related report/evidence/assembly/runner/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Operators can explicitly attach screenshot and recording evidence for a command-driven FieldSession report, while failures cannot create partial finalization or default report success.
- pass or fail: PASS for command-level media-evidence behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `screenshot_paths`, `recording_paths`, CLI `--screenshot`, and CLI `--recording` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 13 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_session_report.py apps\hololens2-head-registration\Verification\tests\test_session_evidence.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 60 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 252 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2 --finish-at 2026-06-01T11:15:00+08:00 --report-output report.json --screenshot overlay.png --recording session.mp4` -> expected non-zero fail-fast result with JSON error for missing prerequisites and config.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA command media evidence review -> PASS, no blocking findings; the reviewer also ran the focused command-entry suite with pytest/no-cache and passed 13 tests.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, outdoor RGB/depth/pose evidence, and real screenshot/recording media remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.

## Test Pass: Multi-Frame FieldSession Command Entry

- task id or phase id: T4/T8 partial / multi-frame PC command entry
- tested cases:
  - `run_field_session_from_config(frame_count=2)` builds a real `FieldSession` component graph and invokes `run_registration_frame_sequence()` with the requested start sequence ID and frame count
  - `run_field_session_from_config(frame_count=0)` fails before component assembly
  - CLI `--frame-count 2` emits JSON with `FrameSequenceSent`, completed frame count, and per-frame sequence evidence
  - existing one-frame command path still invokes the single-frame runner and rejects `UnitBoundary` component graphs before runner invocation
  - missing prerequisite config still returns non-zero JSON error output without transform evidence
- actual result: Focused command tests, related command/assembly/runner/prereq tests, full Verification discovery, scoped production audit, and current-environment fail-fast probes passed.
- expected result: Operators now have a command-level path for connected multi-frame FieldSession runs, not only an internal sequence runner API, while all real-prerequisite and FieldSession evidence gates remain enforced.
- pass or fail: PASS for command-entry behavior; BLOCKED for live HoloLens FieldSession and outdoor E2E.
- evidence:
  - RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> FAIL, `run_field_session_from_config()` and CLI `--frame-count` did not exist.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py` -> PASS, 6 tests.
  - GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_field_session_app.py apps\hololens2-head-registration\Verification\tests\test_field_session_assembly.py apps\hololens2-head-registration\Verification\tests\test_registration_session_runner.py apps\hololens2-head-registration\Verification\tests\test_check_prereqs.py` -> PASS, 44 tests.
  - GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 245 tests.
  - GREEN: scoped production no-fallback/no-mock/download audit -> PASS, no matches.
  - `python apps\hololens2-head-registration\RegistrationService\field_session_app.py --config does-not-exist.json --frame-count 2` -> expected non-zero fail-fast result with JSON error for missing prerequisites and config.
  - `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected non-zero fail-fast result; missing Unity, Visual Studio UWP/MSBuild, CMake, Conda, Python 3.9.16 active conda runtime, Open3D, and `prereqs.local.json`.
  - GREEN: independent QA multi-frame command review -> PASS, no blocking findings; the reviewer also ran the focused command-entry suite with bytecode disabled and passed 6 tests.
- blockers: Unity/UWP tooling, HoloLens device config, target Python 3.9.16 conda runtime, Open3D, local config, local calibration files, detector/facemark/model-map files, subject head model, and outdoor RGB/depth/pose evidence remain unavailable.
- unresolved issues: This slice does not run live HoloLens streams, Unity runtime display, or outdoor E2E acceptance.
