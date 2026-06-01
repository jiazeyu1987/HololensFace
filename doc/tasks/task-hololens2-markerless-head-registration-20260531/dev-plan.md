# Development Plan

## Task Graph

### task_id: T0
title: Prerequisite Gate
objective: Implement the M0 fail-fast prerequisite checker and tests.
dependency_ids: []
affected_paths: `apps/hololens2-head-registration/Verification`, task artifacts
write_scope: prerequisite scripts, example config, unit tests, execution evidence
acceptance_ids: AC-01, AC-02
validation_steps: Run prerequisite unit tests and real prerequisite check.
done_definition: The unit tests pass and the real check fails with exact missing prerequisites in the current environment.

### task_id: T1
title: Delivery Artifacts
objective: Complete supervised-complex-delivery artifacts and task state.
dependency_ids: []
affected_paths: `doc/tasks/task-hololens2-markerless-head-registration-20260531`
write_scope: request analysis, PRD, dev plan, test plan, task state, logs, test report
acceptance_ids: AC-02, AC-12
validation_steps: Review artifacts against artifact contract and state schema.
done_definition: Required files exist and map tasks to acceptance criteria and tests.

### task_id: T2
title: Upstream Vendor Baseline
objective: Add or reference the selected `HL2SS-Depth-Registration` fork after prerequisites are available.
dependency_ids: [T0]
affected_paths: `apps/hololens2-head-registration`
write_scope: upstream source path, dependency lock notes, integration README
acceptance_ids: AC-03, AC-13
validation_steps: Verify upstream source version, Unity/plugin fork, and Python requirements.
done_definition: The chosen fork is locally available and versioned; no untracked external dependency ambiguity remains.

### task_id: T3
title: Shared Contracts
objective: Implement schemas for frame packets, poses, transforms, registration results, and failure states.
dependency_ids: [T1]
affected_paths: `apps/hololens2-head-registration/SharedContracts`
write_scope: schema files, contract tests
acceptance_ids: AC-07, AC-08, AC-10
validation_steps: Run schema validation tests.
done_definition: Invalid success, missing quality metrics, and unknown coordinate frames fail validation.

### task_id: T4
title: PC Stream Integration
objective: Connect PC service to real HoloLens 2 RGB/depth/pose streams through the selected fork.
dependency_ids: [T2, T3]
affected_paths: `apps/hololens2-head-registration/RegistrationService`
write_scope: stream adapter, timing records, failure states, tests
acceptance_ids: AC-03
validation_steps: Run real-device connection test and record frame rate, latency, and drop rate.
done_definition: Stream metrics are logged from real device data; missing streams fail explicitly.

### task_id: T5
title: Head ROI and Point Cloud
objective: Detect head ROI from RGB and convert aligned depth ROI to point cloud.
dependency_ids: [T3, T4]
affected_paths: `apps/hololens2-head-registration/RegistrationService`
write_scope: ROI, depth mask, point cloud, quality metrics, tests
acceptance_ids: AC-04, AC-05
validation_steps: Run tests on real outdoor recordings.
done_definition: Low confidence and insufficient point count fail; valid recordings output point-cloud metrics.

### task_id: T6
title: Initial Pose and ICP
objective: Implement PnP/manual coarse alignment plus Open3D ICP refinement and quality gates.
dependency_ids: [T5]
affected_paths: `apps/hololens2-head-registration/RegistrationService`
write_scope: pose initialization, ICP, quality gate, logs, tests
acceptance_ids: AC-06, AC-07, AC-08
validation_steps: Run RED/GREEN tests for reprojection error, ICP thresholds, and stale transform rejection.
done_definition: Only passing registration results can be emitted as registered transforms.

### task_id: T7
title: Unity HoloLens Client
objective: Display head model, registration status, metrics, and failure states.
dependency_ids: [T3, T6]
affected_paths: `apps/hololens2-head-registration/UnityClient`
write_scope: Unity scene, transform receiver, model loader, HUD, tests
acceptance_ids: AC-09, AC-10
validation_steps: Run Unity PlayMode tests and HoloLens device deployment smoke test.
done_definition: Valid transforms move the model; invalid or stale transforms show failure state.

### task_id: T8
title: Real Outdoor E2E Validation
objective: Run a no-marker outdoor or semi-outdoor HoloLens 2 session and export evidence.
dependency_ids: [T6, T7]
affected_paths: `apps/hololens2-head-registration/Verification`, `test-report.md`
write_scope: validation scripts, session report, evidence index
acceptance_ids: AC-01 through AC-16
validation_steps: Execute full real-device path and fault injection.
done_definition: Independent QA records pass/fail evidence for every acceptance criterion.

## Write Conflict Notes

- `RegistrationService` tasks T4, T5, and T6 are sequential because they share the same service implementation.
- `UnityClient` T7 can start after contracts are stable but cannot pass validation until T6 emits valid transforms.
- The supervisor owns `task-state.json`; no subagent may edit it directly.
