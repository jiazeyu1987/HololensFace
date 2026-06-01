# Test Plan

## Task-Level Validation

### test_case_id: TC-M0-01
mapped_task_ids: T0
mapped_acceptance_ids: AC-01
environment or setup: Current workstation.
steps: Run `python apps/hololens2-head-registration/Verification/check_prereqs.py --json`.
expected_result: Command exits non-zero and lists missing prerequisites.
evidence: JSON output and execution log entry.

### test_case_id: TC-M0-02
mapped_task_ids: T0
mapped_acceptance_ids: AC-01
environment or setup: Python standard library unit tests.
steps: Run `python -m unittest discover -s apps/hololens2-head-registration/Verification/tests -p "test_*.py"`.
expected_result: Unit tests pass for config validation, failure reporting, and no empty success values.
evidence: Test command output.

### test_case_id: TC-M0-03
mapped_task_ids: T0, T4, T8
mapped_acceptance_ids: AC-01, AC-03, AC-12, AC-16
environment or setup: Local `HL2SS-Depth-Registration` fork and local HoloLens calibration directory.
steps: Validate `calibration.depth_root` in `prereqs.local.json`, then load Long Throw or AHAT calibration evidence from the locked fork directory layout.
expected_result: Missing `calibration.depth_root`, missing selected-mode calibration files, malformed intrinsics/extrinsics/scale, missing AHAT `FACTOR`, or any attempted upstream download path fails before frame decoding or registration input is created.
evidence: `test_check_prereqs.py`, `test_hl2ss_calibration.py`, and execution-log RED/GREEN entries.

### test_case_id: TC-M0-04
mapped_task_ids: T0, T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Local `prereqs.local.json` and Device Portal password environment variable.
steps: Validate `device_portal.url`, `username`, `password_env`, `package_family_name`, `app_id`, and `install_poll_count`, then run field acceptance without Device Portal CLI arguments.
expected_result: M0 fails when Device Portal config or the named password environment variable is missing; field acceptance reads deploy settings from `prereqs.local.json`, rejects CLI/config conflicts, and still starts PC FieldSession only after deployment evidence.
evidence: `test_check_prereqs.py`, `test_field_acceptance_workflow.py`, `test_field_session_assembly.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M1-01
mapped_task_ids: T3
mapped_acceptance_ids: AC-07, AC-08, AC-10
environment or setup: Contract test runner after SharedContracts exists.
steps: Validate accepted and rejected contract examples.
expected_result: Missing quality metrics, unknown coordinate frames, and success without transform fail.
evidence: Contract test report.

### test_case_id: TC-M2-01
mapped_task_ids: T4
mapped_acceptance_ids: AC-03
environment or setup: HoloLens 2 Developer Mode and Research Mode enabled.
steps: Start PC service and subscribe to RGB/depth/pose.
expected_result: Real frames arrive with timestamps, frame rate, latency, and drop statistics.
evidence: Stream metrics log.

### test_case_id: TC-M3-01
mapped_task_ids: T5
mapped_acceptance_ids: AC-04
environment or setup: Real outdoor RGB/depth recording.
steps: Run ROI detector on recording.
expected_result: Valid cases output ROI and confidence; low-confidence cases block ICP.
evidence: ROI report and failure-state log.

### test_case_id: TC-M4-01
mapped_task_ids: T5
mapped_acceptance_ids: AC-05
environment or setup: Real depth ROI.
steps: Convert ROI depth to Open3D point cloud.
expected_result: Point cloud uses meter units and reports point count, bounds, and filters.
evidence: Point-cloud metrics report.

### test_case_id: TC-M5-01
mapped_task_ids: T6
mapped_acceptance_ids: AC-06
environment or setup: Real landmarks or explicit manual coarse alignment record.
steps: Compute initial pose.
expected_result: Pose with reprojection error <= 8 px or explicit failure.
evidence: Initial pose report.

### test_case_id: TC-M5-02
mapped_task_ids: T5, T6
mapped_acceptance_ids: AC-04, AC-06, AC-12, AC-16
environment or setup: Python unit tests with explicit OpenCV DNN ROI detector, OpenCV LBF facemark boundary, local head-model landmark map, and production `FieldSession` landmark evidence contract.
steps: Load the landmark provider from prerequisite config paths, run markerless ROI detection, run facemark fitting, pair PV 2D landmarks with `MODEL` meter-scale 3D correspondence points, and pass the evidence to the existing FieldSession builder / PnP path.
expected_result: Provider emits `MarkerlessLandmarkEvidence` only from explicit markerless detector/facemark/map evidence; missing files, unloadable LBF model, invalid or mismatched correspondence metadata, duplicate/collinear model geometry, bbox-only ROI evidence, failed facemark fit, out-of-bounds image points, unknown provider, or missing ROI detector fail before PnP.
evidence: `test_markerless_landmark_provider.py`, `test_check_prereqs.py`, and execution-log RED/GREEN entries.

### test_case_id: TC-M6-01
mapped_task_ids: T6
mapped_acceptance_ids: AC-07, AC-08
environment or setup: Real head point cloud and model point cloud.
steps: Run ICP and quality gate.
expected_result: Passing transform only if fitness >= 0.45, RMSE <= 0.02 m, age <= 300 ms, and 3 consecutive frames pass.
evidence: ICP report and transform log.

### test_case_id: TC-M6-02
mapped_task_ids: T5, T6
mapped_acceptance_ids: AC-04, AC-05, AC-06, AC-07, AC-08, AC-10, AC-16
environment or setup: Python unit tests with explicit detector, model, PnP, and Open3D boundaries; real-device acceptance still requires HoloLens prerequisites.
steps: Run the markerless registration pipeline boundary from RGB/depth evidence through ROI, observed point cloud, model point cloud, PnP initial pose, Open3D ICP, and quality gate.
expected_result: The pipeline emits a registered `MODEL` to `W_PC` transform only when every stage passes; low ROI confidence, marker evidence, invalid Open3D boundaries, and ICP quality failures block transform emission.
evidence: `test_registration_pipeline.py` output and execution-log RED/GREEN entries.

### test_case_id: TC-M7-01
mapped_task_ids: T7
mapped_acceptance_ids: AC-09, AC-10
environment or setup: Unity PlayMode and HoloLens build environment.
steps: Send valid, stale, and low-quality transform messages.
expected_result: Valid transform updates model; invalid messages show failure state.
evidence: PlayMode output and HoloLens screenshot or recording.

### test_case_id: TC-M8-01
mapped_task_ids: T4, T7, T8
mapped_acceptance_ids: AC-03, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python unit tests with explicit HL2SS, Unity, and session evidence boundaries.
steps: Run the single-frame session runner with a real-or-realistic frame tuple boundary, pipeline boundary, Unity display adapter, Unity sender, and session evidence writer.
expected_result: The runner polls frame evidence, writes depth timing, passes markerless pipeline output through the existing quality gates, sends a Unity display result on `UnitBoundary`, sends explicit Unity `Fault` results on failure, and rejects `FieldSession` mode unless real boundaries and module-owned field-source tokens are supplied.
evidence: `test_registration_session_runner.py` output and execution-log RED/GREEN entries.

### test_case_id: TC-M8-02
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-03, AC-04, AC-05, AC-06, AC-07, AC-08, AC-09, AC-10, AC-12, AC-16
environment or setup: Python unit tests with production `HoloLensFrameInputBuilder`, `HoloLensDisplayMappingProvider`, and canonical `HL2SSFrameRecord` evidence.
steps: Build markerless registration pipeline input from polled HL2SS RGB/depth/pose records and request the display mapping from Spatial Input evidence.
expected_result: Builder accepts only one RGB, one DEPTH, and one POSE `HL2SSFrameRecord`, rejects invalid payloads/poses/marker evidence, and the display provider requires explicit `W_PC` to `W_HL` mapping plus valid Spatial Input head pose.
evidence: `test_field_session_inputs.py` and `test_registration_session_runner.py` output plus execution-log RED/GREEN entries.

### test_case_id: TC-M8-03
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-03, AC-04, AC-05, AC-06, AC-07, AC-08, AC-12, AC-16
environment or setup: Python unit tests with explicit HL2SS decoded PV/depth payload evidence and explicit raw decoder boundaries.
steps: Decode HL2SS PV/depth frame payloads into BGR image, dynamic camera matrix, aligned depth intrinsics, and meter-scale depth; then feed the decoded output into `HoloLensFrameInputBuilder`.
expected_result: `DECODED` mode accepts decoded HL2SS payload objects without re-running raw decoders; raw PV/depth modes require explicit decoders and matching AHAT/Long Throw mode; invalid PV image evidence, non-`float32[2]` intrinsics, missing decoders, depth-mode mismatch, or invalid depth values fail before registration input is created.
evidence: `test_hl2ss_payload_decoder.py` output plus execution-log RED/GREEN entries.

### test_case_id: TC-M8-04
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-03, AC-05, AC-12, AC-16
environment or setup: Python unit tests with the locked local `HL2SS-Depth-Registration` calibration loader boundary.
steps: Resolve selected depth mode to `rm_depth_longthrow` or `rm_depth_ahat`, require all local calibration files, call only `_load_calibration_rm()`, compute per-pixel depth normalization scale, and pass that exact scale evidence into raw depth normalization.
expected_result: Calibration evidence is accepted only from local files; Long Throw uses `calibration.scale`, AHAT uses `calibration.scale / Parameters_RM_DEPTH_AHAT.FACTOR`; per-pixel scale grids are preserved by the payload decoder; upstream `get_calibration_rm()` download behavior is never used.
evidence: `test_hl2ss_calibration.py`, `test_hl2ss_payload_decoder.py`, independent QA re-review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-05
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-03, AC-04, AC-05, AC-06, AC-07, AC-08, AC-09, AC-10, AC-12, AC-16
environment or setup: Python unit tests with explicit prerequisite config and injected real-boundary loaders; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites.
steps: Run the FieldSession runtime assembler from `prereqs.local.json` after M0, then verify it builds the PC service, HL2SS stream session, local calibration payload decoder, production markerless landmark provider, frame input builder, display mapping provider, Unity TCP sender, session evidence writer, and depth metrics recorder.
expected_result: Assembly stops before touching HL2SS/OpenCV/Unity/session boundaries when M0 fails; when M0 passes, every runtime setting used by assembly is explicit and checked by M0, including payload modes, detector parameters, PV distortion, quality gates, Unity TCP config, display mapping, session output directory, local calibration, detector/facemark/model-map paths, head model metadata, and real recording manifest. Unit tests that inject boundary loaders or omit the upstream lock report `UnitBoundary` and cannot be used as real field acceptance.
evidence: `test_field_session_assembly.py`, `test_check_prereqs.py`, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-06
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-03, AC-07, AC-08, AC-09, AC-10, AC-12, AC-16
environment or setup: Python command entry tests; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites.
steps: Run the PC FieldSession command entry against explicit local config and upstream lock paths, then verify it assembles components, rejects `UnitBoundary` evidence before the runner, calls the single-frame session runner only for `FieldSession`, and emits JSON error output with a non-zero exit code when prerequisites are missing.
expected_result: The command cannot run from injected or unlocked unit boundaries, cannot return a transform on missing prerequisites, and cannot claim field execution unless the assembled component graph is marked `FieldSession`.
evidence: `test_field_session_app.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-07
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-03, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python unit tests with explicit stream/session/Unity evidence boundaries; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites.
steps: Run the connected frame-sequence session runner for more than one frame and inject a later-frame conversion failure.
expected_result: The runner configures and starts the stream once, polls once per frame, writes depth timing, registration, latency, and Unity send evidence per completed frame, uses increasing Unity sequence IDs, stops once, rejects invalid frame counts before stream start, and sends an explicit `Fault` with no transform when a later frame fails.
evidence: `test_registration_session_runner.py`, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-08
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-03, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python command entry tests; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites.
steps: Run the PC FieldSession command entry with `--frame-count` greater than 1 and a starting `--sequence-id`.
expected_result: The command validates `frame_count` before component assembly, calls `run_registration_frame_sequence()` only for real `FieldSession` component graphs, preserves the single-frame command path when `frame_count=1`, emits per-frame sequence/latency/send evidence in JSON, and returns a non-zero JSON error without transform data when prerequisites are missing.
evidence: `test_field_session_app.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-09
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-03, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python command entry tests with `SessionEvidenceWriter.finish()` and `Verification/session_report.py`; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites and real media evidence.
steps: Run the PC FieldSession command entry with `--frame-count`, `--finish-at`, and `--report-output`.
expected_result: The command requires `finish_at` before report export, refuses report export before component assembly when `finish_at` is missing, finalizes the session manifest only after the runner succeeds, calls `write_session_report_file()` with the finished manifest and explicit report output path, emits `session_manifest`, `report_output`, and report summary in JSON, and still returns non-zero JSON errors without transform data when prerequisites are missing.
evidence: `test_field_session_app.py`, `test_session_report.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-10
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python command entry tests with explicit screenshot and recording references; real-device acceptance still requires actual HoloLens screenshots/recordings.
steps: Run the PC FieldSession command entry with `--screenshot` and `--recording` plus `--finish-at`.
expected_result: Media evidence is rejected before component assembly when `finish_at` is missing; after a successful runner result the command attaches screenshot and recording references before `SessionEvidenceWriter.finish()`; if the runner fails, no media reference or finish call is made.
evidence: `test_field_session_app.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-11
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-02, AC-03, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python workflow tests with injected acceptance boundaries; real-device acceptance still requires HoloLens/Unity/Open3D prerequisites and real media evidence.
steps: Run `Verification/run_field_acceptance.py` with a Unity editor path, explicit prerequisite config, upstream lock, finish timestamp, report output, media evidence, frame count, and sequence id.
expected_result: The workflow requires a passing prerequisite gate before Unity preparation, prepares the UnityClient with the validated head model from `prereqs.local.json`, runs the Unity UWP build, runs the PC FieldSession, requires a finished field report with registered transform evidence and media references, and stops before later steps when prerequisites or Unity preparation fail.
evidence: `test_field_acceptance_workflow.py`, related command/Unity/prereq regression, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-12
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python Unity build wrapper tests and field acceptance workflow tests; real Unity batchmode execution still requires Unity/UWP tooling.
steps: Run the Unity UWP build wrapper, then pass the build evidence into `run_field_acceptance.py`.
expected_result: A zero Unity process exit code is insufficient by itself; the build wrapper and acceptance workflow require the generated UWP output directory to contain a `.sln` file and `Package.appxmanifest` before PC FieldSession can start.
evidence: `test_unity_build_entry.py`, `test_field_acceptance_workflow.py`, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-13
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python MSBuild package wrapper tests and field acceptance workflow tests; real package generation still requires Visual Studio UWP/MSBuild tooling.
steps: Run `Verification/package_unity_uwp.py` against the Unity-generated `.sln` and `Package.appxmanifest`, then pass its package evidence into `run_field_acceptance.py`.
expected_result: A zero MSBuild process exit code is insufficient by itself; the package wrapper and acceptance workflow require an explicit primary `.appx/.appxbundle/.msix/.msixbundle` app package artifact before PC FieldSession can start.
evidence: `test_unity_package_entry.py`, `test_field_acceptance_workflow.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-14
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python Device Portal deploy wrapper tests and field acceptance workflow tests; real deployment still requires HoloLens Device Portal credentials, trusted certificate, and device access.
steps: Run `Verification/deploy_hololens_app.py` against the generated app package, poll Device Portal install state, verify the expected installed package, launch the UWP app, and pass deploy evidence into `run_field_acceptance.py`.
expected_result: Package upload, completed install-state polling, installed PackageFamilyName/PackageFullName evidence, and launch evidence are required before PC FieldSession can start.
evidence: `test_hololens_deploy_entry.py`, `test_hololens_device_deploy.py`, `test_field_acceptance_workflow.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-15
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python Device Portal deploy wrapper, prerequisite config, and field acceptance workflow tests; real running-process evidence still requires a deployed HoloLens app and Device Portal access.
steps: Configure `device_portal.process_image_name`, deploy and launch the app through Device Portal, then query `/api/resourcemanager/processes` before starting PC FieldSession.
expected_result: Deployment evidence is accepted only when the process list contains the configured `ImageName` and a positive `ProcessId`; missing process evidence, mismatched process names, missing config, or missing `running=true` evidence stops the workflow before PC FieldSession.
evidence: `test_hololens_deploy_entry.py`, `test_hololens_device_deploy.py`, `test_check_prereqs.py`, `test_field_acceptance_workflow.py`, `test_field_session_assembly.py`, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-16
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python session evidence writer and session report tests with screenshot and recording files; real field acceptance still requires actual HoloLens screenshot/recording evidence.
steps: Attach screenshot and recording media to `SessionEvidenceWriter`, finish the session, and rebuild the report from `session.json`; also mutate referenced media files to invalid byte signatures.
expected_result: Screenshot and recording references are accepted only when the referenced files have supported extensions and recognizable PNG/JPEG or MP4/MOV/MKV signatures; invalid signatures fail in both the evidence-writer path and the report-builder path.
evidence: `test_session_evidence.py`, `test_session_report.py`, related command/session/acceptance regression, CLI fail-fast probe, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-17
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with an injected FieldSession runner; real acceptance still requires a real report generated by the command path.
steps: Run `Verification/run_field_acceptance.py` after a FieldSession runner writes a report output file, then compare the JSON file contents with the returned `report` evidence.
expected_result: Field acceptance rejects stale, mismatched, non-object, invalid JSON, or extra-field report output files; the report output file must exactly match the returned report evidence before `ok=true`.
evidence: `test_field_acceptance_workflow.py`, full Verification discovery, CLI fail-fast probe, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-18
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with absolute requested media paths and relative report references; real acceptance still requires actual HoloLens screenshot/recording output.
steps: Pass screenshot/recording paths into `Verification/run_field_acceptance.py`, run FieldSession, and inspect returned report media references.
expected_result: Every requested screenshot and recording path must be represented in the returned report media by exact path or suffix-equivalent relative reference; every returned media reference must also correspond to a requested path. Stale media references with different filenames, extra unrequested media, and longer old-session paths such as `old/session/media/overlay.png` fail before `ok=true`.
evidence: `test_field_acceptance_workflow.py`, full Verification discovery, CLI fail-fast probe, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-19
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-07, AC-08, AC-09, AC-11, AC-12, AC-16
environment or setup: Python session report and field acceptance workflow tests with injected FieldSession report evidence; real acceptance still requires a live report generated from HoloLens RGB/depth data.
steps: Build a session report from transform/latency/failure/media logs, then run `Verification/run_field_acceptance.py` against returned report evidence and the report output file.
expected_result: The report exports latency average/max, failure event count/codes, min ROI confidence, min valid depth points, min ICP fitness, max transform age, min consecutive pass frames, max PnP reprojection error, max ICP RMSE, and media evidence. Field acceptance rejects skeletal reports, missing quality/error/latency/failure-code evidence, failure-code count mismatches, latency count mismatches, and metrics that violate `SharedContracts.DEFAULT_THRESHOLDS` before `ok=true`.
evidence: `test_session_report.py`, `test_field_acceptance_workflow.py`, full Verification discovery, CLI fail-fast probe, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-20
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-07, AC-08, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with injected FieldSession report evidence; real acceptance still requires live HoloLens frames and registered transform logs.
steps: Run `Verification/run_field_acceptance.py` with a completed multi-frame FieldSession report and compare `registered_transform_count` with completed frame count and the consecutive-pass threshold.
expected_result: Field acceptance rejects reports where `registered_transform_count` is below `SharedContracts.DEFAULT_THRESHOLDS.consecutive_pass_frames` or greater than `completed_frame_count`; a successful three-frame acceptance fixture must report three registered transforms and at least three consecutive passing frames.
evidence: `test_field_acceptance_workflow.py`, full Verification discovery, CLI fail-fast probe, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-21
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with injected FieldSession frame evidence; real acceptance still requires live HoloLens frames and Unity transport sends.
steps: Run `Verification/run_field_acceptance.py` with a completed multi-frame FieldSession and inspect `status`, `evidence_mode`, `start_sequence_id`, `completed_frame_count`, top-level send/latency totals, and per-frame `frame_results`.
expected_result: Field acceptance rejects missing `frame_results`, non-`FrameSequenceSent` status, non-`FieldSession` evidence mode, start sequence mismatches, frame count mismatches, non-contiguous per-frame sequence IDs, non-positive per-frame Unity byte counts, top-level Unity byte mismatches, and top-level latency values that do not equal the max per-frame latency before `ok=true`.
evidence: `test_field_acceptance_workflow.py`, full Verification discovery, CLI fail-fast probe, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-22
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with a completed FieldSession `session.json`, transform/latency/failure logs, recording manifest, and media evidence; real acceptance still requires live HoloLens frames and Unity transport sends.
steps: Run `Verification/run_field_acceptance.py` with a completed FieldSession, returned `session_manifest`, returned `report`, and exported report file, then remove the manifest, point it at a missing file, or mutate the returned report away from the manifest-generated report.
expected_result: Field acceptance requires an existing `session_manifest`, rebuilds the canonical report from that manifest, and rejects missing manifest evidence, missing manifest files, invalid session evidence, or returned reports that do not exactly match the manifest-generated report before `ok=true`.
evidence: `test_field_acceptance_workflow.py`, `test_session_report.py`, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-23
mapped_task_ids: T4, T8
mapped_acceptance_ids: AC-01, AC-11, AC-12, AC-16
environment or setup: Python FieldSession command-entry tests with an injected evidence writer; real command execution still requires live HoloLens/Unity prerequisites.
steps: Run `RegistrationService/field_session_app.py` through `run_field_session_from_config()` with `finish_at` and without `report_output_path`, then make the evidence writer return a missing `session.json`.
expected_result: Direct FieldSession finish fails fast with `FieldSessionAppError` unless `session_manifest` points to an existing session file, preventing command/API callers from treating an absent final session manifest as completed evidence.
evidence: `test_field_session_app.py`, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-24
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with explicit `session.output_dir` in `prereqs.local.json`; real acceptance still requires live HoloLens/Unity prerequisites.
steps: Run `Verification/run_field_acceptance.py` with a returned `session_manifest` that is a valid completed session from an old directory while the current config names a different `session.output_dir`.
expected_result: Field acceptance fails fast unless returned `session_manifest` equals the configured `session.output_dir/session.json`, preventing old but valid session evidence from satisfying the current acceptance run.
evidence: `test_field_acceptance_workflow.py`, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-25
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-09, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with requested screenshot and recording paths; real acceptance still requires actual HoloLens screenshot/recording output from the current run.
steps: Pass screenshot and recording paths into `Verification/run_field_acceptance.py`, run FieldSession, and compare returned report media references with the requested paths after the session/report gates pass.
expected_result: Field acceptance fails fast unless every requested screenshot/recording path exists, has a supported suffix, has a valid PNG/JPEG or MP4/MOV/MKV signature, and resolves to the same actual file as a returned report media reference under the configured `session.output_dir`. A valid report/session media reference cannot stand in for a missing, invalid, or same-named outside-session requested file from the current acceptance command.
evidence: `test_field_acceptance_workflow.py`, related field-session/report/evidence/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-26
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-03, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with explicit `test_data.outdoor_recording_manifest` in `prereqs.local.json`; real acceptance still requires a real HoloLens outdoor recording manifest and backing files.
steps: Run `Verification/run_field_acceptance.py` with a completed FieldSession whose returned `session_manifest` and report reference a different but valid recording manifest from the one configured in `prereqs.local.json`.
expected_result: Field acceptance fails fast unless the final report/session `recording_manifest` resolves to the same file as `test_data.outdoor_recording_manifest`, preventing stale or different HoloLens RGB/depth/pose recording evidence from satisfying the current acceptance run.
evidence: `test_field_acceptance_workflow.py`, related field-session/report/evidence/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-27
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-03, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with explicit `session.session_id`, `session.started_at`, requested `finish_at`, finalized `session.json`, exported report output, and manifest-bound returned report evidence.
steps: Run `Verification/run_field_acceptance.py` with a completed FieldSession whose `session.json`, returned report, and exported report file are internally consistent but whose `session_id`, `started_at`, or `ended_at` values belong to an old or different run.
expected_result: Field acceptance fails fast unless final report/session `session_id` equals configured `session.session_id`, `started_at` equals configured `session.started_at`, and `ended_at` equals the requested `finish_at`, preventing stale session metadata from satisfying the current acceptance run.
evidence: `test_field_acceptance_workflow.py`, related field-session/report/evidence/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-28
mapped_task_ids: T0, T8
mapped_acceptance_ids: AC-01, AC-03, AC-11, AC-12, AC-16
environment or setup: Python prerequisite and field acceptance workflow tests with explicit `session.session_id` and a real outdoor recording manifest whose backing files exist.
steps: Run M0 and `Verification/run_field_acceptance.py` with a configured `test_data.outdoor_recording_manifest` whose JSON `session_id` differs from configured `session.session_id`, while the manifest file itself is valid and bound to the returned report/session evidence.
expected_result: M0 reports `test_data.outdoor_recording_manifest.session_id`, and field acceptance fails fast before `ok=true` with an explicit recording-manifest session identity error.
evidence: `test_check_prereqs.py`, `test_field_acceptance_workflow.py`, related recording/prereq/report/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-29
mapped_task_ids: T8
mapped_acceptance_ids: AC-01, AC-03, AC-11, AC-12, AC-16
environment or setup: Python field acceptance workflow tests with explicit `completed_frame_count` and a real outdoor recording manifest whose RGB/depth/pose backing files exist.
steps: Run `Verification/run_field_acceptance.py` with a completed FieldSession that reports three completed frames while the bound real outdoor recording manifest has fewer than three RGB, depth, or pose frames.
expected_result: Field acceptance fails fast before `ok=true`, reporting recording-manifest frame-count evidence that cannot cover the completed FieldSession frames.
evidence: `test_recording_manifest.py`, `test_field_acceptance_workflow.py`, related recording/prereq/report/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-30
mapped_task_ids: T0, T8
mapped_acceptance_ids: AC-01, AC-03, AC-05, AC-11, AC-12, AC-16
environment or setup: Python prerequisite and field acceptance workflow tests with explicit `streams.depth_mode` and a real outdoor recording manifest whose device `depth_modes` evidence exists.
steps: Run M0 and `Verification/run_field_acceptance.py` with `streams.depth_mode=AHAT` while the bound real outdoor recording manifest contains only `LONG_THROW` in `device.depth_modes`.
expected_result: M0 reports `test_data.outdoor_recording_manifest.depth_mode`, and field acceptance fails fast before `ok=true` with an explicit recording-manifest depth-mode error.
evidence: `test_recording_manifest.py`, `test_check_prereqs.py`, `test_field_acceptance_workflow.py`, related recording/prereq/report/workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-31
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python Unity scene preparation, UnityClient preparation, and field acceptance workflow tests; real scene generation still requires Unity Editor with HoloLens/UWP support.
steps: Run Unity scene preparation and UnityClient preparation with process runners or scene runners that return success while omitting the `.unity` scene, omitting the scene log, writing an empty scene log, or returning a log path from a different run; then run `Verification/run_field_acceptance.py` with those prepare records.
expected_result: A zero Unity process return code or UnityClient prepare record is accepted only when the requested `.unity` scene asset exists, the requested scene log exists, and the scene log is non-empty. Field acceptance rejects missing scene, empty log, or mismatched log evidence before Unity build, package, Device Portal deploy, or FieldSession execution.
evidence: `test_unity_scene_prepare.py`, `test_prepare_unity_client.py`, `test_field_acceptance_workflow.py`, related Unity/deploy/field-acceptance regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-32
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-09, AC-10, AC-12, AC-16
environment or setup: Python UnityClient source tests; real runtime validation still requires Unity PlayMode and HoloLens deployment.
steps: Inspect Unity receiver/listener source for explicit transform expiration and invalid-message fault handling after a registered overlay.
expected_result: The receiver exposes `MarkTransformExpired()` and `MarkFaulted()` APIs that hide the head model and set explicit failure states. The TCP listener tracks realtime only after valid registered messages, expires registered overlays after 300 ms without a fresh valid update, and routes invalid message exceptions through receiver fault handling so stale geometry cannot stay visible.
evidence: `test_unity_client_source.py`, related Unity/deploy/field workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-33
mapped_task_ids: T3, T4, T7
mapped_acceptance_ids: AC-07, AC-09, AC-10, AC-12, AC-16
environment or setup: Python SharedContracts and Unity transport encoder tests; real runtime validation still requires Unity TCP receive on HoloLens.
steps: Encode registered and non-registered PC-to-Unity messages, including `Warning`, `Paused`, and `Fault` results with finite low-quality metrics and with non-finite `NaN`/`Infinity` quality evidence.
expected_result: Non-registered states may carry finite low-quality metrics, but any non-numeric, non-finite, or non-integer count quality evidence fails before Unity serialization. Unity wire payloads are strict JSON and never emit `NaN` or `Infinity`.
evidence: `test_shared_contracts.py`, `test_unity_transport.py`, related Unity transport/session regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-34
mapped_task_ids: T3, T4, T7
mapped_acceptance_ids: AC-07, AC-09, AC-10, AC-12, AC-16
environment or setup: Python SharedContracts and Unity transport encoder tests plus UnityClient source checks; real runtime validation still requires Unity TCP receive on HoloLens.
steps: Inspect Unity receiver DTO source for 64-bit timestamp fields, encode registered display transforms with epoch-millisecond transform and sent timestamps greater than `Int32.MaxValue`, encode non-registered failure payloads with epoch-millisecond failure and sent timestamps, and attempt boolean timestamp evidence.
expected_result: Unity DTOs use C# `long` for `sent_timestamp_ms` and result `timestamp_ms`; encoded JSON preserves epoch-millisecond integer values exactly; boolean transform, failure, and sent timestamp evidence fails before JSON output or Unity receive.
evidence: `test_unity_client_source.py`, `test_shared_contracts.py`, `test_unity_transport.py`, related Unity transport/session/display/field workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-35
mapped_task_ids: T6, T8
mapped_acceptance_ids: AC-06, AC-07, AC-08, AC-11, AC-12, AC-16
environment or setup: Python initial-pose, session-evidence, session-runner, session-report, and field-acceptance workflow tests; real runtime validation still requires Unity/HoloLens operator interaction and live outdoor evidence.
steps: Record a successful registered frame from either PnP or explicit `ManualCoarseAlignment`, finish the session, build the report, and mutate initial-pose evidence to be missing, count-mismatched, marker-based, or missing manual operator/reason metadata.
expected_result: Every registered transform has a matching validated initial-pose audit row. Manual coarse alignment is reported with timestamp, operator id, manual reason, and `marker_points_used=false`; missing or invalid initial-pose evidence fails before report export or field acceptance `ok=true`.
evidence: `test_initial_pose.py`, `test_session_evidence.py`, `test_session_report.py`, `test_registration_session_runner.py`, `test_field_acceptance_workflow.py`, related session/report/field workflow regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-36
mapped_task_ids: T6, T8
mapped_acceptance_ids: AC-06, AC-07, AC-08, AC-11, AC-12, AC-16
environment or setup: Python registration pipeline, field-session input, and field-session assembly tests; real runtime validation still requires the HoloLens/Unity operator input workflow.
steps: Run the pipeline with explicit `ManualCoarseAlignment` evidence and no PnP landmarks, run the pipeline with failed PnP landmarks and no manual evidence, build field-session input with manual evidence and a landmark provider that would fail if called, and assemble FieldSession components from prerequisite config with valid and invalid `initial_pose` sections.
expected_result: Explicit manual initial pose can seed ICP only when supplied with valid `MODEL -> W_PC`, finite reprojection, operator id, reason, and `marker_points_used=false` evidence. PnP failure without explicit manual evidence fails before ICP. Marker-based or non-finite manual evidence fails at assembly or pipeline validation, not after runtime ICP work.
evidence: `test_registration_pipeline.py`, `test_field_session_inputs.py`, `test_field_session_assembly.py`, related registration/field-session/field-acceptance regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-37
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-06, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python UnityClient source, scene preparation, and build-entry tests; real runtime validation still requires Unity Editor, PlayMode or HoloLens deployment, actual operator UI, and field evidence.
steps: Inspect Unity runtime and editor source for `ManualCoarseAlignmentController`, loader binding, scene builder component creation, and scene validator requirements; verify the controller requires head model, operator id, manual reason, explicit `W_HL -> W_PC` mapping, finite capture evidence, and exports manual initial-pose JSON as `MODEL -> W_PC` with `marker_points_used=false`.
expected_result: Unity exposes a source-level operator-driven manual coarse alignment boundary without treating `W_HL` as a control frame or registered overlay success. Missing controller, missing bindings, missing operator metadata, missing display-to-control mapping, marker-based evidence, default identity transforms, empty catches, or default success paths fail source-level checks before build or field acceptance can pass.
evidence: `test_unity_client_source.py`, `test_unity_scene_prepare.py`, `test_unity_build_entry.py`, related Unity/transport/shared-contract/field-acceptance regression, full Verification discovery, no-fallback production scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-38
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-06, AC-09, AC-10, AC-11, AC-12, AC-16
environment or setup: Python UnityClient source, scene preparation, UnityClient preparation, build-entry, and field-acceptance workflow tests; real runtime validation still requires Unity Editor, HoloLens app deployment, PC-side live receive orchestration, and field evidence.
steps: Inspect Unity sender and operator panel source, scene builder and validator source, scene preparation commands, UnityClient preparation config, and field acceptance prerequisite handling for `manual_initial_pose_transport`. Run field acceptance fixtures with a valid manual pose PC endpoint and mutate endpoint config to missing/invalid values.
expected_result: Unity manual pose send requires explicit PC host, port, and timeout before scene generation; generated scenes include sender/panel bindings; operator capture sends only `ManualCoarseAlignment` `MODEL -> W_PC` markerless JSON; field acceptance cannot build an app without the endpoint evidence in prerequisite config.
evidence: `test_unity_client_source.py`, `test_unity_scene_prepare.py`, `test_prepare_unity_client.py`, `test_unity_build_entry.py`, `test_field_acceptance_workflow.py`, related regression, full Verification discovery, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-39
mapped_task_ids: T4, T6, T8
mapped_acceptance_ids: AC-03, AC-06, AC-07, AC-08, AC-11, AC-12, AC-16
environment or setup: Python manual TCP transport and FieldSession assembly tests; real runtime validation still requires Unity/HoloLens deployment and live Unity-to-PC socket evidence.
steps: Run the manual initial-pose TCP receiver with a newline-delimited Unity JSON payload, mutate payload mode/frame/marker/reprojection/framing/size evidence, and assemble FieldSession from prerequisite config with `registration.initial_pose_source=manual_tcp`.
expected_result: PC accepts only explicit markerless `ManualCoarseAlignment` `MODEL -> W_PC` evidence from the configured listener; malformed, marker-based, non-finite, oversized, or unterminated payloads fail; static `initial_pose` cannot be mixed with `manual_tcp`; accepted evidence is passed into `HoloLensFrameInputBuilder.config.manual_initial_pose`.
evidence: `test_manual_initial_pose_transport.py`, `test_field_session_assembly.py`, related regression, full Verification discovery, no-fallback production scan, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-40
mapped_task_ids: T0, T4, T6, T8
mapped_acceptance_ids: AC-01, AC-03, AC-06, AC-07, AC-08, AC-11, AC-12, AC-16
environment or setup: Python prerequisite and FieldSession assembly tests with `registration.initial_pose_source=manual_tcp`; real runtime validation still requires Unity/HoloLens deployment and live Unity-to-PC socket evidence.
steps: Run M0 prerequisite validation and FieldSession assembly with missing, invalid, or sender-only `manual_initial_pose_transport` evidence. Also run FieldSession assembly with an unknown `registration.initial_pose_source`.
expected_result: M0 reports unknown initial-pose sources and invalid receiver fields before FieldSession runtime boundaries load. `manual_initial_pose_transport` sender-only fields remain allowed unless `registration.initial_pose_source=manual_tcp` is explicitly selected. Invalid manual TCP config cannot trigger HL2SS module loading, 3D CV calibration loading, or receiver startup.
evidence: `test_check_prereqs.py`, `test_field_session_assembly.py`, related manual transport/field acceptance/Unity preparation regression, full Verification discovery, no-fallback production scan, default-value scan, independent QA review, and execution-log RED/GREEN entries.

### test_case_id: TC-M8-41
mapped_task_ids: T7, T8
mapped_acceptance_ids: AC-01, AC-09, AC-10, AC-12, AC-16
environment or setup: Python Device Portal deploy wrapper and field acceptance workflow tests; real validation still requires a Unity-generated HoloLens app package and Device Portal access.
steps: Query Device Portal installed packages after package upload and install-state completion, then mutate the installed package evidence so `PackageFamilyName` matches the requested package but `PackageFullName` belongs to a different package identity or is only family-name-shaped. Also mutate injected field-acceptance deploy evidence the same way.
expected_result: Device Portal deploy fails before app launch, and field acceptance fails before PC FieldSession execution, unless `PackageFullName` is internally consistent with the requested `PackageFamilyName` and has a complete UWP package full-name shape with name, version, architecture, resource-id segment, and publisher id.
evidence: `test_hololens_deploy_entry.py`, `test_field_acceptance_workflow.py`, related deploy/prereq/field-acceptance regression, full Verification discovery, no-fallback production scan, and execution-log RED/GREEN entries.

## Integration and E2E Validation

### test_case_id: TC-E2E-01
mapped_task_ids: T8
mapped_acceptance_ids: AC-01 through AC-16
environment or setup: HoloLens 2, PC service, real head model, real outdoor or semi-outdoor test subject, no marker points.
steps: Run full session from PC service startup to report export.
expected_result: Session succeeds only with real data and passing quality metrics; fault injection produces explicit failure states.
evidence: PC logs, transform CSV/JSON, HoloLens screenshot/video, metric report, failure-event report.

## RED/GREEN Command Matrix

| Milestone | RED command | GREEN command | Current status |
| --- | --- | --- | --- |
| M0 prerequisite gate | `python apps/hololens2-head-registration/Verification/check_prereqs.py --json` | Same command exits 0 only after all real prerequisites and local config exist | RED expected in current environment |
| M1 upstream and dependency lock | `Test-Path .\external\HL2SS-Depth-Registration` | `git -C external\HL2SS-Depth-Registration rev-parse HEAD` and dependency install check | Blocked |
| M2 Unity HoloLens client baseline | Unity batch build command for WSA/UWP | Unity batch build succeeds and emits deployable package | Blocked |
| M3 PC registration service skeleton | PC service tests for missing config/device | Service starts and fails explicitly when device is missing | Blocked after M0 |
| M4 HoloLens RGB/depth acquisition | Real capture test without IP/trust/Research Mode | Real AHAT or Long Throw plus RGB frame capture succeeds | Blocked |
| M5 markerless head ROI | ROI test without real RGB/depth recording | ROI/mask/confidence output on real outdoor recording | Blocked |
| M6 point cloud and model prep | Depth/model load test without assets | Meter-scale model and ROI point clouds generated | Blocked |
| M7 initial pose and ICP | ICP test with missing/low-quality input | Transform, fitness, RMSE, thresholds, and failure states validated | Blocked |
| M8 transform return and Unity overlay | Unity integration with invalid transform | Valid transform updates model; invalid states render failure | Blocked |
| M9 outdoor E2E | E2E without real device/data | `run_field_acceptance.py` completes on real HoloLens/Unity/Open3D prerequisites and exports a real no-marker outdoor report | Blocked |

## Regression Checks

- Missing prerequisite remains a blocker and does not auto-succeed.
- Manual coarse alignment is logged as an explicit mode.
- HoloLens coordinates remain display-only.
- No test uses mock transform to claim registered success.
- Before any GREEN after M0, run a no-fallback/no-mock audit over production code paths:
  `rg -n "mock|fake|dummy|sample|placeholder|fallback|graceful|degrade|Matrix4x4.identity|Identity|return true|success" apps/hololens2-head-registration -g "!**/tests/**" -g "!README.md"`
