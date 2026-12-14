# secrets.md — 密钥规则文档（阶段 04）

> 每条规则：风险、虚构示例、误报边界、修复建议与官方依据。**所有示例值均为明确无效的虚构字符串。**
> 证据核实日期：2026-12-09（机器可读链见 detectors/secrets `evidence_table()`；corpus 指标：`acceptance/secrets-metrics.json`，检出率 100%、负样本误报率 0%，口径=公开合成语料，不外推真实仓库）。
> 通用范围声明：GENERIC_*/高熵兜底仅作用于 AI 配置、`.env*`、提示词/Skill 文件（契约 §1 限制），不对全仓库任意文本做熵扫描。

| rule_id | 风险 | 虚构示例 | 误报边界（不触发） | 修复建议 | 官方依据（2026-12-09） |
|---|---|---|---|---|---|
| SECRETS_AWS_ACCESS_KEY_ID | 云访问密钥 ID（长期 AKIA / 临时 ASIA），可与 secret 配对完全操作云资源 | `AKIAIOSFODNN7EXAMPLE`、`ASIAIOSFODNN7EXAMPLE` | `${VAR}`、`<占位符>`、注释提及 AKIA/ASIA、长度≠20（v0.2 起含 ASIA，RM-2） | 撤销轮换，改 IAM 角色或密钥管理器 | AWS IAM UserGuide（官方确认 20 字符格式） |
| SECRETS_AWS_SECRET_ACCESS_KEY | 40 位账户级秘密密钥 | `wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY` | `${VAR}`、键名语义缺失、长度≠40 | 立即轮换并审计云日志 | 同上（官方确认 40 字符） |
| SECRETS_GITHUB_TOKEN | 仓库/组织读写凭据 | `ghp_`+36 位、`github_pat_`+22_59 | `${VAR}`、注释、`ghp_SHORT` 过短 | 撤销重建，最小权限 | GitHub credential types（官方前缀表） |
| SECRETS_GITLAB_PAT | 仓库/registry 访问 | `glpat-`+20 位 | `${VAR}`、注释、前缀后不足 20 位 | 撤销重建 | GitLab token overview（官方前缀表） |
| SECRETS_SLACK_BOT_TOKEN | 工作区消息读写 | `xoxb-123456789-123456789-…24位` | `${VAR}`、注释、段长不符 | 撤销轮换 | Slack token types（官方） |
| SECRETS_SLACK_APP_TOKEN | 应用级 socket 凭据 | `xapp-1-A00000000-1111111111-…24位` | `${VAR}`、段数/段长不符 | 撤销重建 | 同上 |
| SECRETS_OPENAI_API_KEY | 计费 API 与组织资源 | `sk-proj-`+48 位 | `${VAR}`、`sk-EXAMPLE`、sk-ant-/sk-or-v1-（各自规则负责） | 撤销重建 + 用量上限 | OpenAI API auth 文档 |
| SECRETS_ANTHROPIC_API_KEY | 计费 API | `sk-ant-api03-…` | `sk-ant-EXAMPLE`、`${VAR}` | 撤销重建 | Anthropic getting-started |
| SECRETS_GOOGLE_API_KEY | 云服务 API 访问 | `AIza`+35 位 | `${VAR}`、注释、长度不符 | 轮换 + 来源限制 | Google cloud API keys 文档 |
| SECRETS_HUGGINGFACE_TOKEN | 模型/私有仓库访问 | `hf_`+34 位 | `${VAR}`、注释 | 撤销重建 | HF security tokens |
| SECRETS_OPENROUTER_API_KEY | 多模型计费代理 | `sk-or-v1-`+64 位 | `${VAR}`、长度不符 | 撤销重建 | OpenRouter docs |
| SECRETS_STRIPE_SECRET_KEY | 支付账户操作 | `sk_test_`+24 位 | `sk_test_EXAMPLE`、注释、pk_（publishable 不扫） | 轮换 + 最小权限 | Stripe keys 文档 |
| SECRETS_SENDGRID_API_KEY | 邮件发送（钓鱼滥用） | `SG.`+22+`.`+43 | `${VAR}`、注释、两段长度不符 | 撤销重建 | Twilio SendGrid API keys |
| SECRETS_TWILIO_API_KEY | 短信/语音账户操作 | `TWILIO_API_KEY=SK`+32hex | 无 api_key 键名上下文的行（如 runbook 提及）、大小写变体不符 | 撤销重建 | Twilio API keys |
| SECRETS_NPM_TOKEN | 任意发包（供应链） | `npm_`+36 位 | `${VAR}`、.npmrc 注释 | 撤销重建 + 2FA | npm access tokens 文档 |
| SECRETS_PYPI_TOKEN | 任意发包（供应链） | `pypi-`+62 位 | `${VAR}`、注释 | 撤销重建 + 可信发布 | PyPI API tokens help |
| SECRETS_MONGODB_SRV_URI | 数据库完整凭据 | `mongodb+srv://user:pass@host/db` | 无凭据连接串、`${VAR}` | 密钥管理器 + 网络隔离 | MongoDB connection string |
| SECRETS_POSTGRES_URI | 数据库完整凭据 | `postgres://user:pass@host/db` | 无凭据 URI（host:port 无 @）、`${VAR}` | 同上 | PostgreSQL libpq 文档 |
| SECRETS_MYSQL_URI | 数据库完整凭据 | `mysql://user:pass@host/db` | 同上 | 同上 | MySQL URI 文档 |
| SECRETS_PRIVATE_KEY_BLOCK | 私钥本体即最高价值凭据 | `-----BEGIN PRIVATE KEY-----` | PUBLIC KEY 块、正文注释提及 | 轮换密钥对；**只报头部，不读正文** | RFC 7468 |
| SECRETS_JWT | 长期会话/服务凭据 | `eyJ…eyJ…签名段` | 两段无签名头、注释 | 作废会话、缩短有效期 | RFC 7519 |
| SECRETS_GENERIC_API_KEY | 语义明确的 API 凭据赋值 | `API_KEY=0123…`（≥16 位） | `${VAR}`、`<>` 占位、空值、注释、以已知厂商前缀开头的值、含 example/placeholder 等、范围外文件（.py 等） | 按服务方轮换 | 受限通用规则（rule-plan §1） |
| SECRETS_GENERIC_TOKEN | 语义较宽的 token 赋值 | `AUTH_TOKEN=…`（≥12 位） | 同上 + `\btoken` 词边界要求 | 按服务方轮换 | 同上 |
| SECRETS_GENERIC_PASSWORD | 口令赋值 | `DB_PASSWORD=…`（≥6 位） | `${VAR}`、`<>`、空值、范围外文件 | 密钥管理器 | 同上 |
| SECRETS_HIGH_ENTROPY_ASSIGNMENT | 未识别格式的高熵凭据兜底 | `SIGNING_SECRET=j9Xk2LpQw8…`（熵≥4.0、≥3 字符类、≥28 位） | `${VAR}`、`<>`、单一字符类（如纯小写）、纯 hex≥32（哈希）、低熵重复串、占位词、范围外文件 | 人工确认后按服务方轮换 | 受限兜底设计（CONSERVATIVE_ASSUMPTION） |

## 实现保证（测试背书）

1. **全量脱敏**：所有 Finding `evidence=<redacted>`，匹配值不进 message/warning（tests/test_secrets.py）；
2. **私钥只报头部**：正文行不产生发现、不进入任何输出；
3. **防灾难性正则**：长输入（~560KB、50 个真 token）检测 <5s；
4. **已知误报边界**：每条规则的负样本即边界清单；当前语料负样本误报率 0%；
5. **v0.1 局限的处置（v0.2，RM-1..RM-3，见 docs/roadmap-v0.2.md）**：ASIA 前缀已收录（RM-2）；GitHub Actions 临时 token 经实证**本就被 `ghp_` 系规则覆盖**（`ghs_`/`ghu_`+36 位字母数字，RM-1 为前提勘误并补回归样本）；连接串 `user:pass@host` 含 `@` 密码经实证本就完整匹配，真实缺口是 `user@host` 无密码形态，已收录（RM-3）。
