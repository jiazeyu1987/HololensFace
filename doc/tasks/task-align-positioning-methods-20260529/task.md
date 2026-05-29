# Task: Align Positioning Method Logic

## Goal

Update `doc/四、技术路线与关键技术.docx` to resolve the remaining logic issues requested by the user: optimize the schedule wording, unify the no-reflective-ball/degraded-mode target at 15 mm, and clarify that the three positioning methods are standard positioning cap, individualized positioning cap, and AR navigation. Mark all changed wording in blue font.

## Milestones

- [x] Create task record and confirm prerequisites.
- [x] Add validation that fails before the requested wording is aligned.
- [x] Apply DOCX edits with blue font on modified text.
- [x] Verify wording, color markup, and attempt visual render QA.
- [x] Run task closeout cleanup and commit only current-task changes.

## Expected Verification

- Confirm the source DOCX exists and is writable.
- RED: validation fails before edit because old wording and/or inconsistent 10 mm target remains.
- GREEN: validation passes after edit because aligned terms are present, obsolete terms are absent, and modified terms are blue.
- Attempt DOCX render QA; record the exact missing prerequisite if LibreOffice/`soffice` is unavailable.

## Current Status

Completed.

## Completed Work

- Replaced the schedule-table wording `AR无标记点配准算法开发` with `AR双模式定位与场景切换模块开发`.
- Clarified the three positioning methods as `标准定位帽、个体化定位帽、AR导航` in the precision-validation table and paragraph.
- Replaced the health-volunteer table shorthand `三种方法vs光学导航` with the explicit comparison against optical navigation.
- Unified the degraded-mode positioning target from 10 mm to 15 mm.
- Marked all current-task modified wording in blue font.

## Final Verification Result

- Structural validation passed: aligned wording is present, obsolete wording is absent, and required changed text is blue.
- Visual DOCX render QA could not be completed because LibreOffice/`soffice` is missing from the local environment.

## Cleanup Candidates

- `doc/tasks/task-align-positioning-methods-20260529/validate_alignment.py`
- `doc/tasks/task-align-positioning-methods-20260529/apply_alignment.py`
- `doc/tasks/task-align-positioning-methods-20260529/render/`
