# 实例 A：云犀托管实例实测配置

> 本文只记录本次抓包实测值，不含任何真实凭据、内网地址或他人会话内容。

## 抓取入口

打开 `https://ai2-hactcm.wzxy.com/<app_id>/chat/<session_id>`，登录后按 F12 → Network → 勾 Preserve log → 筛 Fetch/XHR，然后：

| 操作 | 看哪条请求 | 看哪个标签 | 能拿到什么 |
|---|---|---|---|
| 刷新页面 | `session/list` | Response | 会话列表 |
| 刷新页面 | `unreadCount` | Response | 未读数 |
| 刷新页面 | `getTrialExpires` | Response | 试用配额 |
| 发一条消息 | `message/chat` | Payload | 请求体（content / client_request_id 等） |
| 发一条消息 | `message/chat` | EventStream | 三段式帧（id / content / done） |
| 发一条消息 | `message/chat` | Headers | `chat-info`（app_id / session_id / is_common）与 cookie |
| 点击会话 | `session/info` | Response | 会话元数据（id / title / is_top / last_message_time） |
| 发消息后 | `message/queue/list` | Response | 队列（items / paused / revision） |
| 发消息后 | `message/queue/events` | Response | 事件 |
| 某条 list | Response | — | 历史记录对象（id / sent_at / status / user / assistant / thinks / agentType 等） |

以上响应中的凭据值只在本地 DevTools 与 `.env` 中使用，不写入文档、不提交。

## 模型

**qwen3.8-max**，由流式收尾帧 `usage.model_name` 实锤。

## 上下文用量（实测）

| 指标 | 实测值 |
|---|---|
| prompt_tokens | 7933 |
| completion_tokens | 280 |
| total_tokens | 8213 |
| duration | 6004ms |

`prompt_tokens=7933` 对十几字用户输入，说明服务端注入了系统提示词、知识库召回与历史会话，即编排层真实存在。

## 主接口

`POST /api/pc/chat/message/chat`

- 请求类型：`application/json`
- 响应类型：`text/event-stream; charset=utf-8`
- `transfer-encoding: chunked`
- `cache-control: no-cache`
- `access-control-allow-origin: *`
- `access-control-expose-headers: X-Trace-ID, X-Span-ID, X-Parent-Span-ID`
- `x-trace-id` / `x-span-id`（链路追踪头）
- `vary: Origin`
- 服务端多节点负载均衡（不写真实 IP）

## 请求头字段结构

| 字段 | 结构 |
|---|---|
| `chat-info` | `{"app_id":"<app_id>","session_id":"<session_id>","is_common":false}` |
| `cookie` | `route=<...>; YXSESSIONID=<...>` |
| `Origin` | `https://<your-school-domain>` |
| `Referer` | `https://<your-school-domain>/<app_id>/chat/<session_id>` |

`chat` 的 `chat-info` 比轮询类接口多一项 `is_common:false`。

## 请求体字段结构

```json
{
  "content": "<用户文本>",
  "reference": null,
  "skillId": null,
  "skillType": null,
  "agentType": "",
  "client_request_id": "<uuid4>",
  "files": [],
  "tools": []
}
```

重新生成时另有 `redo: true` 与 `redo_log_id` 字段。

## SSE 三段式帧

每行形如 `data: {json}`。

**首帧**：消息 id

```json
{"id": "<snowflake>", "role": "sys"}
```

**正文帧**：逐块输出

```json
{"content": "同学", "role": "assistant"}
```

**收尾帧**：

```json
{"done": true, "duration": 6004, "role": "sys",
 "usage": {"completion_tokens": 280, "model_name": "qwen3.8-max",
            "prompt_tokens": 7933, "total_tokens": 8213}}
```

## 配套接口族

| 路径 | 作用 | 响应 |
|---|---|---|
| `session/info` | 会话元数据 | `{code:0, data:{id, title, is_top, last_message_time}}` |
| `session/list` | 会话列表 | JSON |
| `message/queue/list` | 队列轮询 | `{code:0, data:{items, paused, revision}}` |
| `message/queue/events` | 事件端点 | 短 JSON |
| `unreadCount` | 未读数 | JSON |
| `getTrialExpires` | 试用配额 | JSON |

## 历史记录对象字段

| 字段 | 说明 |
|---|---|
| `id` | 消息 id |
| `sent_at` | 发送时间 |
| `status` | 状态 |
| `user` | `{role, content}` |
| `assistant` | `{role, content}` |
| `thinks` | `[]` |
| `agentType` | `"universal"` |
| `reference` | `null` |
| `applications` | `[]` |
| `output_files` | `[]` |
| `is_liked` | 是否点赞 |
| `files` | `[]` |

## 对外 ↔ 对内字段映射表

| OpenAI 兼容侧 | 私有接口侧 |
|---|---|
| `messages[-1].content` | `content` |
| `messages[-1].role` | 不传（服务端判定） |
| `model` | 忽略；响应回显 `qwen3.8-max` |
| `stream` | 无对应，本地决定是否攒包 |
| `temperature` 等 | 忽略 |
| `client_request_id` | 每次 `uuid4()` |
| 请求头 | `chat-info` + 登录态 + `Origin`/`Referer` |
| `choices[0].delta.content` | `{"content": ...}` 帧 |
| `finish_reason: "stop"` + `usage` | `{"done": true, ...}` 帧 |
| `data: [DONE]` | 本地补发 |

## 相关文档

- [INSTANCE_B.md](INSTANCE_B.md) — 实例 B：金智 wisedu 编排实例实测配置
- [API.md](API.md) — 完整 API 参考：端点、请求体字段、响应结构、错误码
- [ANALYSIS.md](ANALYSIS.md) — 接口逆向分析：接口族清单、证据分级、可观测边界