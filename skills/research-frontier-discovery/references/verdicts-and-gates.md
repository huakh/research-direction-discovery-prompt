# 作用域化判决与五维门控

## 何时读取

执行初筛、claim 级查新、候选聚合、局部或方向状态判断、五维门控、Pareto 决策或输出淘汰理由时读取。只使用本文件规定的枚举；禁止创造无作用域的 `NOVEL`、`NOT NOVEL`、`SATURATED` 或 `INCONCLUSIVE`。

## 判决通用字段

每个 verdict 必须包含：

- `object_type` 和对象 ID；
- 层级：Direction / Problem / Claim / Mechanism / Setting / Evidence boundary；
- verdict 枚举；
- scope：检索截止日期、实际覆盖语料、用户约束、假设和 setting；
- 候选原句级 claim；
- 先验对应 claim；
- 机制关系；
- setting 关系；
- evidence boundary；
- 支持证据和反对证据；
- 关键未知项；
- **不能推出的上层结论**。

禁止裸 `NOT NOVEL`，禁止把 claim 级判决直接聚合到 problem 或 direction。

## 初步关系

检查点 B 的轻量排雷只允许：

- `PRELIM_CLAIM_LIKELY_OCCUPIED`
- `PRELIM_CLAIM_PARTIAL_OVERLAP`
- `PRELIM_ADJACENT_ONLY`
- `PRELIM_INCONCLUSIVE`

初步关系不是正式新颖性 verdict，不能替代阶段四查新，也不能输出无作用域的“方向撞车”。

## Claim 级 verdict

- `CLAIM_ESSENTIAL_OCCUPIED`：精确核心 claim 被先验工作实质涵盖。
- `CLAIM_PARTIAL_MATERIAL_OVERLAP`：一个原子 claim 仅部分被涵盖。
- `CLAIM_NO_MATERIAL_OVERLAP_FOUND`：截至指定日期，在实际检索语料内未发现实质重合。
- `CLAIM_INCONCLUSIVE`：检索覆盖或证据不足。

`CLAIM_NO_MATERIAL_OVERLAP_FOUND` 是有限检索结论，不是 `PROVEN NOVEL`。

## Candidate 级 verdict

- `CANDIDATE_NOT_NOVEL_AS_SPECIFIED`：全部 novelty-bearing essential claims，以及它们的组合关系、交互机制、关键假设和完整 formulation，已被同一先验方案或可证明等价的先验方案实质覆盖。
- `CANDIDATE_PARTIALLY_COVERED`：只有部分 claims 或组件分别已知，完整关系结构未被覆盖。
- `CANDIDATE_NO_MATERIAL_OVERLAP_FOUND`：截至指定日期，在实际检索语料内未发现候选完整 formulation 的实质重合。
- `CANDIDATE_INCONCLUSIVE`：检索覆盖或证据不足。

多篇互不关联论文分别覆盖组件时，不得拼图式上推为 `CANDIDATE_NOT_NOVEL_AS_SPECIFIED`。最多判为 `CANDIDATE_PARTIALLY_COVERED`，再由 `CONTRIBUTION` 判断其组合是否产生不能由组件单独推出的新机制、新规律或新任务结构。平凡组合可以因贡献不足淘汰，但不能伪称完整候选已被一篇工作做过。

`CLAIM_PARTIAL_MATERIAL_OVERLAP` 或 `CANDIDATE_PARTIALLY_COVERED` 不能原样晋级，也不能关闭父方向。剥离占位部分并记录 residual frontier；只有满足 continuation 的正向证据、版本和预算要求时，才能建立新的独立版本。新版本从头执行阶段四和阶段五。

## 局部子空间状态

前沿边界卡必须使用：

- `LOCAL_SUBSPACE_ACTIVE_FRONTIER`
- `LOCAL_SUBSPACE_SATURATED`
- `LOCAL_SUBSPACE_NO_SUPPORTED_SUCCESSOR_WITHIN_SCOPE`
- `LOCAL_SUBSPACE_INCONCLUSIVE`

`LOCAL_SUBSPACE_SATURATED` 只表示明确定义的局部 claim cell 已被实质覆盖，不能改写为方向关闭。检索预算耗尽、来源不可访问或缺少正向证据时使用 `LOCAL_SUBSPACE_INCONCLUSIVE`，不能使用饱和或无后继。

`LOCAL_SUBSPACE_NO_SUPPORTED_SUCCESSOR_WITHIN_SCOPE` 只表示：在已声明机制、假设、边界、反常现象、日期、语料和用户约束内，未找到达到正向证据门槛的可行动后继；不能推出未来不存在后继。

## Direction 状态

默认只允许：

- `DIRECTION_ACTIVE_FRONTIER_FOUND`
- `DIRECTION_NO_ACTIONABLE_FRONTIER_FOUND_WITHIN_SCOPE`
- `DIRECTION_INCONCLUSIVE`

只有形式化穷尽且覆盖全部允许假设的不可能性结果，或明确定义的有限空间被多项独立证据实质穷尽时，才允许 `DIRECTION_CLOSED_WITHIN_SCOPE`。必须写清完整 scope、穷尽逻辑和独立证据。标题、领域共识、单篇论文、单一负结果或预算耗尽均不足以支持方向关闭。

## 五维门控

对每个完成深查的 exact `candidate_version_id` 分别判断：

1. `OCCUPANCY`：`UNOCCUPIED / PARTIAL / OCCUPIED / INCONCLUSIVE`
2. `RESOLUTION`：`SUPPORTED / REFUTED / CONFLICTED / UNRESOLVED / INCONCLUSIVE`
3. `FRONTIER VALUE`：`PASS / FAIL / INCONCLUSIVE`（机器可读键使用 `frontier_value`）
4. `CONTRIBUTION`：`PASS / FAIL / INCONCLUSIVE`
5. `FEASIBLE`：`PASS / FAIL / INCONCLUSIVE`

每个维度必须输出：枚举、作用域、直接证据、反对证据、关键假设、fatal risk、可修复 weakness 和缺失信息。

### OCCUPANCY 固定映射

| 上游 verdict | OCCUPANCY |
|---|---|
| `CANDIDATE_NOT_NOVEL_AS_SPECIFIED` | `OCCUPIED` |
| `CANDIDATE_PARTIALLY_COVERED` | `PARTIAL` |
| `CANDIDATE_NO_MATERIAL_OVERLAP_FOUND` | `UNOCCUPIED` |
| `CANDIDATE_INCONCLUSIVE` | `INCONCLUSIVE` |
| `CLAIM_ESSENTIAL_OCCUPIED` | `OCCUPIED` |
| `CLAIM_PARTIAL_MATERIAL_OVERLAP` | `PARTIAL` |
| `CLAIM_NO_MATERIAL_OVERLAP_FOUND` | `UNOCCUPIED` |
| `CLAIM_INCONCLUSIVE` | `INCONCLUSIVE` |

禁止输出与上游 verdict 矛盾的门控值。

### 五维语义

- `OCCUPANCY` 判断 formulation 或 claim 是否被先验工作占位。
- `RESOLUTION` 判断该科学命题在证据边界内是否已被支持、反驳、存在冲突或仍未解决。它不能替代占位判断。
- `FRONTIER VALUE` 判断残余前沿是否重要、独立、机制化且可证伪。
- `CONTRIBUTION` 判断是否有真实科学贡献，而不是排列组合、包装或基础质量工作。
- `FEASIBLE` 根据用户的数据、算力、时间、经费、伦理和技能约束判断能否完成。

## 晋级和淘汰规则

- `OCCUPANCY=OCCUPIED` 时，当前 exact version 不得原样晋级。
- `FRONTIER VALUE / CONTRIBUTION / FEASIBLE` 任一为 `FAIL` 时，当前 exact version 不得原样晋级。
- 任一关键维度为 `INCONCLUSIVE` 时，不得进入 Top 3 强推荐或低风险备选，只能列为待核验项。
- 尚未改写的 `CANDIDATE_PARTIALLY_COVERED` 不得推荐。
- 任何未解决 fatal risk 都不得通过平均分、方向价值或其他维度抵消。
- 父方向活跃不能救回失败的 exact version。
- 方向重要或问题未解决不能救回 `CONTRIBUTION=FAIL`。

## Pareto 决策

只允许完成相应查新、门控和最终五视角复核的 exact `candidate_version_id` 进入候选集。按 Novelty / Validity / Importance / Feasibility / Cost 建立 Pareto 前沿，再做成对比较；禁止只按单一总分排序。

以下版本不得进入 Pareto 推荐集、Top 3 或低风险备选：

- `CANDIDATE_NOT_NOVEL_AS_SPECIFIED`；
- 未改写的 `CANDIDATE_PARTIALLY_COVERED`；
- 后三门任一 `FAIL`；
- 未解决 fatal risk；
- 任一关键维度 `INCONCLUSIVE`；
- 未完成要求的阶段四、阶段五或最终只判定复核。

`INCONCLUSIVE` 版本只能单列为待核验项，不得作为任何形式的推荐。
