# Research Frontier Discovery

> 可安装的 Codex Skill 与独立 Prompt：用证据定位已占位的 exact claims，并寻找仍然重要、可证伪且现实可做的剩余研究前沿。

[![Prompt and docs: CC BY 4.0](https://img.shields.io/badge/Prompt%20%26%20docs-CC_BY_4.0-lightgrey.svg)](LICENSE)
[![Skill: MIT](https://img.shields.io/badge/Skill-MIT-yellow.svg)](skills/research-frontier-discovery/LICENSE)
[![Codex Skill](https://img.shields.io/badge/Codex%20Skill-research--frontier--discovery-6f42c1.svg)](skills/research-frontier-discovery/SKILL.md)
[![Prompt Language](https://img.shields.io/badge/Prompt-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-blue)](prompts/research-direction-discovery.zh-CN.md)

本项目提供两个入口：推荐使用可安装的 [`research-frontier-discovery` Codex Skill](skills/research-frontier-discovery/SKILL.md)，也可以复制跨平台的[独立中文 Prompt](prompts/research-direction-discovery.zh-CN.md)。两者实现同一套研究决策协议：证据地图、前沿边界、候选生成、新颖性反证、五维门控、独立评审和 Pareto 决策。

Skill 额外提供渐进加载、`boundary / discovery / resume` 三种运行模式、持久化检查点和确定性协议校验。它不是简单把长 Prompt 改名为 `SKILL.md`。

## 核心原则

> 科研创新必须落在独立成立的新机制、新理论、新算法、可证伪经验规律、新任务结构、新数据结构或未知因果现象上。

“可信、审计、验证、可靠、稳健、安全、可复现、统计严谨、基线复现、消融、误差分析或合规”是研究质量要求，不能单独作为论文创新点。Prompt 内置“删词测试”：删除这些包装词后，如果候选不再剩下明确、非平凡且可证伪的科学内容，就淘汰该候选。

### 论文覆盖的是 claim，不是整个方向

一篇论文只在其精确 claim、机制、设定、假设和证据边界内建立占位。发现一篇强近邻，足以淘汰与它实质相同的具体候选，但通常不足以推出整个父问题或研究方向已经关闭。Prompt 会先定位已占位部分，再对未解释机制、矛盾证据、失败边界和 regime transition 做有界的“前沿下钻”。

这条原则不会降低新颖性门槛：**一篇近邻工作不等于方向终结；方向没有终结也不等于当前点子新颖。** 只换数据集、模型、指标、应用域或实验规模的方案仍会被淘汰。后继必须有正向前沿证据、独立机制或规律、可区分预测，并从头查新。

Prompt 区分 `OCCUPANCY / RESOLUTION / FRONTIER VALUE / CONTRIBUTION / FEASIBLE`，避免把“claim 被提出”“问题被解决”“剩余前沿值得做”和“用户做得出来”混成一个判断。一般只会报告 `LOCAL_SUBSPACE_SATURATED` 或带检索范围的 `LOCAL_SUBSPACE_NO_SUPPORTED_SUCCESSOR_WITHIN_SCOPE`；只有形式化穷尽或有限空间被独立证据实质穷尽时，才允许使用 `DIRECTION_CLOSED_WITHIN_SCOPE`。

为了防止无限“找缝”，每个被占位候选最多产生 2 个 continuation 草案，全局最多 4 个，每个父候选最多 1 个进入深查，谱系深度为 1；分阶段模式下，父版本和 continuation 共用预先分配的最多 6 个深查名额。

## 它能做什么

- 把作者明确承认的开放问题、跨文献推断空白和尚未充分检索的猜想分开，并标出每篇论文的精确覆盖边界。
- 同时做最近邻检索和远距离机制检索，降低只在熟悉文献附近发散的风险。
- 先生成多样化短候选，再进行语义去重和逐 claim 的新颖性反证。
- 用 `OCCUPANCY / RESOLUTION / FRONTIER VALUE / CONTRIBUTION / FEASIBLE` 五维门控暴露不同性质的风险，不让平均分或“方向仍开放”掩盖 claim 撞车。
- 在环境支持时编排相互独立的多 Agent；不支持时采用单 Agent 分阶段隔离复核。
- 输出低成本 pilot、量化停止条件和负结果价值，而不是直接启动昂贵实验。
- 在 Skill 模式下把运行状态、检索预算、候选谱系和检查点批准写入项目工件，中断后可以从最后一个有效阶段恢复。

## 它不能做什么

- 不能证明一个想法绝对新颖，也不能保证论文录用。
- 本仓库的 Skill 与 Prompt 都不自带联网检索、论文下载、引用核验、多 Agent 或实验执行能力；Skill 只编排当前环境已有能力。
- 不能替代领域专家、正式查新、同行评审以及法律、伦理或安全审查。
- 在数据库不可访问或检索覆盖不足时，相关新颖性结论只能输出带对象前缀的 `CLAIM_INCONCLUSIVE`、`CANDIDATE_INCONCLUSIVE`、`LOCAL_SUBSPACE_INCONCLUSIVE` 或 `DIRECTION_INCONCLUSIVE`，不能用“没搜到”冒充新颖性证明。

## 七阶段工作流

| 阶段 | 目的 | 关键输出 |
| --- | --- | --- |
| 1. 证据化研究地图 | 建立领域事实基础 | 核心文献、claim cells、占位关系与证据边界 |
| 2. 双通道寻找机会 | 搜索近邻缺口与远距离机制 | 机会簇、覆盖边界、正向前沿证据 |
| 3. 多样化生成 | 避免过早押注单一路线 | 至少 12 个短候选、语义去重结果 |
| 4. 新颖性反证 | 主动寻找实质重合 | 有作用域的 claim/candidate verdict 与剩余边界 |
| 5. 五维门控 | 分离占位、解决状态、前沿价值、贡献和可行性 | 五维证据、风险与缺失信息 |
| 6. 独立审稿与演化 | 暴露致命缺陷并定向修复 | 独立评审、版本谱系、修复后候选 |
| 7. 决策 | 在多目标权衡中选方向 | Pareto 前沿、Top 3、备选和 pilot |

## 作为 Codex Skill 安装

在 Codex 中可以直接请求：

```text
请使用 $skill-installer 从 huakh/research-frontier-discovery 仓库的
skills/research-frontier-discovery 路径安装 Skill。
```

也可以手动把 [`skills/research-frontier-discovery/`](skills/research-frontier-discovery/) 完整复制到 `$CODEX_HOME/skills/research-frontier-discovery/`；没有设置 `CODEX_HOME` 时使用 `~/.codex/skills/research-frontier-discovery/`。安装后从下一轮任务调用：

```text
使用 $research-frontier-discovery，判断这篇近邻论文具体占据了哪些 claims，
父问题还有哪些有正向证据的剩余前沿。
```

```text
使用 $research-frontier-discovery，在我的资源约束下完整探索这个领域，
采用 discovery 分阶段模式。
```

Skill 自动选择三种模式：

- `boundary`：分析一篇近邻工作或一个撞车候选的占位边界；
- `discovery`：执行七阶段完整方向发现；
- `resume`：从已有 `research-frontier-runs/<run-id>/` 检查点恢复。

持久化运行可使用 Skill 自带的纯标准库控制器：

```powershell
python skills/research-frontier-discovery/scripts/runctl.py init research-frontier-runs/my-topic --topic "my topic"
python skills/research-frontier-discovery/scripts/runctl.py status research-frontier-runs/my-topic
python skills/research-frontier-discovery/scripts/runctl.py resume research-frontier-runs/my-topic
```

运行 `python skills/research-frontier-discovery/scripts/runctl.py --help` 查看检查点批准、状态迁移、预算记录和工件校验命令。通常由 Codex 代理调用这些命令，使用者不需要手动维护 JSON。

## 使用独立 Prompt

1. 打开 [`prompts/research-direction-discovery.zh-CN.md`](prompts/research-direction-discovery.zh-CN.md) 并复制完整内容。
2. 填写 `【我的输入】` 中的占位符，尤其是明确的时间预算和绝对检索截止日期。
3. 只附上你有权分享的论文、代码、数据或链接；不要提交机密材料。
4. 将 Prompt 粘贴到具备联网检索和引用核验能力的模型或 Agent 环境。
5. 推荐使用默认的“分阶段”模式，在每个检查点核对证据后再继续。

也可以先查看已泛化并移除可识别项目细节的 [`自动驾驶研究示例输入`](examples/autonomous-driving.zh-CN.md)。

## 功能一致性

Skill 与独立 Prompt 实现同一研究决策协议：11 项核心原则、七阶段工作流、A–D 检查点、六层覆盖模型、作用域化 verdict、五维门控、检索预算、rescue/continuation 配额及最终输出契约必须一致。

Skill 通过按需加载 references 降低上下文占用，因此不要求两种入口逐字生成相同措辞或候选列表，但不得改变判决语义、晋级条件、预算或停止条件。仓库使用自动化 parity 检查核对正式枚举、核心不变量、阶段和引用链接。

### 预期交互

- 首次运行可能先返回最多 5 个澄清问题；回答后再开始检索。
- 检查点 A 后，纠正文献地图，或回复“批准进入阶段三”。
- 检查点 B 后，从候选中选择最多 6 个进入深查，或要求补充某类候选。
- 检查点 C 后，核对五维门控、查新证据与 continuation 预留预算，再回复“批准进入最终评审”。
- 检查点 D 按“阶段六首轮评审 → 配额内生成 rescue/continuation → 按类型重查/重验 → 阶段六对所有拟推荐 exact versions 做五视角只判定复核 → 阶段七”执行一次有界回环。
- 完整扫描模式也会保留检查点标题；如果预算不足，会停在最后一个完整检查点并列出未完成工作。

## 输入字段

| 字段 | 建议写法 |
| --- | --- |
| 研究领域 | 给出边界，不只写一个宽泛学科名 |
| 具体兴趣或问题 | 写出观察、痛点、机制猜想或已有失败现象 |
| 知识与技能 | 区分熟练、可学习和暂不具备的能力 |
| 已有资产 | 仅提供有权使用的论文、代码、数据或初步结果 |
| 保密边界 | 标明材料保密等级、第三方 API 权限和输出复述权限 |
| 资源约束 | 写明数据权限、设备、算力、经费和伦理限制 |
| 可投入时间 | 使用具体周数或人月，不写“无限制” |
| 投稿目标 | 会议、期刊或其他成果形态，可为空 |
| 排除方向 | 写明不希望重复的范式及原因 |
| 检索截止日期 | 使用 `YYYY-MM-DD`，避免“今天”“最近”等相对日期 |
| 执行模式 | 推荐 `分阶段`；资源充分时可选择 `完整扫描` |
| 检索预算 | 可指定全局机会簇、精读论文、query 总数及每簇/每 claim 上限；默认有界执行 |

## 运行要求与降级行为

理想环境应能访问 arXiv、Semantic Scholar、OpenAlex、Crossref、官方会议论文集和论文主页。运行前，模型必须声明实际可用的工具、数据库和截止日期。任何来源无法访问时都要记录覆盖缺口；无法核验的标题、作者、年份、DOI、arXiv ID 或链接不得补写。

多 Agent 不是必需条件。单 Agent 环境应冻结上游输出并显式标记角色切换，以“文献侦察 → 初步边界 → 发散 → 反证 → 后验边界/continuation → 可行性 → 五轮敌意审稿”的顺序复核；平台支持独立上下文或子任务时再进行上下文隔离。所有阶段原始判断都应保留到最终汇总。

## 你会得到什么

最终交付包括研究地图、开放问题证据、去重候选、Top 3、低风险备选、前沿占位图、精确版本淘汰理由、父方向存活状态、claim 级查新表、量化 pilot 与停止条件、未解决不确定性、专家确认项，以及检索日志和方向谱系表。完整契约见主 Prompt 的 [`阶段七：决策`](prompts/research-direction-discovery.zh-CN.md#阶段七决策)。

## 核心仓库结构

```text
.
├── skills/
│   └── research-frontier-discovery/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       ├── references/
│       ├── scripts/
│       └── LICENSE
├── prompts/
│   └── research-direction-discovery.zh-CN.md
├── examples/
│   └── autonomous-driving.zh-CN.md
├── tests/
├── tools/
├── CHANGELOG.md
├── CONTRIBUTING.md
├── .gitattributes
├── .gitignore
├── LICENSE
└── README.md
```

## 已知限制

- 文献覆盖受数据库、访问权限、查询设计和截止日期影响。
- 大模型可能遗漏近邻工作、误读论文或虚构引用；所有关键结论都要回到原始论文核验。
- APME（Application / Purpose / Mechanism / Evaluation）相似性分析是结构化比较工具，不是法律意义上的专利或版权判断。
- Prompt 会增加研究筛选的纪律性，但不能替代真实实验结果。

## 贡献

欢迎通过 Issue 提交缺失的检索策略、失败案例或改进建议。修改 Skill、协议或独立 Prompt 前请阅读 [`CONTRIBUTING.md`](CONTRIBUTING.md)，并避免在 Issue 或 PR 中上传未公开论文、私有数据、凭据和内部路径。

## 许可证

- [`skills/research-frontier-discovery/`](skills/research-frontier-discovery/) 目录中的 Skill 包采用 [MIT License](skills/research-frontier-discovery/LICENSE)。
- 独立 Prompt、示例及仓库中未另行声明的文档采用 [CC BY 4.0](LICENSE)。

你可以复制、修改和分发相应内容；请分别遵循目标文件所适用的许可证。

## Prompt 与文档署名

CC BY 4.0 内容允许复制、修改和商业使用，但需要注明来源、链接许可证，并说明是否做过修改。

建议署名（未修改时）：

```text
Research Frontier Discovery, by huakh.
Source: https://github.com/huakh/research-frontier-discovery
License: https://creativecommons.org/licenses/by/4.0/
Changes: none.
```

若发布修改版，将最后一行替换为 `Changes: modified by <name> on <YYYY-MM-DD>; <summary>.`

© 2026 huakh
