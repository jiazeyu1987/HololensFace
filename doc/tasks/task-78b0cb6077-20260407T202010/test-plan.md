# Test Plan

- Task ID: `task-78b0cb6077-20260407T202010`
- Created: `2026-04-07T20:20:10`
- Workspace: `D:\ProjectPackage\Dr.Ma`
- User Request: `搜集外网战场心理救援装备资料，整理成一份文档，并标记出处和验证出处`

## Test Scope

验证正式研究文档是否按 PRD 完成结构、条目数量、出处字段、核验说明和成熟度标签，不验证公开来源之外的真实采购数量、机密部署细节或商业价格信息。

## Environment

- Windows PowerShell
- 工作区：`D:\ProjectPackage\Dr.Ma`
- 网络前提：执行阶段已基于真实外网资料完成文档撰写；测试阶段只对已生成文档和可见出处字段做抽查
- 平台假设：Markdown 文件可由本地 PowerShell 读取；中文 UTF-8 文本不应乱码

## Accounts and Fixtures

- 无需登录账号
- 无需测试数据库或服务凭据
- 关键夹具为最终文档 [战场心理救援装备资料整理.md](D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md)

若最终文档不存在，则测试立即失败。

## Commands

- `Test-Path "D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md"`
  预期：返回 `True`
- `Select-String -Path "D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md" -Pattern '^## 研究范围与方法$','^## 装备清单总表$','^## 分项资料$','^## 来源核验矩阵$','^## 局限与使用建议$'`
  预期：五个一级章节均能匹配到
- `(Select-String -Path "D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md" -Pattern '^### [0-9]+\\.' | Measure-Object).Count`
  预期：结果大于等于 `6`
- `(Select-String -Path "D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md" -Pattern '访问日期：2026-04-07|访问日期: 2026-04-07' | Measure-Object).Count`
  预期：结果大于等于 `6`
- `Select-String -Path "D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md" -Pattern '核验方式|核验结论|剩余风险'`
  预期：能匹配到来源核验字段

## Test Cases

### T1: 文档存在且结构完整

- Covers: P2-AC1, P2-AC3
- Level: manual/filesystem
- Command: `Test-Path` + 一级章节 `Select-String`
- Expected: 文件存在；五个一级章节齐全；文档可正常读取

### T2: 条目数量与覆盖范围达标

- Covers: P1-AC1
- Level: manual/filesystem
- Command: 统计 `### 1.` 这类分项标题数量，并人工确认条目覆盖至少三个环节/类别
- Expected: 至少 6 个条目，且不是同一类型设备的重复改写

### T3: 出处字段齐全且可追溯

- Covers: P1-AC2
- Level: manual/filesystem
- Command: 统计“访问日期”字段并抽查每个条目是否含标题、机构/作者、URL
- Expected: 每个条目都能追溯到明确来源，不存在“见官网”“据报道”但无链接的情况

### T4: 出处核验与成熟度标签一致

- Covers: P1-AC3, P2-AC2
- Level: manual/review
- Command: 人工抽查至少 3 个代表性条目，确认“已部署/已测试/研究阶段”等标签与来源描述一致
- Expected: 文档没有把研究试验写成大规模列装，也没有把训练工具误写成独立硬件装备

## Coverage Matrix

| Case ID | Area | Scenario | Level | Acceptance IDs | Evidence |
| --- | --- | --- | --- | --- | --- |
| T1 | 文档结构 | 检查正式文档存在且一级章节齐全 | manual/filesystem | P2-AC1, P2-AC3 | `test-report.md` |
| T2 | 条目覆盖 | 检查条目数与类别覆盖是否达标 | manual/filesystem | P1-AC1 | `test-report.md` |
| T3 | 引用完整性 | 检查出处字段和访问日期是否齐全 | manual/filesystem | P1-AC2 | `test-report.md` |
| T4 | 核验一致性 | 抽查核验结论与成熟度标签是否匹配 | manual/review | P1-AC3, P2-AC2 | `test-report.md` |

## Evaluator Independence

- Mode: blind-first-pass
- Validation surface: real-runtime
- Required tools: PowerShell, 本地文件系统读取能力，必要时使用浏览器或网页检索结果进行抽查
- First-pass readable artifacts: prd.md, test-plan.md
- Withheld artifacts: execution-log.md, task-state.json
- Real environment expectation: 基于真实工作区中的正式文档 [战场心理救援装备资料整理.md](D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md) 做检查，必要时只抽查文档中已经写入的出处链接，不借助执行日志补全证据。
- Escalation rule: 在形成初步 verdict 前，不查看 execution-log.md 或 task-state.json。

## Pass / Fail Criteria

- Pass when: 所有测试用例通过；文档结构完整；条目数达标；每个条目都有出处与核验说明；成熟度标签没有明显越界陈述。
- Fail when: 文件不存在；章节缺失；条目少于 6 个；出现无链接出处；核验字段缺失；或把研究性项目表述为已普遍装备化结论。

## Regression Scope

- 新增的 [战场心理救援装备资料整理.md](D:\ProjectPackage\Dr.Ma\doc\战场心理救援装备资料整理.md)
- 当前任务目录下的交付记录文件

不要求回归仓库中其他历史文档。

## Reporting Notes

将测试过程与结论写入 `test-report.md`。

测试阶段保持与执行阶段分离，先独立检查最终文档，再决定是否需要查看执行记录做差异分析。
