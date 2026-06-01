# Task: Inline DOCX Difference Red Marking

## Goal
Compare the corresponding DOCX files under `C:\Users\BJB110\Desktop\1` against the working DOCX files under `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06`, then mark only the differing text fragments in red. Do not mark whole paragraphs red.

Baseline files:
- `C:\Users\BJB110\Desktop\1\三、研究目标及主要研究内容.docx`
- `C:\Users\BJB110\Desktop\1\四、技术路线与关键技术.docx`

Target files:
- `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06\三、研究目标及主要研究内容.docx`
- `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06\三、研究目标及主要研究内容(1).docx`
- `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06\四、技术路线与关键技术.docx`
- `D:\WeChatHistory\xwechat_files\icedream2_26b0\msg\file\2026-06\四、技术路线与关键技术(1).docx`

## Milestones
- [x] Inspect baseline/target paragraph alignment and existing red formatting.
- [x] Record RED verification before inline diff formatting.
- [x] Apply inline red formatting only to changed text fragments.
- [x] Verify there are no whole-paragraph red markings unless the whole paragraph is genuinely new/different.
- [x] Verify DOCX integrity and attempt render QA when tooling permits.
- [x] Run task closeout cleanup preview and record final status.

## Expected Verification
- Changed text fragments are red in target files.
- Unchanged text inside changed paragraphs is black or uncolored, not red.
- Target files pass DOCX ZIP integrity checks.
- If render tooling is unavailable, record the blocker explicitly.

## Current Status
Completed. The four target DOCX files were compared against the two baseline files on `C:\Users\BJB110\Desktop\1`. Previous whole-paragraph red formatting was removed and replaced with inline red formatting only on target text fragments that differ from the baseline. Verification passed for all four target files; no whole changed paragraph remained red. ZIP integrity checks passed. Render QA is blocked because LibreOffice/soffice is not installed on this machine. Task-specific helper files were removed after cleanup preview and apply.

## Cleanup Candidates
- `doc/tasks/task-inline-diff-docx-red-20260601/docx_inline_diff_red.py`
