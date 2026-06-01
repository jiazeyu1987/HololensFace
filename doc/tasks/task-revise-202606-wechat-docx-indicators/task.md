# Task: Revise 2026-06 WeChat DOCX Indicator Wording

## Goal
Revise the DOCX files under `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06` according to the 15 requested wording and acceptance-criteria changes.

## Milestones
- [x] Identify target DOCX files and affected text locations.
- [x] Record BDD/TDD verification expectations before editing.
- [x] Apply the requested wording changes in the target DOCX files.
- [x] Verify all required removals, replacements, and additions structurally.
- [x] Render the edited DOCX files for visual QA when tooling permits.
- [x] Run task closeout cleanup preview and record final status.

## Expected Verification
- Extract DOCX text and confirm the old disallowed phrases are absent.
- Confirm new required phrases and thresholds are present.
- Confirm the two DOCX files remain readable after editing.
- Render DOCX pages to PNG and inspect layout if LibreOffice rendering is available.

## Current Status
Completed. Structural DOCX verification passed; task closeout cleanup removed temporary helper scripts. Visual render QA could not run because LibreOffice/`soffice` is not installed on this Windows machine.
