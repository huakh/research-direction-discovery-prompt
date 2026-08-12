# Changelog

本项目遵循 [Semantic Versioning](https://semver.org/) 记录公开版本：MAJOR 表示输入字段、阶段语义或输出契约存在不兼容变化；MINOR 表示向后兼容的新规则或示例；PATCH 表示不改变语义的措辞、错字或链接修正。

## [Unreleased]

### Added

- 可安装的 `research-frontier-discovery` Codex Skill，提供 `boundary / discovery / resume` 三种模式。
- 渐进加载的创新规则、工作流、检索证据、作用域化判决、角色降级和工件契约 references。
- 持久化运行状态、检查点批准、预算守恒、工件校验与协议一致性测试。
- Skill 子目录的 MIT 许可证；独立 Prompt、示例与仓库文档继续使用 CC BY 4.0。

### Changed

- 项目正式名称与仓库 slug 更新为 `research-frontier-discovery`，定位升级为“可安装 Skill + 独立 Prompt”。

## [2.0.0] - 2026-08-12

### Added

- 有限占位、粒度守恒与前沿下钻原则，禁止从单篇近邻论文无证据上推整个方向关闭。
- Direction / Problem / Claim / Mechanism / Setting / Evidence boundary 六层覆盖模型。
- 前沿边界分析员、前沿占位图和有界 continuation 谱系。
- `OCCUPANCY / RESOLUTION / FRONTIER VALUE / CONTRIBUTION / FEASIBLE` 五维门控。

### Changed

- 将无作用域的新颖性结论替换为 claim、候选版本、局部空间和方向级的分层 verdict。
- 阶段四要求对部分重合后的残余命题重新查新；阶段六严格区分 rescue 与 continuation。
- 最终输出增加证据边界、父方向存活状态和方向谱系表。

## [1.0.0] - 2026-07-18

### Added

- 首个公开版中文研究方向探索 Prompt。
- 七阶段证据地图、机会发现、候选生成、新颖性反证、可行性门控、独立评审与 Pareto 决策流程。
- 多 Agent 角色隔离与单 Agent 降级方案。
- 分阶段执行检查点、检索日志和失败状态。
- 参数化、脱敏的自动驾驶研究示例。
- CC BY 4.0 许可证与贡献指南。
