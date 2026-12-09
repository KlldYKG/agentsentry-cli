# differentiation.md — AgentSentry 差异化定位与 P0 契约增强

> 版本：v1.0（2026-12-09，所有者批准，随阶段 01 落入需求、Schema、CLI 契约与规则计划）
> 状态：BINDING（对 v0.1 全部文档、代码与对外文本生效）

## 1. 差异化定位（所有者批准原文）

> "不会执行被审计配置中的命令；每条 AI 配置风险判断均可追溯到官方依据；检测质量可以通过公开合成语料复现。"

三句话对应三个可验收承诺：

| 承诺 | 落点 |
|---|---|
| 不执行被审计配置中的命令 | contracts.md Detector 协议（不执行/不启动/不访问 URL）；安全测试 |
| 风险判断可追溯到官方依据 | P0-1：每条规则版本化证据元数据 + `explain` 命令 |
| 检测质量公开可复现 | P0-2：逐规则质量档案 + 公开合成语料 + 机器可读原始结果 |

**宣传纪律**：README、论文、外联帖不得使用"首个""唯一""全面优于其他工具"等未经证明的表述；与近邻工具（gitleaks 等、NandiniBhuva/agentsentry 等）只做互补性声明。

## 2. P0-1：规则证据链产品化

1. **每条 AI 配置规则**必须记录：`source_url`（官方来源）、`verified_at`（核实日期）、`verification_status`（证据状态）、`applicable_tools`（适用工具）、`applicable_versions`（适用版本范围）、`severity_rationale`（严重度理由）。
2. **证据状态四值**（冻结，见 schemas/rule-metadata.schema.json）：
   - `VERIFIED`：官方资料直接支持该字段语义和风险判断；
   - `CONSERVATIVE_ASSUMPTION`：基于官方安全原则作出的保守提示；
   - `UNVERIFIED`：字段或语义尚未核实，只能作为低置信提示；
   - `NOT_APPLICABLE`：不依赖客户端官方语义的规则（如密钥格式规则；其官方格式依据在阶段 04 单独附上）。
3. **严重度与证据状态解耦但受上限约束**：不得用"官方文档存在"替代风险等级理由。上限矩阵（模型与 Schema 双重强制）：
   - `VERIFIED` / `NOT_APPLICABLE`：critical/high/medium/low/info 均可，但 severity_rationale 必须给出风险等级理由；
   - `CONSERVATIVE_ASSUMPTION`：最高 medium（默认保守）；
   - `UNVERIFIED`：仅 info/low，**不得为 high/critical**。
4. **CI 阻断策略**（冻结，`agentsentry/failon.py` 强制 + 自动化测试）：
   - `UNVERIFIED` 发现：无论 fail-on 如何设置，**永不触发阈值失败**；
   - `CONSERVATIVE_ASSUMPTION` 发现：**默认不阻断**（保守默认；阶段 03 提供显式 opt-in 开关后可按用户意愿纳入阻断）；
   - `VERIFIED` / `NOT_APPLICABLE` 发现：按 fail-on 阈值正常参与阻断。
5. **explain 命令**：`agentsentry-cli explain RULE_ID` 输出规则的风险、证据（来源/日期/状态）、适用版本、负样本边界和修复建议。本阶段只冻结契约与 CLI 骨架（注册表未就绪时退出 2，不输出虚构解释）；阶段 05 随规则文档完整实现。
6. **报告表达**：JSON 输出的 ScanResult 携带可选 `rule_metadata` 数组；SARIF 中扩展信息放入 `properties`，不破坏 SARIF 2.1.0 标准字段（阶段 06 落实，此处冻结约束）。

## 3. P0-2：公开、逐规则、可复现的质量档案

1. 每条规则至少关联一个正样本和一个负样本（阶段 02 落地，缺样本即报警）。
2. 指标必须支持**逐规则**覆盖、漏报、误报与样本路径，不只给项目总检出率。
3. 质量结果必须包含：语料版本（corpus_version）、扫描器版本（scanner_version）、执行命令（command）、机器可读原始结果。
4. 后续 CI 必须能在规则缺样本或指标退化时失败（阶段 07 接线；阶段 02 工具实现报警输出）。
5. 所有指标仅描述公开合成语料，**不得外推为真实仓库安全保证**（00-requirements.md 口径声明）。
6. 契约与 Schema 草案：docs/corpus-contract.md + schemas/corpus-expected.schema.json；实现属阶段 02。

## 4. 暂缓项（明确不进 v0.1）

- **P1 跨文件风险链**（如"MCP server 命令 + .env 凭据 + 同仓库外联端点"的组合风险）：仅记录为 **v0.2 候选**（见 ROADMAP.md），本阶段不设计、不实现、不写入规则计划。
- 不扩大客户端数量；不增加动态扫描、LLM 解释、评分徽章或自动修复。

## 5. 证据状态词汇映射（旧标注 → 新四值）

阶段 01 初版 rule-plan.md 使用过三个临时标注，按下表映射，本文件生效后 rule-plan.md 统一使用四值：

| 旧标注 | 新状态 | 说明 |
|---|---|---|
| VERIFIED | VERIFIED | 不变 |
| PARTIAL（官方部分核实，保守提示） | CONSERVATIVE_ASSUMPTION | 基于官方安全原则的保守提示；待 U1–U6 复验后可升级 VERIFIED |
| PENDING_EVIDENCE（密钥格式规则） | NOT_APPLICABLE（+ 格式依据跟踪） | 不依赖客户端官方语义；阶段 04 仍必须逐条附官方格式依据链接与核实日期，未附依据不得进入语料 required 集合 |
