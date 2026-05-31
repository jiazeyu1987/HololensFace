# Task: Review DOCX Consistency Against HoloLens 2 Registration Description

## Goal

检查 `doc/三、研究目标及主要研究内容.docx` 和 `doc/四、技术路线与关键技术.docx` 是否存在前后矛盾，或是否与用户给出的 HoloLens 2 双模式头部配准、线圈校准、靶点导航、数据记录描述不一致。

## Milestones

- [x] Create task record.
- [x] Extract DOCX text and tables.
- [x] Locate registration, tracking, calibration, navigation, and data-recording statements.
- [x] Compare findings against the five-point reference description.
- [x] Record verification evidence and final review result.

## Expected Verification

- BDD: 文档一致性审查 -> Given 两份 DOCX 和一份五点基准描述, When 审查系统架构、患者配准、线圈校准、靶点导航、数据记录内容, Then 输出明确的不一致项、风险项和可接受项。
- RED: 若 DOCX 中出现与基准描述冲突的能力边界、指标、流程或术语, 应列为不一致。
- GREEN: 若两份 DOCX 的相关内容与基准描述一致或只需术语微调, 应标明无实质冲突。

## Current Status

Completed. The review found several consistency issues concentrated in patient registration mode definitions, time/error targets, markerless workflow, downgrade/fallback wording, and data-recording fields.

## Cleanup Candidates

- tmp/docs/task-review-docx-against-hololens2-description-20260531
