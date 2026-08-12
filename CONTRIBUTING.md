# Contributing

感谢你改进这个研究前沿发现 Skill、协议或独立 Prompt。为了让修改可检查、可复用，请遵循以下约定。

## 提交改动前

1. 对结构性修改先开 Issue，说明要解决的具体失败模式。
2. 说明改动影响的阶段、预期行为和可能副作用。
3. 提供最小的修改前/修改后示例；不要把一次模型输出当作普遍证据。
4. 新增检索规则时，说明适用数据库、查询限制和失败时的降级行为。
5. 不要把可信、审计、验证、可靠、稳健、安全、可复现或合规本身包装成创新卖点。

## 最短贡献流程

1. Fork 仓库并从 `main` 创建描述性分支，例如 `fix/checkpoint-wording`。
2. 修改最少必要文件，并按下方清单自检。
3. 提交简短 commit；不要把本地附件、模型输出或研究数据加入 Git。
4. 创建 Pull Request，标题使用 `fix:`、`docs:` 或 `feat:` 前缀，并在正文说明失败模式、修改范围和验证方法。
5. 如果改动会改变输入、阶段语义或输出契约，在 PR 中明确标注兼容性影响。

## Pull Request 检查清单

- [ ] Prompt 中没有 API key、token、密码、内部 URL、私人路径或未授权材料。
- [ ] 示例不包含真实个人研究计划、未发表结果或可识别的资源信息。
- [ ] 所有日期均为 `YYYY-MM-DD`，没有依赖“今天”的模糊表达。
- [ ] 新增引用已经核验标题、作者、年份、标识符和链接。
- [ ] Markdown 标题、表格、相对链接和代码块可以正常渲染。
- [ ] 修改保留 claim/candidate/local-subspace/direction 四级作用域 verdict，未引入裸 `NOT NOVEL`、裸 `INCONCLUSIVE` 或 `PROVEN NOVEL`。
- [ ] 修改通过“删词测试”，没有把基础研究纪律误当作科学贡献。
- [ ] `SKILL.md`、references 与独立 Prompt 的核心不变量、枚举映射、预算和输出契约保持一致。
- [ ] Skill 变更通过官方 `quick_validate.py`、`python tools/check_protocol_parity.py` 和 `python -m unittest discover -s tests -v`。
- [ ] README、示例、Skill 和独立 Prompt 的字段保持一致。

## 隐私与版权

不要在 Issue、Discussion 或 Pull Request 中上传未公开论文、评审意见、内部代码、私有数据、服务器路径、凭据或受保密协议约束的信息。优先使用最小化、虚构或公开可核验的示例。

你必须有权提交所贡献的内容。提交贡献即表示你同意该贡献按照目标路径适用的许可证发布：Skill 子目录使用 [MIT](skills/research-frontier-discovery/LICENSE)，其他未另行声明内容使用 [CC BY 4.0](LICENSE)。

## 风格

- 使用清晰、可执行、可证伪的规则，避免空泛口号。
- 区分事实、推断和猜想；给检索失败保留明确状态。
- 优先修复真实失败模式，不为增加流程复杂度而增加步骤。
- 中文文档使用 UTF-8，Markdown 文件使用 LF 换行。
