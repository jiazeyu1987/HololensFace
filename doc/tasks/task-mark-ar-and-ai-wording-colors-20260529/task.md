# Task: Mark AR Additions And AI Wording Colors

## Goal

Update `doc/四、技术路线与关键技术.docx` so the AR dual-mode content added in the prior task is marked in blue font, and the deep-learning / machine-learning algorithm wording is marked in yellow font.

## Milestones

- [x] Create task record and confirm prerequisites.
- [x] Add a validation check that fails before color markup is applied.
- [x] Apply blue font to prior AR dual-mode additions and yellow font to AI/ML phrases.
- [x] Verify the DOCX color markup and attempt render QA.
- [x] Run task closeout cleanup and commit only current-task changes.

## Expected Verification

- Confirm the source DOCX exists and is writable.
- RED: color validation fails before edit because target runs are not colored.
- GREEN: color validation passes after edit because required blue and yellow run colors are present.
- Attempt DOCX render QA; record the exact missing prerequisite if LibreOffice/`soffice` is unavailable.

## Current Status

Completed.

## Completed Work

- Marked the prior AR dual-mode additions/revisions in blue font.
- Marked the AI/ML algorithm phrases `结合深度学习方法自动填充孔洞` and `引入机器学习模型对头表投影进行校正` in yellow font.
- Verified color markup structurally with `python-docx`.

## Final Verification Result

- Content color validation passed: required blue and yellow run colors are present.
- Visual DOCX render QA could not be completed because LibreOffice/`soffice` is missing from the local environment.

## Cleanup Candidates

- `doc/tasks/task-mark-ar-and-ai-wording-colors-20260529/validate_docx_colors.py`
- `doc/tasks/task-mark-ar-and-ai-wording-colors-20260529/apply_docx_colors.py`
- `doc/tasks/task-mark-ar-and-ai-wording-colors-20260529/render/`
