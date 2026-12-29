# API 参考 — HACTCM-AI-Bridge（B 侧）

> 把 B 侧私有 SSE 对话接口封装成 OpenAI 兼容的 `/v1/chat/completions`。
> 协议兼容 ≠ 能力解锁，详见末尾兼容性矩阵。

---

## 端点清单

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康检查，返回 `{"ok": true, "configured": <bool>}` |
| GET | `/v1/models` | 静态返回模型列表，`configured` 为 false 时仍可访问 |
| POST | `/v1/chat/completions` | 核心端点，支持流式与非流式 |

`configured` 为 `false` 表示环境变量未全部填入，`/v1/chat/completions` 将返回 503。

---

## 环境变量

| 变量 | 必填 | 说明 |
|---|---|---|
| `B_UPSTREAM_BASE` | 是 | B 侧平台入口，如 `https://<your-school-domain>` |
| `B_APP_CODE` | 是 | 应用编码，来自路由段 `/chat-plus/<app_code>` 或 JWT payload 的 `app_code` |
| `B_TOKEN` | 是 | Bearer token，由 AI 工作台在已登录页面的 `localStorage` 中读取 `token` 键值 |
| `B_MODEL_ID` | 否 | 对外 `/v1/models` 展示名，默认 `qwen3.8-max`；上游不下发模型名，展示名由本地配置决定 |
| `B_LOCAL_API_KEY` | 是 | 本人自定的本地密钥，校验 `Authorization: Bearer <B_LOCAL_API_KEY>` |
| `B_PORT` | 否 | B 侧端口，默认 `8001` |
| `B_TOOL_BRIDGE_ENABLED` | 否 | 工具指令翻译开关，默认关闭；开启后把 `tools` 拼入前缀并将固定格式文本翻成 `tool_calls` |

---

## POST /v1/chat/completions

### 请求体字段

| 字段 | 类型 | 行为 |
|---|---|---|
| `model` | string | 接收但忽略；响应中回显 `B_MODEL_ID` |
| `messages` | array | 取最后一条 `user` 的 `content` 发往上游；`system` 消息尽力拼为前缀 |
| `stream` | bool | `true` 流式返回，`false` 本地攒包返回完整对象，默认 `false` |
| `temperature` | number | 接收但忽略（上游无对应字段） |
| `max_tokens` | number | 接收但忽略 |
| `top_p` | number | 接收但忽略 |
| `tools` | array | 接收但忽略（上游未开放 function calling） |

> 上游 B 侧接口只收六字段平铺请求体：`response_mode`/`conversation_id`/`files`/`query`/`inputs`/`parent_message_id`。无 `model`/`temperature`/`stream`/`messages` 数组。详见 [INSTANCE_B.md](INSTANCE_B.md)。

### messages 处理逻辑

- 遍历 `messages[:-1]`，将 `role: "system"` 的 `content` 拼成前缀
- 取 `messages[-1].content` 作为主文本
- 前缀与主文本以 `\n\n` 连接后发给上游
- **system message 不保证覆盖上游人设**：服务端系统提示词优先级更高

### 多轮历史

上游 B 侧靠 `conversation_id` 对应的服务端会话维护历史。本封装在进程内保存最近一次响应帧的 `conversation_id`，首轮为空字符串。标准 OpenAI 协议靠 `messages` 数组传历史，本封装只取最后一条 `content`，因此**传完整 messages 数组不会带来等价的上下文**，历史由上游会话决定。

---

### 流式响应（stream: true）

`Content-Type: text/event-stream`，每行格式 `data: {json}\n\n`。

上游 B 侧 SSE 的 event 名在 JSON 的 `event` 字段内，不是 SSE 的 `event:` 行。本封装按替换语义处理：`tool_execution` 帧 `tool_name:"llm_answer"` 的 `status:"completed"` 时，`tool_outputs.text` 为完整回答全文，切成若干 `chat.completion.chunk` 依次发出。

**正文 chunk**：

```json
{
  "id": "chatcmpl-<24hex>",
  "object": "chat.completion.chunk",
  "created": 1700000000,
  "model": "qwen3.8-max",
  "choices": [{
    "index": 0,
    "delta": {"content": "同学"},
    "finish_reason": null
  }]
}
```

**收尾 chunk**（`message_end` 帧触发）：

```json
{
  "id": "chatcmpl-<24hex>",
  "object": "chat.completion.chunk",
  "created": 1700000000,
  "model": "qwen3.8-max",
  "choices": [{
    "index": 0,
    "delta": {},
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 8368,
    "completion_tokens": 47,
    "total_tokens": 8415
  }
}
```

随后发出 `data: [DONE]\n\n` 结束流。

若上游异常断流（未发 `message_end` 帧连接就关闭），本封装也会补发收尾 chunk 与 `[DONE]`，避免调用方挂起。

`usage` 字段从 `message_end.metadata.usage` 中取 `prompt_tokens`/`completion_tokens`/`total_tokens` 透传，其余 usage 子字段丢弃；`usage` 未收到时为 `null`。

上游 B 侧 SSE 帧格式（`tool_execution`/`agent_thought`/`message_end` 三类 event）详见 [INSTANCE_B.md](INSTANCE_B.md) SSE 事件章节。

---

### 非流式响应（stream: false）

`Content-Type: application/json`，返回完整 `chat.completion` 对象：

```json
{
  "id": "chatcmpl-<24hex>",
  "object": "chat.completion",
  "created": 1700000000,
  "model": "qwen3.8-max",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "完整回复文本"},
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 8368,
    "completion_tokens": 47,
    "total_tokens": 8415
  }
}
```

非流式模式下本封装在本地等待 `tool_execution` 的 `completed` 帧取全文，收到 `message_end` 后一次性返回。`usage` 可能为 `null`（上游未发收尾帧时）。

---

## 错误响应

所有错误均返回 OpenAI 兼容的 `error` 对象结构：

```json
{"error": {"message": "...", "type": "..."}}
```

| 状态码 | type | 触发条件 |
|---|---|---|
| 400 | `invalid_request_error` | 请求体不是合法 JSON，或 `messages` 为空 |
| 401 | `authentication_error` | `Authorization` 头缺失或不匹配 `B_LOCAL_API_KEY` |
| 500 | `server_error` | 未捕获的内部异常（不回显细节，避免凭据泄漏） |
| 502 | `upstream_error` | 上游连接失败，或上游返回非 200 状态码 |
| 503 | `configuration_error` | 环境变量未全部配置（`_configured()` 返回 false） |

---

## 调用示例

### curl

```bash
# 流式
curl -s http://127.0.0.1:8001/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <your_local_api_key>' \
  -d '{"model":"qwen3.8-max","messages":[{"role":"user","content":"你好"}],"stream":true}'

# 非流式
curl -s http://127.0.0.1:8001/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <your_local_api_key>' \
  -d '{"model":"qwen3.8-max","messages":[{"role":"user","content":"你好"}]}'
```

### OpenAI SDK (Python)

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

`api_key` 填本人 `.env` 里 `B_LOCAL_API_KEY` 的值，客户端与服务端两边一致。

### 接入 Agent Harness

```bash
export OPENAI_BASE_URL=http://127.0.0.1:8001/v1
export OPENAI_API_KEY=<your_local_api_key>
export OPENAI_MODEL=<your_local_model_name>
```

---

## 兼容性矩阵

| 能力 | 状态 | 说明 |
|---|---|---|
| `chat.completions` 流式 | ✅ | 上游 SSE → 标准 chunk + `[DONE]` |
| `chat.completions` 非流式 | ✅ | 本地攒包成完整对象 |
| `/v1/models` | ✅ | 静态返回，展示名由 `B_MODEL_ID` 决定 |
| `usage` token 统计 | ✅ | 从 `message_end.metadata.usage` 透传 |
| `temperature`/`max_tokens`/`top_p` | ⚠️ | 接收但忽略 |
| `system` message | ⚠️ | 尽力拼进 content 前缀，不保证覆盖上游人设 |
| `tools`/function calling | ⚠️ | 开关 `B_TOOL_BRIDGE_ENABLED` 开启后由本地把工具清单拼入前缀，并把模型回的固定格式文本翻成标准 `tool_calls` |
| 视觉/文件输入 | ❌ | 不支持 |
| 多轮上下文 | ⚠️ | 由 `conversation_id` 对应的服务端会话维护，不由 `messages` 数组维护 |
| 模型名 | ⚠️ | 上游不下发模型名，`/v1/models` 展示名由本地 `B_MODEL_ID` 配置决定 |

**协议兼容 ≠ 能力解锁**：系统提示词、知识库、角色口吻、拒答策略全部保留。通过此 API 调用时回答仍带角色口吻与校园政策口径。

---

## 本地工具指令翻译

开关：`B_TOOL_BRIDGE_ENABLED`（默认关闭）。关闭时 `tools` 字段被忽略，所有行为不变。

开启后：

1. `tools` 数组序列化为紧凑说明块（工具名、描述、参数结构），追加到 `query` 前缀之前
2. `role:"tool"` 的消息序列化为工具执行结果文本，同样追加进前缀，使多轮回传不丢
3. 约定回复格式：需调用工具时只输出一行 `<<{"name":"<tool_name>","arguments":{...}}>>`，否则按普通文本回答
4. 全文从 `llm_answer` 且 `status:"completed"` 的 `tool_outputs.text` 取得；收齐后提取最后一个合法 `tool_call` 块，校验 `name` 在本次 `tools` 清单内；非法或缺失时回落普通文本，不报错
5. 合法时构造 `tool_calls[0]`：`id` 为本地生成的 `call_<随机标识>`、`type:"function"`、`function.name`、`function.arguments`（JSON 字符串）

输出形态：

- 非流式：`choices[0].message.tool_calls` + `finish_reason:"tool_calls"`，`content` 为空；`usage` 从 `message_end.metadata.usage` 透传
- 流式：工具轮次收齐全文后一次性发带 `delta.tool_calls` 的 chunk，随后 `finish_reason:"tool_calls"` 收尾 chunk、`usage`、`data: [DONE]`；普通文本轮次仍逐块发送
- `conversation_id` 内存保存不变；B 侧 `messages:[]` 显式 400 不变

格式遵循情况：待验证

---

## 相关文档

- [INSTANCE_B.md](INSTANCE_B.md) — 实例 B 实测配置：抓取入口、SSE 事件、usage 口径
- [API.md](API.md) — A 侧 API 参考（端口 8000）
- [README.md](../README.md) — 项目说明与快速开始