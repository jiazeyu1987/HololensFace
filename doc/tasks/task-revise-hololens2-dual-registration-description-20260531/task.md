# Task: Revise HoloLens 2 Dual-Mode Head Registration Description

## Goal

修正 HoloLens 2 应用方案描述，使其准确表达带标记点配准与无标记点配准两种模式，并避免把外部光学跟踪、线圈追踪或临床精度承诺误写成 HoloLens 2 自带能力。

## Milestones

- [x] Identify relevant existing HoloLens 2 head registration task context.
- [x] Check current architecture assumptions against available project notes.
- [x] Separate marker-based registration, markerless registration, coil calibration, AR navigation, and data recording responsibilities.
- [x] Produce a corrected Chinese description suitable for requirements/specification text.
- [x] Record BDD/TDD-style documentation verification evidence.

## Expected Verification

- BDD: revised text must describe observable system behavior for both registration modes.
- RED: original text review must fail where it conflates HoloLens 2 built-in sensing with external infrared marker tracking or overstates unverified accuracy/time guarantees.
- GREEN: revised text review must pass by naming external prerequisites, quality gates, coordinate outputs, and fail-fast conditions explicitly.

## Current Status

Completed for documentation revision. No production code was changed.

## Final Verification Result

Manual documentation review completed. The revised description separates HoloLens 2 display/sensing, PC-side registration computation, optional external optical tracking, and data traceability.

## Cleanup Keep

- doc/tasks/task-revise-hololens2-dual-registration-description-20260531/revised-description.md
