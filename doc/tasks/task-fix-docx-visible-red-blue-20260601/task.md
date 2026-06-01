# Task: Fix Visible DOCX Red and Blue Formatting

## Goal
Ensure the visible DOCX files under `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06` show session-edited content in red and no remaining blue font. The user reported seeing blue text and no red text after the previous formatting task.

Target files:
- `三、研究目标及主要研究内容.docx`
- `三、研究目标及主要研究内容(1).docx`
- `四、技术路线与关键技术.docx`
- `四、技术路线与关键技术(1).docx`

## Milestones
- [x] Inspect direct and style-level font colors in all matching DOCX files.
- [x] Record RED verification for the files still showing blue or missing red.
- [x] Apply formatting consistently across the matching DOCX files.
- [x] Verify no blue font remains and targeted session-edited content is red.
- [x] Attempt render QA when tooling permits.
- [x] Run task closeout cleanup preview and record final status.

## Expected Verification
- Structural DOCX inspection reports zero blue direct font runs in the target files.
- Session-edited target paragraphs/table cells have explicit red font.
- DOCX ZIP integrity checks pass.

## Current Status
Completed. The no-suffix DOCX files were already formatted correctly, but the `(1)` duplicate copies still contained blue font and lacked red formatting. The two duplicate copies were synchronized from the corrected no-suffix files, then all four matching files were verified. Structural color verification passed with zero blue font runs and red session-edited target paragraphs in every matching file. ZIP integrity checks passed. Render QA is blocked because LibreOffice/soffice is not installed on this machine. Task-specific helper files were removed after cleanup preview and apply.

## Cleanup Candidates
- `doc/tasks/task-fix-docx-visible-red-blue-20260601/docx_visible_color_fix.py`
