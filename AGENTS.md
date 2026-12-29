# AGENTS.md

本文件供打开本仓库干活的 AI Agent / IDE 工作台自动阅读。

## 本项目能做什么

把本校 AI 对话框的私有 SSE 接口在本地封装成 OpenAI 兼容的 `/v1/chat/completions`。实测模型为 qwen3.8-max（由 `usage.model_name` 实锤）。

A 侧（AI辅导员 / 云犀OS）与 B 侧（AI办事助手 / WisAgent）并列，各自独立代码文件与端口：A 侧 `proxy.py` 绑 `127.0.0.1:8000`，B 侧 `proxy_b.py` 绑 `127.0.0.1:8001`。A、B 各自校验本人自定的本地密钥（`LOCAL_API_KEY` / `B_LOCAL_API_KEY`）。A、B 可在开启开关后把本机 Harness 的工具指令翻译为 `tool_calls`。

已实现端点：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康检查 |
| GET | `/v1/models` | 静态返回模型列表 |
| POST | `/v1/chat/completions` | 流式与非流式 |

流式响应：上游 SSE 帧逐条翻译为标准 `chat.completion.chunk`，收尾补发 `data: [DONE]`。
非流式响应：本地攒包所有 `content` 帧，收到 `done` 后一次性返回完整 `chat.completion` 对象。
`usage` 字段（`prompt_tokens` / `completion_tokens` / `total_tokens`）从上游原样透传。
`system` message 拼入 content 前缀。多轮上下文由服务端 `session_id` 维护。

## 仓库结构

| 文件 | 说明 |
|---|---|
| `proxy.py` | A 侧 FastAPI 应用，端口 8000 |
| `proxy_b.py` | B 侧 FastAPI 应用，端口 8001 |
| `README.md` | 中文项目说明 |
| `README.en.md` | 英文项目说明 |
| `AGENTS.md` | 本文件 |
| `docs/API.md` | A 侧 API 参考 |
| `docs/API_B.md` | B 侧 API 参考 |
| `docs/INSTANCE.md` | 实例 A：云犀托管实例实测配置 |
| `docs/INSTANCE_B.md` | 实例 B：金智 wisedu 编排实例实测配置 |
| `docs/ANALYSIS.md` | 接口逆向分析记录 |
| `docs/SELF_SERVE_ACCESS.md` | 自助凭证获取流程 |
| `docs/DEVELOP_ACCESS.md` | 平台接入面与权限层探测记录 |
| `docs/PERSONA_RESET.md` | 人设字段与注入链验证 |
| `requirements.txt` | Python 依赖 |
| `.env.example` | 环境变量模板 |
| `.gitignore` | Git 忽略规则 |
| `LICENSE` | MIT 许可 |

## 运行方式

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # .env 由 AI 工作台自动填写，无需手动编辑
set -a && source .env && set +a
uvicorn proxy:app --host 127.0.0.1 --port 8000
```

B 侧启动：

```bash
uvicorn proxy_b:app --host 127.0.0.1 --port 8001
```

### 调用示例

A 侧（端口 8000）：

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="<your_local_api_key>")
for chunk in client.chat.completions.create(
    model="qwen3.8-max",
    messages=[{"role": "user", "content": "你好"}],
    stream=True,
):
    print(chunk.choices[0].delta.content or "", end="", flush=True)
```

B 侧（端口 8001）：

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8001/v1", api_key="<your_local_api_key>")
for chunk in client.chat.completions.create(
    model="<your_local_model_name>",
    messages=[{"role": "user", "content": "你好"}],
    stream=True,
):
    print(chunk.choices[0].delta.content or "", end="", flush=True)
```

`api_key` 填本人 `.env` 里自己定的那把（A 侧 `LOCAL_API_KEY`，B 侧 `B_LOCAL_API_KEY`），客户端与服务端两边一致。

A 侧 Agent Harness：

```bash
export OPENAI_BASE_URL=http://127.0.0.1:8000/v1
export OPENAI_API_KEY=<your_local_api_key>
export OPENAI_MODEL=qwen3.8-max
```

B 侧 Agent Harness：

```bash
export OPENAI_BASE_URL=http://127.0.0.1:8001/v1
export OPENAI_API_KEY=<your_local_api_key>
export OPENAI_MODEL=<your_local_model_name>
```

## 环境变量约定

| 变量 | 必填 | 说明 |
|---|---|---|
| `UPSTREAM_BASE` | 是 | 平台入口地址 |
| `APP_ID` | 是 | 智能体/应用 id |
| `SESSION_ID` | 是 | 会话 id |
| `COOKIE` | 是 | 登录态 cookie |
| `MODEL_ID` | 否 | A 侧对外展示名，默认 `qwen3.8-max` |
| `LOCAL_API_KEY` | 是 | A 侧本人自定的本地密钥 |
| `PORT` | 否 | A 侧端口，默认 `8000` |
| `TOOL_BRIDGE_ENABLED` | 否 | A 侧工具指令翻译开关，默认关闭 |
| `B_UPSTREAM_BASE` | 是 | B 侧平台入口地址 |
| `B_APP_CODE` | 是 | B 侧应用编码 |
| `B_TOKEN` | 是 | B 侧 Bearer token |
| `B_MODEL_ID` | 否 | B 侧对外展示名，默认 `qwen3.8-max` |
| `B_LOCAL_API_KEY` | 是 | B 侧本人自定的本地密钥 |
| `B_PORT` | 否 | B 侧端口，默认 `8001` |
| `B_TOOL_BRIDGE_ENABLED` | 否 | B 侧工具指令翻译开关，默认关闭 |

`.env` 已被 `.gitignore` 排除。凭据只在本地 `.env` 使用，不回显到对话、不写入文档、不提交 git。详见 [docs/API.md](docs/API.md#环境变量)。

## 实测配置摘要

实测模型 qwen3.8-max；单轮 prompt_tokens 7933、completion_tokens 280、total_tokens 8213；duration 6004ms。详细技术配置见 [docs/INSTANCE.md](docs/INSTANCE.md)。

## 改动约定

改动范围仅限文档时，不要修改 `proxy.py` 与 `proxy_b.py`。这两个是代码文件，功能行为以它们为准。

## 可复现验证清单

启动服务后逐条执行，全部通过即确认封装正常工作。

| # | 命令 | 期望返回 | 判过标准 |
|---|---|---|---|
| 1 | `curl http://127.0.0.1:8000/health` | `{"ok":true,"configured":true}` | `ok` 与 `configured` 均为 `true` |
| 2 | `curl http://127.0.0.1:8000/v1/models` | 模型列表 JSON | 列表含 `qwen3.8-max` |
| 3 | `POST /v1/chat/completions`（`stream:true`） | SSE 流 | 收到逐块 `choices[0].delta.content` chunk、`finish_reason:"stop"` 收尾 chunk、`usage`、最后 `data: [DONE]` |
| 4 | `POST /v1/chat/completions`（`stream:false`） | 完整 JSON | 返回 `chat.completion` 对象，含 `choices[0].message.content` 与 `usage` |
| 5 | `POST /v1/chat/completions`（`messages:[]`） | 200 空 `chat.completion` | 状态为 200、`choices[0].message.content` 为空 |
| 6 | 复核 [docs/INSTANCE.md](docs/INSTANCE.md) | — | `usage.model_name` 仍为 `qwen3.8-max`、SSE 三段式帧结构未变 |

全部通过后简短回报结果；某条失败只说明是哪条与实际返回，不改动 `proxy.py`；整个自检只发一条探针消息，不高频调用。

## B 侧可复现验证清单

启动 B 侧服务后逐条执行，全部通过即确认封装正常工作。

| # | 命令 | 期望返回 | 判过标准 |
|---|---|---|---|
| 1 | `curl http://127.0.0.1:8001/health` | `{"ok":true,"configured":true}` | `ok` 与 `configured` 均为 `true` |
| 2 | `curl http://127.0.0.1:8001/v1/models` | 模型列表 JSON | 列表含 `B_MODEL_ID` |
| 3 | `POST /v1/chat/completions`（`stream:true`） | SSE 流 | 收到逐块 `choices[0].delta.content` chunk、`finish_reason:"stop"` 收尾 chunk、`usage`、最后 `data: [DONE]` |
| 4 | `POST /v1/chat/completions`（`stream:false`） | 完整 JSON | 返回 `chat.completion` 对象，含 `choices[0].message.content` 与 `usage` |
| 5 | `POST /v1/chat/completions`（`messages:[]`） | 400 | `error.type` 为 `invalid_request_error` |
| 6 | 复核 [docs/INSTANCE_B.md](docs/INSTANCE_B.md) | — | `message_end.metadata.usage` 帧结构未变、SSE event 名在 JSON 内 |

## 工具桥接验证

开关 `TOOL_BRIDGE_ENABLED` / `B_TOOL_BRIDGE_ENABLED` 开启后逐条执行：

| # | 命令 | 期望返回 | 判过标准 |
|---|---|---|---|
| 1 | `curl http://127.0.0.1:8000/health`（A）/ `curl http://127.0.0.1:8001/health`（B） | `{"ok":true,"configured":true}` | 开关开启后 `configured` 仍为 `true` |
| 2 | `POST /v1/chat/completions`（`stream:false`，带 `tools`） | `chat.completion` 对象 | 含 `choices[0].message.tool_calls` 与 `finish_reason:"tool_calls"` |
| 3 | `POST /v1/chat/completions`（`stream:true`，带 `tools`） | SSE 流 | 收到 `delta.tool_calls` chunk、C、`finish_reason:"tool_calls"` 收尾 chunk、`data: [DONE]` |
| 4 | 回传 `tool` 结果后多轮 `POST /v1/chat/completions` | SSE 流或完整 JSON | 多轮继续正常；A 侧 `usage.model_name` 仍为 `qwen3.8-max`、B 侧 `message_end` 帧形态不变 |

## Git 提交约定

所有 commit message 一律全英文，包含 subject、body、footer。

**格式**：`type(scope): subject`

- type 按需取 `docs` / `fix` / `feat` / `chore` / `refactor` / `test`，修复缺陷用 `fix`
- subject 用祈使句、不加句号、不超过 72 字符

**Body**（必写，详细）：
- 改了哪些文件、每处改了什么、为什么改
- 验收结果：隐私扫描 / 禁用词扫描 / py_compile / 链接目标 / 文件数 / 提示词代码块一致性等实际跑过的项

**Footer**（可选）：
- 记录验收命令与结果
- 不写中文、不写真实凭据

**示例**：

```
docs(readme): unify project wording and add verification checklist

- README.md: replaced legacy wording with "protocol adapter and
  OpenAI-compatible bridge" per project positioning
- README.en.md: synchronized English version with same wording change
- AGENTS.md: added "Reproducible Verification Checklist" section
  with 6 verification items (health, models, streaming, non-streaming,
  empty messages 400, INSTANCE.md cross-check)
- docs/API.md: replaced 3 occurrences of legacy term with "本封装"
- docs/ANALYSIS.md: renamed section 8 to "协议适配的性质",
  rewrote paragraph to positive framing
- README.md/README.en.md: added link to AGENTS.md verification
  checklist in Verification section
- Both README prompt code blocks: inserted step 6 (run AGENTS.md
  checklist) and renumbered step 7 (report self-check results)

Verification:
- grep for legacy wording / banned terms: 0 hits
- grep for real domain / YXSESSIONID= / app_id digits: 0 hits
- File count: 11 (unchanged)
- Prompt code block diff between README.md and README.en.md: identical
- All documentation index link targets exist
```