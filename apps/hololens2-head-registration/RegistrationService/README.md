# RegistrationService

PC-side registration service for the V1 research prototype.

Implementation starts only after M0 prerequisites pass:

- HoloLens 2 IP, certificate trust, Developer Mode, and Research Mode
- Local `HL2SS-Depth-Registration` fork
- Explicit OpenCV DNN face/head detector model and config files
- Real head model asset with unit and orientation metadata
- Real outdoor or semi-outdoor RGB/depth recording

Planned pipeline:

1. Receive real HoloLens 2 RGB/depth/pose frames.
2. Detect markerless head ROI.
3. Convert aligned depth ROI to a meter-scale point cloud.
4. Estimate initial pose with landmarks plus PnP, or explicit operator-selected coarse alignment.
5. Run point-to-plane ICP and quality gates.
6. Emit transforms only when quality gates pass.

Current implemented slice:

- `environment.yml` defines the planned Python 3.9.16 conda runtime and mirrors the locked Python requirements from the selected `HL2SS-Depth-Registration` fork.
- `service.py` provides a PC service startup skeleton.
- Startup runs the prerequisite gate first.
- Missing prerequisites raise `StartupBlocked` with a `FailureState`.
- Passing prerequisites move only to `PrerequisitesReady`; `connect_streams()` must then explicitly configure and start the supplied HL2SS stream boundary before the service reports `Streaming`.
- Stream connection or stop failure raises `StreamConnectionBlocked` with a `FailureState`; a streaming service still does not claim registration until the registration pipeline emits real evidence.
- `hl2ss_stream.py` validates real HoloLens IP and vendored `HL2SS-Depth-Registration/viewer` modules, configures PV RGB, selected depth stream, and Spatial Input producer ports, owns explicit start/stop lifecycle calls, polls attached sinks into validated `FramePacket` records, and bridges depth frame timing into `StreamMetricsRecorder` without inventing frames. If a later port fails during startup, already-started ports and created sinks are released before the start error is raised.
- `stream_config_from_prereq_config()` builds `HoloLensStreamConfig` from `prereqs.local.json` and requires explicit stream settings, including `streams.depth_mode`; direct `HoloLensStreamConfig` construction also requires an explicit depth mode.
- The HL2SS loader imports `viewer/hl2ss.py` and `viewer/hl2ss_mp.py` directly from the configured fork path so selected fork constants cannot be replaced by a previously imported checkout.
- `unity_transport.py` encodes `UnityDisplayMessage` payloads and sends them over TCP only after SharedContracts validation passes.
- `unity_display_adapter.py` composes accepted `MODEL` to `W_PC` control registration output with the explicit `W_PC` to `W_HL` display mapping, then emits only `MODEL` to `W_HL` display results for Unity.
- The Unity wire payload flattens the 4x4 display matrix into 16 float values for Unity JSON parsing after validation.
- TCP connection or write failure raises `UnityTransportError`; no alternate channel or default overlay payload is produced.
- `stream_metrics.py` records frame timing evidence after real streams are connected: frame count, fps, dropped frame count/rate, latency min/max/average/P95, and depth mode.
- `head_roi.py` validates markerless head ROI observations before point-cloud generation and rejects marker-based, boolean/non-normalized confidence, low-confidence, wrong-category, out-of-bounds, or too-small detections.
- `rgb_head_detector.py` connects an explicit OpenCV DNN face detector to the markerless head ROI gate. It requires a real BGR PV frame, a loaded DNN net boundary with callable `setInput()`/`forward()`, normalized confidence and coordinates, and detector model/config files checked by M0 prerequisites.
- `head_model_asset.py` validates the head model asset and metadata before model point clouds can enter registration.
- `model_point_cloud.py` extracts meter-scale `MODEL` vertices from validated OBJ, ASCII PLY, or ASCII STL head model assets.
- `point_cloud.py` converts validated meter-scale depth ROI data into a `W_PC` point cloud with point count, ROI confidence, depth values, and bounds; boolean or non-normalized numeric evidence is rejected.
- `observed_head_point_cloud.py` connects RGB DNN head ROI detection to aligned depth ROI point-cloud generation and fails before detector execution if RGB and depth dimensions are not explicitly aligned.
- `initial_pose.py` validates initial pose evidence from PnP or explicit manual coarse alignment before ICP.
- `solve_pnp.py` computes a markerless OpenCV `solvePnP` initial pose, composes `RGB_CAMERA` to `W_PC`, and returns only an accepted `MODEL` to `W_PC` pose.
- `markerless_landmark_provider.py` builds production `FieldSession` markerless landmark evidence from accepted RGB head ROI, OpenCV LBF facemark output, and a local head-model landmark correspondence map. It requires explicit detector/facemark/model-map paths from prerequisite config, validates OpenCV LBF model loadability through M0, requires `MODEL` meter-scale non-degenerate 3D points with `source=opencv_lbf_68`, keeps 2D PV points inside image bounds, emits `marker_points_used=False`, and does not synthesize landmarks from ROI boxes or defaults.
- `icp_quality.py` validates ICP result evidence and emits only contract-valid `MODEL` to `W_PC` control transforms after quality gates pass.
- `open3d_icp.py` executes the Open3D point-to-plane ICP boundary when Open3D is present, estimates target normals, calls `registration_icp()` with `TransformationEstimationPointToPlane`, and returns only `icp_quality.py`-accepted registration evidence. Missing Open3D or incomplete Open3D API boundaries fail before any registered transform is emitted; a caller-supplied Open3D boundary is validated directly, and the real Open3D import is used only when no boundary is supplied.
- `registration_pipeline.py` orchestrates the automatic markerless PC path: RGB ROI to aligned depth point cloud, validated head-model point cloud, OpenCV PnP initial pose, Open3D ICP, and final registered evidence. Each stage raises an explicit pipeline error and no later stage runs after earlier evidence fails.
- `session_runner.py` orchestrates PC-side registration frames from prerequisite gate, HL2SS stream polling, depth timing evidence, registration pipeline, Unity display transform composition, Unity TCP send, and session evidence writes. The single-frame runner owns one connect/poll/send/stop cycle; `run_registration_frame_sequence()` keeps one validated stream connection open across multiple frames and records per-frame latency, depth timing, registration evidence, Unity sequence IDs, and explicit frame-sequence faults. It requires an explicit `evidence_mode`; `UnitBoundary` output is never field acceptance, while `FieldSession` requires real HL2SS, Unity TCP, and session evidence boundaries with module-owned field-source tokens plus the default prerequisite runner. Pipeline, display, send, or stream-stop failures write `FailureState` evidence and send a `Fault` result to Unity without a transform.
- `hl2ss_payload_decoder.py` converts explicit HL2SS PV/depth payload evidence into decoded BGR frames, meter-scale depth, aligned depth intrinsics, and dynamic OpenCV camera matrices. Current live HL2SS stream configuration uses decoded payload objects, so `DECODED` mode requires `.image/.focal_length/.principal_point` and `.depth` evidence and does not call raw PV or depth decoders. `RAW_PACKED`, `RAW_LONG_THROW`, and `RAW_AHAT` modes require explicit decoders plus matching depth mode selection and fail before registration input if image/depth/calibration evidence is incomplete.
- `hl2ss_calibration.py` loads local HL2SS depth calibration evidence from the locked fork directory layout while avoiding the upstream helper that downloads missing calibration. The boundary checks local `rm_depth_longthrow` or `rm_depth_ahat` files first, calls only `_load_calibration_rm()`, extracts intrinsics from the HL2SS 4x4 calibration matrix, computes per-pixel normalization scale, and fails if required files, dimensions, extrinsics, intrinsics, AHAT `FACTOR`, or scale evidence are invalid.
- `hl2ss_payload_decoder.py` accepts scalar or per-pixel depth normalization scale evidence and passes the exact scale evidence into `rm_depth_normalize()`, so raw Long Throw/AHAT decoding can consume calibration-derived scale grids without replacing them with a default.
- `field_session_inputs.py` provides the production `FieldSession` frame input boundaries. `HoloLensFrameInputBuilder` converts a polled `HL2SSFrameRecord` tuple into `MarkerlessRegistrationPipelineInput` only when one RGB, one DEPTH, and one POSE record are present, RGB is BGR `uint8`, depth is a 2D numeric meter-scaled grid aligned to explicit intrinsics, RGB/DEPTH poses are valid 4x4 HL2SS poses, and markerless landmark evidence carries no marker points. `HoloLensDisplayMappingProvider` requires explicit `W_PC` to `W_HL` mapping plus valid Spatial Input head-pose evidence before supplying the display transform. The module is attached to the same canonical `hl2ss_stream` module used by `session_runner.py`, so real stream frame classes and source tokens are not split by duplicate imports.
- `field_session_assembly.py` builds the real `FieldSession` PC-side component graph from `prereqs.local.json` after M0 passes: `RegistrationService`, `HL2SSStreamSession`, local-calibration payload decoder, OpenCV DNN/LBF markerless landmark provider, frame input builder, display mapping provider, Unity TCP sender, session evidence writer, and depth metrics recorder. It stops before loading HL2SS/OpenCV/Unity/session boundaries when prerequisites fail, reuses the canonical `session_runner.py` module identities, and reports `UnitBoundary` when boundary injections or an omitted upstream lock are used for unit verification.
- `field_session_app.py` is the PC command entry for one or more real FieldSession registration frames. It assembles from `prereqs.local.json`, rejects any non-`FieldSession` component graph before the runner, invokes the single-frame runner when `--frame-count 1`, invokes `run_registration_frame_sequence()` when `--frame-count` is greater than 1, and prints structured JSON with per-frame sequence evidence or the explicit blocking error. When `--finish-at` is supplied it finalizes the session evidence manifest, and when `--report-output` is supplied it requires `--finish-at` first, then writes the field-session report through `Verification/session_report.py`. Screenshot and recording evidence can be attached explicitly with `--screenshot` and `--recording`; those media references require `--finish-at` and are attached only after the runner succeeds.
