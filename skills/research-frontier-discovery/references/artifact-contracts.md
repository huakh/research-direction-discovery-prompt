# 输入、工件与最终输出契约

## 何时读取

初始化任务、创建或验证工件、提交检查点、恢复任务、生成最终报告时读取。枚举值必须与 `verdicts-and-gates.md` 一致。

## 输入契约

收集以下字段；只有缺失项会实质改变结论时才提问，问题总数不超过 5 个：

- `research_domain`：研究领域及边界；
- `interests_or_observations`：具体兴趣、问题、观察或失败现象；
- `skills`：熟练能力、可学习能力和当前短板；
- `existing_assets`：论文、代码、数据和初步结果的可访问链接或附件说明；
- `confidentiality`：公开、仅本地可读或保密；
- `third_party_permission`：是否允许将材料内容发送给第三方检索/API，默认否；
- `output_permission`：允许复述、仅可脱敏概述或禁止复述；
- `data_access`：公开/私有、规模、模态、许可和访问限制；
- `resource_constraints`：算力、设备、经费和伦理约束；
- `time_budget`：周数或人月；
- `target_outcome`：会议、期刊或其他成果形态；
- `excluded_directions`：排除项及原因；
- `literature_cutoff`：`YYYY-MM-DD`；
- `execution_mode`：分阶段或完整扫描，默认分阶段；
- `search_budget`：机会簇数、全局精读论文数、全局 query 数、每簇近邻数、引文追踪深度、每 claim query 数，或默认预算；
- `other_constraints`。

输入工件还需记录当前日期、用户时区、可用工具、不可用来源、本轮停止检查点和隐私处理方式。不可访问材料标为缺口，不得伪装已读。

## 工件通用字段

每个阶段工件至少包含：

- `run_id`、`artifact_type`、`artifact_version`；
- `created_at`、`literature_cutoff`；
- 输入或上游工件版本/hash；
- 当前阶段和执行模式；
- 角色或单 Agent 降级标记；
- 证据状态、来源引用和未知项；
- 预算已用/剩余；
- 状态：草稿、冻结、已批准或失效；
- 下一合法步骤和恢复条件。

上游输入或获批范围发生实质变化时，使受影响下游工件失效；不得让旧判决静默覆盖新范围。恢复任务时保留已消耗 query、精读、深查和 continuation 计数。

## 核心文献卡

每篇核心文献记录：规范化元数据、稳定 ID 和链接、核心主张、机制、数据、setting、评价、假设、明确局限、矛盾、字段级证据状态、六层映射、作者 rhetoric 与实际证据支持、未测试项、不能推出的结论、evidence boundary 和后续支持/反驳/修正。

## 检索日志条目

记录数据库、检索日期、脱敏 query、筛选条件、返回条数或 `N/A`、截断状态、去重规则、目标对象、结果引用、预算增量和隐私处理。查询失败也应记录。

## 前沿边界卡

每张卡必须包含：

- `frontier_id` 和父 Direction / Problem；
- 已占位 exact claims、机制、settings、假设和 evidence boundary；
- residual frontier；
- 至少两个独立正向证据点及各自核验状态；只有一个时标为 `WEAK`；
- 新旧解释的可区分预测和最小 falsifier；
- `omission_only / cosmetic_delta / same_core_claim` 检查；
- `local_subspace_status`；
- `direction_status`；
- scope limit：截止日期、实际覆盖语料和用户约束；
- 不能从占位证据推出的上层结论。

## 检查点 B 短候选卡

每个保留候选只包含：

- `frontier_id`、`candidate_version_id`、`parent_id`、`lineage_depth`；
- 父 Direction 与具体 Problem；
- 标题；
- 研究问题；
- 核心可证伪假设；
- 产生假设的证据；
- proposed mechanism，而不只是方法名；
- Application / Purpose / Mechanism / Evaluation（APME）；
- 最近邻实际占位 claim、剩余独立命题及区分证据；
- `PRELIMINARY` 关系；
- 至少两个独立正向前沿证据点；只有一个时标为 `WEAK`；
- 最小 falsifier 与 kill criterion；
- `omission_only / cosmetic_delta / same_core_claim`；
- 最大失败风险；
- 语义去重或合并关系。

根候选固定 `parent_id=N/A, lineage_depth=0`；continuation 固定 `parent_id=<父 candidate_version_id>, lineage_depth=1`。

检查点 B 不得虚构只有深查后才能获得的信息：最接近的 3–5 篇工作及逐篇准确差异、完整预期贡献、量化 pilot、负结果价值和完整资源需求。

## 深查候选卡

完成阶段四后，在短候选卡基础上增加：

- 3–5 个 novelty-bearing essential claims；
- 每个 claim 的三类检索式、覆盖和 claim verdict；
- 最接近的 3–5 篇工作；
- 逐篇 APME 与六层准确差异；
- candidate verdict 及其 scope；
- 支持证据、反证证据和未覆盖来源；
- 预期独立贡献；
- 1–2 周最低成本 pilot；
- 成功、失败和不确定的量化判据；
- 负结果价值；
- 完整资源需求；
- 最大剩余风险。

## 门控卡

对 exact `candidate_version_id` 记录五维枚举、作用域、直接/反对证据、关键假设、fatal risk、可修复 weakness、缺失信息、与上游 verdict 的映射、gate transition 和晋级资格。

## 版本谱系卡

记录每个版本的 `candidate_version_id`、`parent_id`、`lineage_depth`、`version_type`（root/rescue/continuation）、所用 A/B/C 算子、改变的唯一分面、生成证据、消耗的深查槽、阶段四/五回环状态、首轮及最终 reviewer verdict、淘汰理由和禁止重复生成的近义方案。

## 检查点提交内容

### 检查点 A

- 输入与能力回显；
- 研究领域地图；
- 15–30 篇核心文献表；
- 开放问题证据分级；
- 双通道检索结果；
- 前沿边界卡；
- 覆盖限制、检索日志和预算。

### 检查点 B

- 初始候选数、去重与淘汰记录；
- 通过初筛的短候选，证据充分时目标为 12 个；
- 前沿边界卡和 `PRELIMINARY` 排雷；
- 少于 12 个时的证据原因；
- 当前预算与拟深查集合。

### 检查点 C

- 不可回收的深查槽分配；
- 父版本与 continuation 预留；
- 已深查父版本的 claim/candidate verdict；
- 五维门控卡；
- 已用和剩余预算；
- residual frontier 和待处理 fatal risks。

### 检查点 D

- 首轮五视角评审；
- rescue/continuation 版本谱系与配额；
- 各版本重跑阶段四/五结果；
- 拟推荐 exact versions 的最终只判定复核；
- Pareto 前沿、成对比较和最终决策。

## 最终报告契约

最终输出必须包含以下 13 项。它们完整覆盖 standalone Prompt 的交付要求，并把检索日志、预算和谱系合并为同一可审计工件：

1. 研究领域地图；
2. 关键开放问题及证据；
3. 12 个通过初筛的去重候选；证据不足时给实际数量和缺口，禁止凑数；
4. Top 3 exact versions 及推荐理由，每项给出 `candidate_version_id`；
5. 1 个低风险备选及其 `candidate_version_id`；
6. 前沿占位图：已占位 exact claims、局部饱和 cells、矛盾问题、有价值 residual frontiers 和无法判断区域；
7. 被淘汰的精确 formulation、verdict scope、父方向是否仍存活和后继状态；
8. Top 3 与备选的五维矩阵，包括作用域、证据和 gate transition；
9. Top 3 的 claim 级查新对照表；
10. Top 3 的最低成本 pilot、量化指标和停止条件；
11. 未解决不确定性与检索覆盖缺口；
12. 必须由领域专家确认的结论；
13. 完整检索日志、引用清单、深查预算使用和方向谱系表。

只有通过 `verdicts-and-gates.md` 推荐资格的 exact versions 才能出现在 Top 3 或备选。若不足 3 个，不得凑数。

对每个 Top 3，用一句话回答：删除“可信、审计、验证、可靠、稳健、安全”等词后，剩下的独立核心创新是什么？回答不了则撤出推荐集。

对每个淘汰版本分别用一句话回答：

- “此次判决精确否定了什么？”
- “它没有证明父方向的什么？”

若在预声明机制、假设、边界和反常范围内找不到合格后继，按实际作用域使用 `LOCAL_SUBSPACE_NO_SUPPORTED_SUCCESSOR_WITHIN_SCOPE` 或 `DIRECTION_NO_ACTIONABLE_FRONTIER_FOUND_WITHIN_SCOPE`，列明日期、语料、假设和用户约束。不得写“该方向已被做完/堵死”。

最终只提出 pilot 设计。在用户明确批准前，不执行昂贵实验、不调用外部付费资源、不租赁资源、不联系第三方。
