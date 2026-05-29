# Task: Revise AR Dual-Mode Wording

## Goal

Update `doc/四、技术路线与关键技术.docx` so the AR navigation description clearly distinguishes the high-precision reflective-marker mode used when conditions allow from the field simplified/manual matching mode used when reflective markers cannot be deployed.

## Milestones

- [x] Create task record and confirm prerequisites.
- [x] Add a content check that fails on the current ambiguous wording.
- [x] Edit the DOCX AR-related paragraphs with clearer dual-mode wording.
- [x] Verify the revised content and attempt visual render QA.
- [x] Run task closeout cleanup and record final status.

## Expected Verification

- Confirm the source DOCX exists before editing.
- RED: content validation fails before edit because dual-mode wording is absent.
- GREEN: content validation passes after edit because required dual-mode terms are present and obsolete ambiguous wording is absent.
- Attempt DOCX render QA; fail fast and record the exact missing prerequisite if LibreOffice/`soffice` is unavailable.

## Current Status

Completed.

## Completed Work

- Removed the stale read-only file attribute after the WPS lock was released.
- Updated the AR system-development paragraph to describe a dual-mode positioning strategy.
- Replaced the ambiguous "AR markerless real-time registration" key technology with "AR dual-mode positioning and scenario switching".
- Revised head-motion handling to distinguish reflective-marker real-time tracking from field-mode periodic/manual verification.
- Updated field/adaptability validation wording and the AR algorithm flow to match the two usage scenarios.
- Updated the feasibility paragraph to cite both reflective-marker navigation and field no-reflective-ball simplified positioning.

## Final Verification Result

- Content validation passed: required dual-mode wording is present, and the old misleading markerless real-time wording is absent.
- Visual DOCX render QA could not be completed because LibreOffice/`soffice` is missing from the local environment.

## Cleanup Candidates

- `doc/tasks/task-revise-ar-dual-mode-wording-20260529/validate_ar_wording.py`
- `doc/tasks/task-revise-ar-dual-mode-wording-20260529/edit_ar_wording.py`
- `doc/tasks/task-revise-ar-dual-mode-wording-20260529/render/`
