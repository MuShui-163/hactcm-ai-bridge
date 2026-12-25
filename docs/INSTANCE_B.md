# 实例 B：金智 wisedu 编排实例实测配置

> 本文只记录本次抓包实测值，不含任何真实凭据、内网地址或他人会话内容。

## 抓取入口

打开 `https://aibanshi.hactcm.edu.cn/chat-plus/<app_code>`，CAS 统一身份认证登录后，按 F12 → Network → 勾 Preserve log → 筛 Fetch/XHR，然后：

| 操作 | 看哪条请求 | 看哪个标签 | 能拿到什么 |
|---|---|---|---|
| 刷新页面 | `/api/meta` | Response | `tool_icons`（10 个 builtin 工具图标路径） |
| 刷新页面 | `/parameters` 类响应 | Response | `opening_statement`、`agent_mode`、`user_input_form`、`memory_config`、`conversation_compaction`、`tools`、`skill_tools` |
| 刷新页面 | 系统配置响应 | Response | `school_logo`、`system_copyright`、`school_name` |
| 发一条消息 | `/api/chat-messages` | Payload | 139 字节请求体 |
| 发一条消息 | `/api/chat-messages` | EventStream | `tool_execution` 与 `message_end` 事件 |
| 发一条消息 | `/api/chat-messages` | Headers | `authorization`（Bearer JWT）与 `cookie` 字段结构 |
| 点击会话 | `/api/conversations/{id}/name` | Response | `introduction`、`inputs`、`status` |
| 刷新页面 | 建议问题响应 | Response | `data` 为 3 条问题文本数组 |

以上响应中的凭据值只在本地 DevTools 与 `.env` 中使用，不写入文档、不提交。

## 平台与入口

- 入口域名：`aibanshi.hactcm.edu.cn`
- 页面路径：`/chat-plus/<app_code>`；CAS 登录后地址栏 `/chat-plus/` 后那一段即 `app_code`
- 服务端：`server: wisedu`、`x-env: PRODUCTION`、`x-version: 1.2.0`
- CORS：`access-control-allow-credentials: true`、`access-control-allow-origin` 同源、`access-control-expose-headers: X-Env, X-Version`、`vary: Origin`

## 鉴权字段结构

| 字段 | 结构 |
|---|---|
| `Authorization` | `Bearer <JWT>`；JWT payload 含 `iss`、`sub:"Web API Passport"`、`app_id`、`app_code`、`end_user_id`、`user_id`、`login_way:"cas"` |
| `cookie` | `Hm_lvt_*`、`locale`、`APIVERSE_CAS_SESSION`、`APIVERSE_CAS_LOGOUT_URI` |

## 接口族

| 路径 | 作用 | 响应 |
|---|---|---|
| `POST /api/chat-messages` | 发送消息 | `text/event-stream; charset=utf-8`、`transfer-encoding: chunked` |
| `GET /api/meta` | 元数据 | `tool_icons`（10 个 builtin 工具图标路径，形如 `/console/api/workspaces/current/tool-provider/builtin/<tool>/icon`） |
| `POST /api/conversations/{id}/name` | 会话命名 | `id`、`name`、`inputs:{}`、`status:"normal"`、`introduction`、`created_at`、`updated_at`、`pinned_at` |
| `/parameters` 类 | 配置下发 | 见下方配置面 |
| 系统配置 | 系统信息 | `school_logo`、`system_copyright`、`school_name` |
| 建议问题 | 推荐提问 | `data` 为 3 条问题文本数组 |

## SSE 事件

### event: tool_execution

```json
{
  "conversation_id": "<conversation_id>",
  "message_id": "<message_id>",
  "created_at": "<timestamp>",
  "task_id": "<task_id>",
  "stream_response": null,
  "data": {
    "event": "tool_execution",
    "task_id": "",
    "tool_name": "llm_answer",
    "zh_name": "推理回答",
    "tool_parameters": {},
    "tool_outputs": {"text": "<正文>", "files": [], "json": {}},
    "tags": ["llm_answer"],
    "status": "streaming",
    "execution_id": "<execution_id>",
    "error": null,
    "others": null
  }
}
```

`status` 从 `"streaming"` 变为 `"completed"`。

**关键语义**：正文在 `data.tool_outputs.text`；同一 `execution_id` 的事件按替换处理而非逐字追加（前几帧为「请」「告诉我」「。」，最后一帧 `status:completed` 给出完整文本）。

### event: message_end

```json
{
  "id": "<message_id>",
  "metadata": {
    "usage": {
      "prompt_tokens": 27285,
      "prompt_unit_price": "...",
      "prompt_price_unit": "...",
      "prompt_price": "...",
      "completion_tokens": 1309,
      "completion_unit_price": "...",
      "completion_price_unit": "...",
      "completion_price": "...",
      "total_tokens": 8400,
      "total_price": "...",
      "currency": "USD",
      "latency": 3.045001147314906
    }
  },
  "files": null
}
```

## usage 口径

实测值原样记录，口径待核：

| 指标 | 实测值 | 备注 |
|---|---|---|
| prompt_tokens | 27285 | |
| completion_tokens | 1309 | |
| total_tokens | 8400 | 与 prompt + completion 不等，口径待核 |
| latency | 3.045001147314906 | |
| 价格字段 | 全为 `"0"` | |

另一组观测值 8368 / 47 / 8415，见 PERSONA_RESET.md §3.3。

## 配置面

### /parameters 类响应（明文下发）

| 配置项 | 实测值 |
|---|---|
| `opening_statement` | 有 |
| `suggested_questions` | `[]` |
| `suggested_questions_after_answer.enabled` | `true` |
| `speech_to_text.enabled` | `false` |
| `text_to_speech.enabled` | `false` |
| `retriever_resource.enabled` | `true` |
| `annotation_reply.enabled` | `false` |
| `more_like_this.enabled` | `false` |
| `user_input_form` | `[]` |
| `sensitive_word_avoidance.enabled` | `false` |
| `file_upload.enabled` | `false`（`image.detail:"high"`、`number_limits:3`、`allowed_file_extensions` 列表） |

`system_parameters`：

| 配置项 | 实测值 |
|---|---|
| image | 10 |
| video | 100 |
| audio | 50 |
| file | 15 |
| workflow | 10 |

### agent_mode

| 配置项 | 实测值 |
|---|---|
| `enabled` | `true` |
| `show_thought` | `true` |
| `strategy` | `"plan_act"` |
| `max_iteration` | 20 |
| `enable_subagent` | `false` |
| `prompt` | `null` |
| `chat_plus_dark_mode_enabled` | `false` |
| `watermark_config.enabled` | `false` |

### memory_config

| 配置项 | 实测值 |
|---|---|
| `enabled` | `false` |
| `session_enabled` | `true` |
| `long_term_policy_prompt` | `""` |
| `conversation_compaction.enabled` | `true` |
| `trigger_context_ratio` | 0.75 |
| `scratchpad_context_ratio` | 0.3 |

### conversation_compaction

| 配置项 | 实测值 |
|---|---|
| `enabled` | `true` |
| `mode` | `"intelligent"` |
| `history_window_turns` | 50 |
| `trigger_context_ratio` | 0.9 |
| `target_context_ratio` | 0.75 |
| `scratchpad_context_ratio` | 0.3 |

### 工具与技能

**builtin 工具**（10 个）：`user_confirm`、`current_time`、`webscraper`、`dataset_query(wis-rag)`、`user_portal_query`、`service_query`、`weekday`、`localtime_to_timestamp`、`timestamp_to_localtime`、`timezone_conversion`

**rpa 工具**：工资查询组与 `jwxt-timetable` 课表组

**skill_tools**（9 项），每项字段含 `name`、`desc`、`version`、`tools`、`rpa_count`、`rpa_tools`、`is_agent_auth`、`enabled`

### 其他功能开关

| 配置项 | 实测值 |
|---|---|
| `card_config` | todo/schedule/unread_message 开关、`auxiliary_welcome_message` |
| `agent_square_config.enabled` | `false` |
| `show_agent_orchestration` | `false` |
| `agent_auth_config.agentProxyKey` | `""` |
| `file_generate_config.enabled` | `true` |
| `is_portal_sync_config_authorized` | `true` |

另有 `server_config`、`suggested_skills_config`、`suggested_config`、`service_language_name_config`。

## 型号可见性

本套接口不下发模型名字段：`/parameters` 与 `/api/meta` 均无 `model`，`agent_mode.prompt` 为 `null`，`usage` 仅计量。

公开资料旁证（非字段实锤）：学校官网「i中医」以 DeepSeek-R1 为底座、汇入 1600 余份校内公开资料；金智教育高校 AI 助手支持私有化部署与远端接口切换。

## 与实例 A 对照表

| 维度 | 实例 A（云犀托管） | 实例 B（金智 wisedu） |
|---|---|---|
| 入口 | `ai2-hactcm.wzxy.com/<app_id>/chat/<session_id>` | `aibanshi.hactcm.edu.cn/chat-plus/<app_code>` |
| 鉴权 | cookie（route + YXSESSIONID） | Bearer JWT + cookie |
| 主接口 | `POST /api/pc/chat/message/chat` | `POST /api/chat-messages` |
| SSE 格式 | 三段式帧（id/content/done） | tool_execution + message_end |
| 模型名 | `usage.model_name = qwen3.8-max`（实锤） | 不下发 |
| usage 口径 | prompt 7933 / completion 280 / total 8213 | prompt 27285 / completion 1309 / total 8400（口径待核） |
| 正文位置 | `{"content": ...}` 帧 | `data.tool_outputs.text` |
| 正文语义 | 逐字追加 | 同 execution_id 按替换处理 |
| 配置下发 | 无 | /parameters 明文下发 |
| agent_mode | 服务端回填 `universal` | `plan_act`、`max_iteration:20` |

## 相关文档

- [INSTANCE.md](INSTANCE.md) — 实例 A：云犀托管实例实测配置
- [API.md](API.md) — 完整 API 参考：端点、请求体字段、响应结构、错误码
- [ANALYSIS.md](ANALYSIS.md) — 接口逆向分析：接口族清单、证据分级、可观测边界