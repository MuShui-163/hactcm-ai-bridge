# 接口逆向分析记录

> 本文只记录字段结构与协议判定，不含任何真实凭据、内网地址或他人会话内容。

## 1. 结论摘要

- 平台形态：按 `app_id` 绑定智能体的 SaaS 平台，前端链路止于**私有业务接口**，不是 OpenAI 兼容路由
- 前端发消息接口：`POST /api/pc/chat/message/chat`，响应 `text/event-stream`
- 模型实锤：流式收尾帧 `usage.model_name = qwen3.8-max`
- 模型侧 API 地址：由服务端集中管理，**浏览器不可观测**（未直接验证）

## 2. 接口族清单

统一请求头：`chat-info: {"app_id","session_id"[,"is_common"]}`、cookie 会话、链路追踪头 `x-trace-id` / `x-span-id`。

| 路径 | 作用 | 响应 |
|---|---|---|
| `message/chat` | 发送消息 | SSE 流，`transfer-encoding: chunked` |
| `message/queue/list` | 队列轮询 | `{code:0,data:{items,paused,revision}}` |
| `message/queue/events` | 事件端点 | 短 JSON |
| `session/info` | 会话元数据 | `{code:0,data:{id,title,is_top,last_message_time}}` |
| `session/list` / `unreadCount` | 会话列表 / 未读数 | JSON |
| `getTrialExpires` | 试用配额 | JSON |

`chat` 的 `chat-info` 比轮询类接口多一项 `is_common:false`，实现时不可漏。

## 3. 请求体（普通发送）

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

关键观察：

- **没有 `model` / `modelId` / `temperature` / `stream`** → 模型与流式策略由服务端按 `app_id` 决定
- `messages` 数组 → 上游只收单条平铺 `content`，多轮历史由 `session_id` 对应的服务端会话维护
- `redo` / `redo_log_id` 只在「重新生成」时出现，普通发送不带
- `skillId` / `skillType` / `agentType` / `tools` 是智能体编排入口；服务端回填 `agentType: "universal"`，`thinks: []`

## 4. SSE 帧格式（三段式）

线上每行形如 `data: {json}`。

```jsonc
// ① 首帧：消息 id，与 session/list 里的 id 一致
{"id":"<snowflake>","role":"sys"}

// ② 正文帧：逐块，极碎（一次 2~8 字）
{"content":"同学","role":"assistant"}

// ③ 收尾帧
{"done":true,"duration":6004,"role":"sys",
 "usage":{"completion_tokens":280,"model_name":"qwen3.8-max",
          "prompt_tokens":7933,"total_tokens":8213}}
```

- 无 `reasoning_content`、无思考段外显
- `usage` 三个 token 字段名与 OpenAI 一致，可直接透传
- `model_name` 是服务端统计字段，不受系统提示词影响 → **最硬证据**

## 5. 证据分级

| 级别 | 证据 | 结论 |
|---|---|---|
| 实锤 | `usage.model_name` | `qwen3.8-max` |
| 中等 | 平台公开资料支持接入通义千问等模型 | 厂商方向合理 |
| 弱 | 会话标题「千问3.5模型介绍」 | 平台按回答内容自动生成，非自报型号 |
| 弱 | 追问身份/配置 | 被角色提示词拒答，回答可作伪 |

一次典型误判：标题出现「3.5」被当作型号，最终由统计字段纠正为 3.8。**报告结论应以服务端字段为准，身份自述只作旁证。**

`prompt_tokens=7933` 对十几字用户输入 → 证明服务端注入了系统提示词、知识库召回与历史会话，即编排层真实存在。

## 6. 字段映射表（对外 ↔ 对内）

| OpenAI 兼容侧 | 私有接口侧 |
|---|---|
| `messages[-1].content` | `content` |
| `messages[-1].role` | 不传（服务端判定） |
| `model` | 忽略；响应回显 `qwen3.8-max` |
| `stream` | 无对应，本地决定是否攒包 |
| `temperature` 等 | 忽略 |
| `client_request_id` | 每次 `uuid4()` |
| 请求头 | `chat-info` + 登录态 + `Origin`/`Referer` |
| `choices[0].delta.content` | `{"content":...}` 帧 |
| `finish_reason:"stop"` + `usage` | `{"done":true,...}` 帧 |
| `data: [DONE]` | 本地补发 |

## 7. 可观测边界

- **前端可观测**：到平台网关层为止（`x-trace-id` 自建微服务、多节点负载均衡）
- **不可观测**：服务端持有的 `apiBaseUrl` 与 API Key、模型调用链路
- 平台官方说明支持接入开源模型并对第三方大模型集中管理，故「厂商地址在服务端配置台」是合理结论，不作实锤陈述
- 外部无登录态直接请求各接口均失败，印证会话保护

## 8. 协议适配的性质

本实现是私有对话接口的协议适配与 OpenAI 兼容封装：把非标准会话接口包装成标准 API，使第三方工具可直接调用。

**协议适配不解锁能力**：系统提示词、知识库、角色口吻、拒答策略全部保留。故该 API 适合作为「协议适配」的实验对象，不适合作为通用模型后端；依赖 tool calling、视觉、长上下文数组的 harness 会降级或报错。

实验仅在自有账号与授权范围内进行，凭据只存本地环境变量，服务绑定 `127.0.0.1`。
---

## 相关文档

- [API.md](API.md) — 完整 API 参考：端点、请求体字段、响应结构、错误码、调用示例
- [README.md](../README.md) — 项目说明与快速开始
