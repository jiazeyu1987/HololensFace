# Execution Log

BDD: Acceptance difficulty review -> Given the latest versions of the two DOCX files, When current criteria and indicator wording is reviewed for practical acceptance, Then hard-to-verify items are identified with document evidence and difficulty rationale.

Status: Task initialized. Current criteria extraction pending.

GREEN: DOCX criteria extraction with `python-docx` -> PASS, current acceptance-relevant paragraphs and tables extracted from both target files.

Hard-to-verify F1: `三、研究目标及主要研究内容.docx` P36 requires pre/post resting-state fMRI and correlation analysis for part of B/C patients. Difficulty: `部分患者`, acquisition protocol, analysis threshold, and pass/fail output are not defined.

Hard-to-verify F2: `三、研究目标及主要研究内容.docx` P35 requires a symptoms-target mapping and stimulation-parameter library based on literature and prior experience. Difficulty: source inclusion criteria, minimum entries, review method, and acceptance output are not defined.

Hard-to-verify F3: `三、研究目标及主要研究内容.docx` P45 defines PCL-5, SSI, PSQI, and 1-month retention targets. Difficulty: these require clinical study execution and defined scoring windows; `临床显著改善` is not defined.

Hard-to-verify F4: `三、研究目标及主要研究内容.docx` P47 requires serious adverse event rate 0% and total adverse event rate below 10%. Difficulty: adverse event definition, observation window, denominator, and attribution criteria are not specified.

Hard-to-verify F5: `三、研究目标及主要研究内容.docx` P15 and `四、技术路线与关键技术.docx` P08 mention disinfection tolerance testing. Difficulty: number of cycles, soak/wipe duration, pass/fail criteria, and post-test inspection method are not specified.

Hard-to-verify F6: `四、技术路线与关键技术.docx` P35 says the system is compatible with 8-shaped coils. Difficulty: accepted coil model list, dimensions, fit criteria, and verification method are not specified.

Moderate-risk M1: `三、研究目标及主要研究内容.docx` P18/P28/P41 and `四、技术路线与关键技术.docx` P29/P33 use head-surface mapping or adaptation-error thresholds. Difficulty: measurement reference, sample count, and calculation method are not fully defined.

Moderate-risk M2: `四、技术路线与关键技术.docx` P31 requires multimodal registration error below 3 mm. Difficulty: reference dataset, landmark/target definition, and pass/fail sample size are not specified.

Moderate-risk M3: `三、研究目标及主要研究内容.docx` P38/P49 define training completion and success targets. Difficulty: number/type of trainees, exam pass threshold, and operation-success definition are not fully specified.

Moderate-risk M4: AR environment verification in `三、研究目标及主要研究内容.docx` P29/P51 and `四、技术路线与关键技术.docx` P15 is largely concrete, but the boundary between `受限可用` and `不可用` remains undefined.

Cleanup preview: `task_closeout.py --task-id task-review-202606-wechat-docx-acceptance-difficulty --mode preview --worktree-closeout off` -> READY, no temporary artifacts to delete.
