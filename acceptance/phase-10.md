# 阶段 10 验收报告——发布准备（本地部分）

> **结论：APPROVED_FOR_RELEASE（2026-12-14，所有者批准物料；公开发布动作仍等待所有者单独输入"确认公开发布"触发）——全部本地发布物料就绪；
> 公开动作（转公开/Release/PyPI）未执行，等待所有者单独输入"确认公开发布"。**
> 输入：阶段 09 GO（`acceptance/phase-09-final.md`）＋ 流程一/二完成
> （AUTHOR_NAME=kaigeyu `7ed9a53`；pypi environment + PyPI pending publisher，所有者截图确认）。

## 1. 交付物逐项判定

| 方案要求 | 交付物 | 判定 | 证据 |
|---|---|---|---|
| 英文 README | `README.md`：问题定位、与 gitleaks/TruffleHog 的**互补关系**（不宣称优于）、安装、30 秒示例、CLI 全参数、基线、Action、三格式输出、规则链接、隐私边界、已知局限、`--fail-on none` 警示（D11）、Honest lineage 同名区分 | PASS | 全部示例输出为实机生成存证（`acceptance/readme-*.txt/json`），无手写伪造；声称纪律核对通过（无"首个/唯一/全面优于"） |
| 中文 README | `README.zh-CN.md`：同结构全文 | PASS | 与英文版内容一致 |
| 示例可复现 | `examples/demo-project/`（.env 10 条虚构密钥 + Claude/Cursor 配置），README 引用其真实输出 | PASS | 实测扫描 20 findings（1 critical/9 high/6 medium/3 low/1 info）；已加入 `.agentsentry.toml` ignore_paths，dogfood 自扫描保持 0 findings（exit 0 实测） |
| LICENSE | MIT, Copyright (c) 2026 kaigeyu | PASS | 流程一所有者打字确认（Q1 冻结，`7ed9a53`） |
| SECURITY.md | 私密漏洞报告渠道（Security Advisory 优先）、支持版本、响应预期、范围说明（ReDoS/路径/泄漏/Action）、明确"语料虚构凭据不在范围内" | PASS | — |
| CONTRIBUTING.md | 单人维护流程：证据状态纪律、bug/rule 请求路径、PR 前置清单（lint+pytest+红线+脱敏）、发布流程指引 | PASS | — |
| CHANGELOG.md | 0.1.0 完整条目（阶段 09 已建，本轮核对） | PASS | — |
| issue 模板 | 仅 2 个轻量模板：bug_report、rule_request（rule 模板强制要求官方文档链接，呼应 P0-1） | PASS | `.github/ISSUE_TEMPLATE/` |
| 构建核对 | clean build + twine check 双制品 PASSED；wheel 27 文件：Name=agentsentry-cli、Version=0.1.0、Author=kaigeyu、Requires-Python>=3.11、LICENSE 打入；**语料/测试/文档不随包（符合 M5 设计，README/explain 已诚实声明）** | PASS | 本报告 §1 执行记录 |
| release-checklist | `docs/release-checklist.md`：公开前检查、tag 推送、私有转公开、Release、PyPI（双闸门）、发布后验证、回滚方式（含 PyPI 不可重传/yank 口径） | PASS | 逐步骤到点击路径 |

## 2. 验证记录（本轮实跑）

- 干净示例扫描：20 findings 全部为语料虚构值；exit 1（默认 high 阈值，契约正确）；
- dogfood 自扫描（含新 examples/** 忽略项）：exit 0，0 findings——**ignore_paths 特性再次实证**；
- `--help`/`scan --help`/`explain` 实机输出存证 `acceptance/readme-help.txt`、`readme-explain.txt`；
- JSON 报告 20 findings + 53 条规则元数据；SARIF 20 results + 官方 `$schema` URL + properties 证据链；
- pytest 226 passed + ruff 全过（pyproject authors 变更后复跑）。

## 3. 发布前置状态

| 项 | 状态 |
|---|---|
| AUTHOR_NAME（Q1） | ✅ kaigeyu（2026-12-14 打字确认） |
| GITHUB_OWNER（Q3） | ✅ KlldYKG |
| GitHub `pypi` environment | ✅ 所有者创建（截图确认） |
| PyPI pending publisher | ✅ 五项一致（截图确认） |
| **"确认公开发布"** | ⏳ 唯一剩余触发条件——输入后按 `docs/release-checklist.md` 执行 |
| 包名占用 | ⚠️ pending publisher **不预留** `agentsentry-cli` 名称，首次发布成功才占名——发布窗口宜早不宜迟 |

## 4. 边界声明

本轮**未执行**：仓库转公开、tag 推送、GitHub Release、PyPI 上传。tag 推送虽技术上不构成公开（私有仓库 tag 不可见），但为保持"公开动作全部后置"的纪律，一并等待触发条件。
