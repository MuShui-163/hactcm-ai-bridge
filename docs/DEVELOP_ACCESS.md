# 平台接入面与权限层探测记录

> HACTCM-AI-Bridge
> 本文记录字段结构与响应样例，不含任何真实凭据、内网地址或他人会话内容。

---

## 1.0 两个 AI 的定义

本校门户搜「ai」注册了两个在线服务，两份实例并列写进同一份文档、同一仓库，用代号区分，所有章节按 A / B 标注归属或做对照列：

| 代号 | 服务名 | 厂商平台 | 入口 | 模型 | 配置域 | 私有 SSE | 队列状态机 | 接入面接口 |
|---|---|---|---|---|---|---|---|---|
| A | AI辅导员 | 云犀OS | `/<app_id>/chat` | `qwen3.8-max`（由 `usage.model_name` 实锤） | `/develop` | 三段式帧 | 有 | `apiAccess/get` |
| B | AI办事助手 | WisAgent / Next.js + Turbopack 前端 + 自有 `/api` 网关 | `/chat-plus/<占位符>` | 未验证 | `/console/api/...` 线索 | 未验证 | 未验证 | 未验证 |

一个仓库同时覆盖两条 AI 产品线，定向到学校主体。

**两套实例的架构关系**：门户只做直链分发、两套独立会话与凭证主体，属同一门户下的两条不同产品线。

---

## 1.1 探测总览

| 层级 | 名称 | 归属 | 探测到的内容 |
|---|---|---|---|
| L-1 | 门户服务目录 | A、B 共用 | `SYS_CARD_SEARCHRESULTS` 搜索卡、两个 `serviceData` 条目、`/base/getPortalConfig`、用户上下文（org 树、`idsUserType`、`supportLanguages`、`portalDomain`、`stataAddress` 等） |
| L0 | 身份根 | A、B 分别 | A：`getSchool` 全字段（`platform:"云犀OS"`、`login_type:"cas"`、`default_app_id` 等）；B：系统特性响应、认证契约（`auth_types:["cas","db"]`、`cas_callback`、`logout_uri`）、`/system/auth/config`（`data.defaultMethod`、`/signin` 跳转、`credentials:"include"`）、角色字典 5 项、三套域划分 |
| L1 | 运行面 | A、B 对照 | A：`chat-info` 请求头、链路追踪头、三段式帧两变体、技能路由（`skillType:1`→`qwen3.8-max`、`skillType:2`→`wan2.5-t2i-preview`）、队列状态机、四 ID 互证；B：`/api/meta`、`/api/chat-messages`（请求体 6 字段：`response_mode`/`conversation_id`/`files`/`query`/`inputs`/`parent_message_id`）、`/api/conversations/<id>/name`、`/console/api/logout`、JWT、`skill_tools`、`wis-rag`/`dataset_query`、`tool_icons`、前端路由构造 `m(a,i,p)`/`r`/`v`、Network 清单（含 `completion-messages`、`chat-messages/<占位符>/stop`）、实测 SSE 响应流（`tool_execution`/`agent_thought`/`message_end` 三类 event 帧、状态机 `waiting_llm_return`/`llm_answer`、`message_end.metadata.usage` 基线 8368/47/8415）、`ssePost` 解析层与事件分发全表（约 30 种）、`ssePost` 请求构造（`AbortController`/`Authorization: Bearer console_token`/双前缀 `PUBLIC_API_PREFIX`/`API_PREFIX`）、本人会话态观测（localStorage 仅 `token`/`remember_username`、`console_token:null`、cookie 三键非凭证）、`token` 三段式 JWT 形态（`{len:463,dot:3}`）、`/audio-to-text` 三端点、`/passport`（`X-App-Code`/`Authorization: Bearer`/`credentials:"include"`/`AbortSignal.timeout(1e5)`/`Map` 缓存键 `${appCode}:${token}`/`web_sso_auth_required`/`refreshAccessTokenOrRelogin`） |
| L2 | 配置面 | A 为主、B 对照 | A：12 类资源与 `wt(e)` 路由表、`knowledge/api/*` 接口族、`createTool` 逐行 JSON 流、`yt()` 重置参数、设置索引 `ot[]`（含 `exp-sdk-digital-human`、`exp-api-access`）、向导 `form` 全字段、`op-permission` 条件组、`hl-menu` 可见角色、菜单下发 `j()/ke()/x()`、默认 Agent 3 项；B：`/console/api/...` 管理面线索、`is_allow_create_workspace`、`enable_marketplace`、`/api/parameters` 7 组参数总表（人设文本/agent_mode 含 `long_term_policy_prompt`/tools 15 项/skill_tools 9 项/输入文件/server-card-auth/system_parameters）、`/api/site` 配置全字段（`prompt_public:false`、`show_workflow_steps:true`）、i18n 语言包（WisAgent 品牌）、凭证链（`console_token`/public token/`fetchAccessToken`→`access_token`/四函数/`CONVERSATION_ID_INFO`/`UUID_NIL`/`console_login_source`/`getAccessToken`/`refreshAccessTokenOrRelogin`/`web_sso_auth_required`）、`appCode` 三来源与七路由段前缀、`ssePost` 回调名全表（约 30 种）、Next.js App Router 线索（`credentials:"same-origin"`/`x-deployment-id`/Server Actions 头组）、常量导出大表（`LOCALE_COOKIE_NAME`/`DEFAULT_COMPLETION_PROMPT_CONFIG`/`TONE_LIST`/ratio 边界等）、框架内部常量（`NEXT_CACHE_*` 等）、模块 `447301` 导出全表（约 35 项）与检索默认参数（`faq_model`/`text_dataset_model`）、管理面接口族（`/users`/`/user-groups`/`/roles`/`/workspaces`/`/system-config`/`/system/portal/service-cards`/`/system/portal/services` 等）、`system-config` 响应（`school_logo`/`system_copyright`/`school_name`）、路由标题映射（`getNavRouteDocumentPageTitle` 19 条）与 `isChatPlusTokenMainChatPath` |
| L3 | 接入面 | A | `VYe` = `/api/pc/develop/app/apiAccess/get`、`CZe` = `/api/pc/develop/app/getPerm`、`apiAccessAvailable` 默认值与条件渲染、SDK 与 API 两条分开的渲染路径 |
| 权限层 | 接入与权限响应 | A、B | `upsertGroup`、`group/upsert`、`getPerm`、`apiAccess/get`（空 `{}` 与带 `app_id`）、`knowledge/api/list`、`code:0/1/103` 三类响应样例、前端 `apiAccessAvailable:false` |

---

## 1.2 分层地图与证据分级

| 层级 | 名称 | 归属 | 证据状态 |
|---|---|---|---|
| L-1 | 门户服务目录 | A、B 共用 | 后端响应实锤 |
| L0 | 登录态 / 身份根 | A、B 分别 | 后端响应实锤 |
| L1 | 运行面 | A、B 对照 | 后端响应实锤 |
| L2 | 配置面 | A 为主、B 对照 | A：前端代码字段实锤；B：前端代码字段实锤 |
| L3 | 接入面 | A | 前端代码字段实锤 |
| 权限层 | 接入与权限响应 | A、B | 后端响应实锤 |

证据分级口径：后端响应实锤 > 前端代码字段 > 页面文案 > 推断。

---

## 1.3 L-1 门户服务目录层

### 搜索结果卡

| 字段 | 值 |
|---|---|
| `cardId` | `SYS_CARD_SEARCHRESULTS` |
| `keyword` | 搜索关键词 |
| `serviceSize` | `2` |
| `serviceGroupName` | `"在线服务"` |
| `agentData` | `null` |
| `agentEnable` | `false` |
| `config.authorityEnabled` | `"0"` |

### 两个 serviceData 条目

| 字段 | A 条目 | B 条目 |
|---|---|---|
| 服务名 | AI辅导员 | AI办事助手 |
| `pcAccessUrl` | 与 `mobileAccessUrl` 相同 | 与 `mobileAccessUrl` 相同 |
| `serviceId` | `<占位符>` | `<占位符>` |
| `serviceWid` | `<占位符>` | `<占位符>` |
| `appWid` | `<占位符>` | `<占位符>` |
| `permission` | `true` | `true` |
| `serviceStation` | `2` | `2` |
| `thirdPartyAuthUrl` | `null` | `null` |
| `formUrl` | `null` | `null` |
| `calculatedScore` | `<占位符>` | `<占位符>` |

`appWid` 是门户侧应用标识，与 A 的 `app_id`、B 的 `app_code` 不是同一层。

### newsData 与 groupFieldInfo

- `newsData`：72 条
- `groupFieldInfo` 字段配置：`fieldName` / `fieldEnabled` / `searchType`

### 开关组

`serviceEnable` / `newsEnable` / `deptEnable` / `tdcEnable` / `orgDeptEnable` / `calEnable` / `agentEnable`

### /base/getPortalConfig

| 属性 | 值 |
|---|---|
| 方法 | POST |
| 响应 `configKey` | `"SITE_RULE"` |
| 响应 `configValue` | `"0"` |
| 响应 `defaultValue` | `<占位符>` |
| 响应头 `set-cookie` | `gwroute-casp-portal=<占位符>` |
| 响应头 `x-frame-options` | `SAMEORIGIN` |

### 门户用户上下文

| 字段 | 值 |
|---|---|
| `allParentOrgIncludeSelf` | org 树 + `category_<占位符>` |
| `idsUserType` | `"1"` |
| `supportLanguages` | `["zh_CN"]` |
| `portalDomain` | `<占位符>` |
| `stataAddress` | `<占位符>` |
| `onlineUserCount` | `<占位符>` |
| `isParticipateInRecommend` | `<占位符>` |
| `isProvideDataAnalysis` | `<占位符>` |
| `defaultUserAvatar` | 带 `?sign=` 的签名短时授权 URL |

全校 OSS 图标/头图/AI 产物均为签名短时授权。

---

## 1.4 L0 身份根与认证契约

### A — getSchool

| 属性 | 值 |
|---|---|
| 方法 | POST |
| Payload | `{"domain":"<平台入口>"}` |

响应字段：

| 字段 | 值 / 说明 |
|---|---|
| `id` | 与 `/oss-file/<租户>/...` 同号 |
| `name` | `<占位符>` |
| `code` | `<占位符>` |
| `domain` | `<占位符>` |
| `platform` | `"云犀OS"` |
| `login_type` | `"cas"` |
| `cas_conf.login` | `<占位符>` |
| `default_app_id` | `<占位符>` |
| `default_cloud_app_id` | `<占位符>` |
| `default_psyc_app_id` | `<占位符>` |
| `default_template_fill_app_id` | `<占位符>` |
| `knowledge_graph_enabled` | `true` |
| `isVConsole` | `false` |

### B — 系统特性响应

| 字段 | 值 |
|---|---|
| `sso_enforced_for_signin` / `sso_enforced_for_web` | `false` / `false` |
| `sso_enforced_for_signin_protocol` / `sso_enforced_for_web_protocol` | `<占位符>` / `<占位符>` |
| `enable_web_sso_switch_component` | `<占位符>` |
| `enable_marketplace` | `true` |
| `max_plugin_package_size` | `52428800` |
| `enable_email_password_login` | `true` |
| `enable_email_code_login` | `<占位符>` |
| `enable_social_oauth_login` | `false` |
| `is_allow_register` | `false` |
| `is_allow_create_workspace` | `true` |
| `is_email_setup` | `<占位符>` |
| `license.status` | `"none"` |
| `license.expired_at` | `<占位符>` |

### B — 认证契约

| 字段 | 值 |
|---|---|
| `auth_types` | `["cas","db"]` |
| `default_auth_type` | `"cas"` |
| `cas_callback` | `<占位符>` |
| `logout_uri` | `"/console/api/logout"` |
| `idp_uri` | `<占位符>` |

品牌配置：`school_logo` / `school_name` / `system_copyright`（值均为 `<占位符>`）。`system-config` 实际响应见 §1.6 B — `system-config` 实际响应小节。

### B — `/system/auth/config` 认证契约闭合

`fetch(`${t.API_PREFIX}/system/auth/config`, {method:"GET", credentials:"include"})` → `e.ok` → `t = await e.json()` → `t?.code === 0 && (r = d(t.data).defaultMethod)` → `globalThis.location.href = `${globalThis.location.origin}/signin?${t.toString()}``。

`data.defaultMethod` 为新字段；`signin` 跳转与 `default_auth_type:"cas"`、`auth_types:["cas","db"]`、`console_login_source`、`h=["cas","db"]`、`cas_callback`、`logout_uri`、`APIVERSE_CAS_LOGOUT_URI` 全链闭合。`credentials:"include"` 与 `credentials:"same-origin"` 分属两处请求，并列归档不互相覆盖。

### 三套域划分

| 域 | 说明 |
|---|---|
| 厂商静态资源域 | `<占位符>` |
| A 的校本业务域 | `<占位符>` |
| B 的业务域 | `<占位符>` |
| 校内统一身份认证域 | `<占位符>` |

### 角色字典 5 项

| 角色 | id |
|---|---|
| 研究生 | `<占位符>` |
| 本专科生 | `<占位符>` |
| 教职工 | `<占位符>` |
| 后台管理员 | `<占位符>` |
| 系统管理员 | 该 id 为字符串，其前 6 位与 `getSchool` 响应里的租户 `id` 一致；其余 4 个角色 id 为 UUID |

角色字典用于「可见角色」「权限条件组」。

CAS 与 `/console` 均必经学校门户；角色绑在登录会话里，不在入口上选。

---

## 1.5 L1 运行面

### A — 统一请求头

| 请求头 | 值 |
|---|---|
| `chat-info` | `{"app_id","session_id"[,"is_common"]}` |
| cookie | 会话凭据 |
| `x-trace-id` | `<占位符>` |
| `x-span-id` | `<占位符>` |
| `x-parent-span-id` | `<占位符>` |

`develop` 域里 `chat-info` 为 `{"app_id":"","session_id":""}` 全空 → 配置域不带聊天应用上下文，但同一平台网关、同一登录态。

### A — 三段式帧两种变体

详见 [ANALYSIS.md](ANALYSIS.md) §4。

### A — 技能路由表

| `skillType` | 模型 |
|---|---|
| `1` | `qwen3.8-max` |
| `2` | `wan2.5-t2i-preview` |

`tools` 里有 `enable_thinking` 类开关。

### A — 队列状态机

| 阶段 | 帧内容 |
|---|---|
| rev3 | `active_id=<占位符>` `status:"running"` |
| rev4 | `active_id:""` 清空 |
| list 快照 | `{items:[],paused:false,revision:4}` |

`revision` 是对齐键，`items:[]` 说明单活跃项模型。

### A — 四个 ID 互证

`app_id` / `session_id` / `client_request_id` / `execution_id` 与链路头。

### A — 请求体特征

请求体无 `system` / `model` / `temperature` / `messages` 数组，`files:[]` 恒空，图片走前端压缩 + 另条上传/引用路径；模型与编排策略由服务端按 `app_id` 决定。

### B — 已确证字段

| 字段 / 接口 | 说明 |
|---|---|
| `/api/chat-messages` | 聊天消息接口 |
| `/api/conversations/<id>/name` | 会话命名 |
| `/api/meta` | 元数据 |
| `/console/api/logout` | 登出接口 |
| JWT `sub` | 固定服务标识 |
| `agent_mode.prompt` | `null` |
| `enable_subagent` | `false` |
| `skill_tools` | 课表 / 工资 / 成绩 / 值班等办事类 |
| `wis-rag` | 召回类 |
| `dataset_query` | 召回类 |
| `tool_icons` | 形如 `/console/api/workspaces/current/tool-provider/builtin/<provider>/icon` |

#### B — `/api/meta` 的 `tool_icons` 映射

| 工具名 | provider |
|---|---|
| `user_confirm` | `user_confirm` |
| `current_time` | `time` |
| `webscraper` | `webscraper` |
| `dataset_query` | `wis-rag` |
| `user_portal_query` | `portal_query` |
| `service_query` | `portal_query` |
| `weekday` | `time` |
| `localtime_to_timestamp` | `time` |
| `timestamp_to_localtime` | `time` |
| `timezone_conversion` | `time` |

字段级呼应：

- `dataset_query` → `wis-rag`，与 WIS 组件体系闭合
- `portal_query` 被 `user_portal_query` / `service_query` 共用（同图标复用）
- `time` 被 `current_time` / `weekday` / `localtime_to_timestamp` / `timestamp_to_localtime` / `timezone_conversion` 五项共用（同图标复用）

B 的字段只写上面清单里已确证的，清单未列的一律标「未验证」，不补写。

#### B — `/api/chat-messages` 请求体

| 字段 | 类型 | 说明 |
|---|---|---|
| `query` | string | 用户输入文本 |
| `inputs` | object | 变量输入槽，观测到恒为 `{}` |
| `response_mode` | string | 观测到 `"streaming"` |
| `conversation_id` | string | 会话 id，首轮为空字符串 |

| `files` | array | 文件附件列表，观测到恒为 `[]` |
| `parent_message_id` | string/null | 父消息 id，首轮为 `null` |

请求体无 `system` / `model` / `temperature` / `messages` 数组。`inputs:{}` 是唯一可观测的变量输入槽。后端协议形态与 Dify 的 `completion-messages` 类同。

#### B — 前端路由构造 `m(a,i,p)`

前端路由构造函数 `m(a,i,p)` 决定是否在路径前补 `installed-apps/<占位符>/` 前缀。B 存在「已安装应用」维度，与 `is_allow_create_workspace:true` 及 `/console/api/workspaces/current` 对应。`m` 函数的三个参数分别对应应用标识、安装状态、路径段；当应用属于「已安装应用」时，路由前缀包含 `installed-apps/<占位符>/`。`r` 函数构造 `completion-messages` 路径（流式对话），`v` 函数构造 `chat-messages/<占位符>/stop` 路径（中止对话）。

#### B — Network 清单

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/chat-messages` | POST | 聊天消息（流式） |
| `/api/chat-messages/<占位符>/stop` | POST | 中止对话 |
| `/api/installed-apps/<占位符>/chat-messages` | POST | 已安装应用聊天消息 |
| `/api/installed-apps/<占位符>/completion-messages` | POST | 已安装应用流式对话 |
| `/api/conversations/<id>/name` | POST | 会话命名 |
| `/api/meta` | GET | 元数据（含 `tool_icons`） |
| `/api/parameters` | GET | 应用参数配置 |
| `/api/conversations` | GET | 会话列表 |
| `/console/api/logout` | POST | 登出 |
| `/console/api/workspaces/current` | GET | 当前工作空间 |
| `/console/api/workspaces/current/tool-provider/builtin/<provider>/icon` | GET | 工具图标 |

| `/api/installed-apps/<占位符>/conversations` | GET | 已安装应用会话列表 |
| `/api/installed-apps/<占位符>/parameters` | GET | 已安装应用参数配置 |

`installed-apps/<占位符>/` 前缀的路由由 `m(a,i,p)` 构造函数决定是否启用。

#### B — `/api/chat-messages` 实测 SSE 响应流

发一条简单消息得到的 `/api/chat-messages` 响应流，按逐行 `data: {...}` 归档。

##### 三类 event 帧结构

| event | 外层字段 | 内层字段 |
|---|---|---|
| `tool_execution` | `conversation_id` / `message_id` / `created_at` / `task_id` / `stream_response:null` | `data:{event, task_id, tool_name, zh_name, tool_parameters, tool_outputs{text,files,json}, tags, status, execution_id, error, others}` |
| `agent_thought` | 同上 | `id` / `position:1` / `thought` / `observation` / `tool` / `tool_labels` / `tool_input` / `message_files` |
| `message_end` | 同上 | `id` / `metadata.usage{...}` / `files:null` |

##### 工具执行状态机

| 阶段 | tags | status 流转 | 说明 |
|---|---|---|---|
| `waiting_llm_return` | `["waiting_llm_return"]` | `started` → `completed` | completed 帧 `tool_outputs.json.ttft` 为浮点秒数（样例 `<占位符>`）、`text`「收到首Token响应」 |
| `llm_answer` | `["llm_answer"]` | `started` → 一长串 `status:"streaming"` 逐字片 → `completed` | completed 帧 `tool_outputs.text` 为完整回答全文 |

`execution_id` 贯穿同一次执行。

##### 人设回答原文

> 您好！我是河南中医药大学师生专属AI办事助手，可以帮您查询课表、成绩、工资、天气，办理学生邮箱申请等校内事务，也可以解答学校资讯和服务办理问题。请问有什么可以帮您的？

与 `opening_statement` 只差语气词、多了「课表/成绩/工资/天气/学生邮箱申请」，与 `skill_tools` 9 项对应。

##### `message_end.metadata.usage` 全字段

| 字段 | 值 / 说明 |
|---|---|
| `prompt_tokens` | 实测基线 `8368` |
| `completion_tokens` | `47` |
| `total_tokens` | `8415` |
| `prompt_unit_price` | `<占位符>` |
| `prompt_price_unit` | `<占位符>` |
| `prompt_price` | `<占位符>` |
| `completion_unit_price` | `<占位符>` |
| `completion_price_unit` | `<占位符>` |
| `completion_price` | `<占位符>` |
| `total_price` | `<占位符>` |
| `currency` | `"USD"` |
| `latency` | 浮点秒数（样例 `<占位符>`） |

与 A 侧 7916 / 7933 同量级但不同套，并列写。

##### 三点精度标注

1. event 名写在 JSON 的 `event` 字段里，不是 SSE 的 `event:` 行；`onData` 类回调按 `event` 分发
2. `stream_response:null` 恒在外层，正文在 `data.tool_outputs.text`；A 的帧结构不套用于此
3. `agent_thought` 实测为空帧（`thought`/`observation`/`tool`/`tool_input` 全空），与 `agent_mode.show_thought:true` 并列呈现；`strategy:"plan_act"` / `max_iteration:20` 在简单消息中未展开多轮工具帧

`created_at` 为时间戳、`latency`/`ttft` 为浮点秒数，均占位符化。

#### B — `ssePost` 解析层与事件分发全表

##### 逐行解析流程

`e.ok` 检查 → `e.body.getReader()` → `new TextDecoder("utf-8")` → 缓冲 `q` → `.split("\n")` → 行 `startsWith("data: ")` → `JSON.parse(e.substring(6))` → 半行回灌 `q = L[L.length-1]` → 递归读下一段。

错误分支：`400 === $.status || !$.event` → `{errorMessage:$.message, errorCode:$.code}` 并触发 `onError`；`AbortError` 单独忽略。

##### 事件分发全表（约 30 种，按组归档）

| 组 | event | 处理 |
|---|---|---|
| 正文 | `message` / `agent_message` | `$.answer` |
| 正文 | `rich_text` | `$.text` |
| 正文 | `text_chunk` / `text_replace` | — |
| 实测子集 | `agent_thought` / `message_end` / `message_file` / `message_replace` | 阶段 1 实测的三种 event 属此组 |
| 工作流 | `workflow_started` / `workflow_finished` | — |
| 工作流 | `node_started` / `node_finished` / `node_paused` / `node_retry` | — |
| 工作流 | `parallel_branch_started` / `parallel_branch_finished` | — |
| 迭代/循环 | `iteration_started` / `iteration_next` / `iteration_completed` | — |
| 迭代/循环 | `loop_started` / `loop_next` / `loop_completed` | — |
| 语音 | `tts_message`（`$.message_id` / `$.audio` / `$.audio_type`） | — |
| 语音 | `tts_message_end` | — |
| 智能体 | `agent_log` / `plan` / `tool_execution` | — |
| 智能体 | `authorization_required` / `next_step_guidance` | — |

阶段 1 实测的 3 种 event（`tool_execution`、`agent_thought`、`message_end`）是简单消息触发的子集，本表是 Dify 系超集。

##### `tool_execution` / `plan` 分派细节

`e = "plan" === $.event ? $.data || $ : $.data`；`string` == typeof e → 再 `JSON.parse`，失败置 `null`；`t = e.task_id || $.task_id`。

- `e?.event === "authorization_required"` → 走授权回调 `k({message_id, tool_name, zh_name, tool_outputs})`
- 否则 → 走工具执行回调 `E({...e, message_id, task_id:t, conversation_id})`
- `"plan" === $.event` 时额外 → 走计划回调 `S({...e, message_id, task_id:t})`
- 顶层 `authorization_required` → 走 `k({message_id, tool_name, zh_name, tool_outputs})`
- `next_step_guidance` → 走 `C($)`

`plan` ↔ `strategy:"plan_act"`，`authorization_required` ↔ `is_agent_auth` / `skill_auth_config`。

##### 两条正文通道并列

`message`/`agent_message` 用 `$.answer`、`rich_text` 用 `$.text`；阶段 1 实测的 agent 模式正文走 `tool_execution.data.tool_outputs.text`。两条并列写，不互相覆盖。

#### B — `ssePost` 请求构造

| 要素 | 说明 |
|---|---|
| `AbortController` | `F = new AbortController`，`signal: F.signal` |
| `Authorization` | `D = localStorage.getItem("console_token")`，`headers: new Headers({Authorization: \`Bearer ${D}\`})` |
| `Content-Type` | `H.headers.get("Content-Type") \|\| H.headers.set("Content-Type", n.ContentType.json)` |
| 双前缀 | `J = l ? t.PUBLIC_API_PREFIX : t.API_PREFIX`（`l = isPublicAPI`） |
| URL 构造 | 绝对 `http(s)` 直接用，否则 `${J}${e.startsWith("/") ? e : \`/${e}\`}` |
| body | `W && (H.body = JSON.stringify(W))` |

`AbortController` ↔ `AbortError` ↔ `chat-messages/<占位符>/stop` 三处闭合。`credentials` 在 Next.js App Router 层补（见阶段 6.2）。

诚实标注：`isPublicAPI` 只切前缀，Authorization 默认固定 `console_token`；public token 如何进入 `ssePost` 本段未展开（`a` 作为 options 在后合并，可能带 headers），标「部分未验证」。

#### B — 本人账号会话态观测

本人合法登录后的只读观测，作为「两套 token 分域」的会话级印证：

| 观测 | 结果 |
|---|---|
| `Object.keys(localStorage)` | `(2) ['token', 'remember_username']` |
| `localStorage.getItem('console_token')` | `null` |
| `localStorage.getItem('conversationIdInfo')` | `null` |
| `localStorage.getItem('console_login_source')` | `null` |
| `Object.keys(document.cookie)` | `(117) ['0','1',…,'116']` |
| `document.cookie.split('; ').map(x=>x.split('=')[0])` | `(3) ['Hm_lvt_<占位符>', 'locale', 'APIVERSE_CAS_LOGOUT_URI']` |

两条精度标注：

1. `Object.keys(document.cookie)` 返回的是字符串字符下标，不是 117 个 cookie 名；真实键名须用 `document.cookie.split('; ')` 取得
2. 三个 cookie 键均为非凭证：`Hm_lvt_<占位符>` 统计类、`locale` ↔ `LOCALE_COOKIE_NAME` / `default_language:"zh-Hans"`、`APIVERSE_CAS_LOGOUT_URI` ↔ `cas_callback` / `logout_uri` / `console_login_source`。会话凭证在 localStorage 的 `token`，`credentials:"same-origin"` 负责带这三项 cookie，两套并行

`console_token:null`、`conversationIdInfo:null`、`console_login_source:null` 对上：`console_token` 属 `/console` 管理面 Bearer 那一套；`CONVERSATION_ID_INFO="conversationIdInfo"` 是 `a` 函数里 `localStorage.removeItem` 的重置态键（活跃 `conversation_id` 走响应流与 `n = new Map` 内存态）；`console_login_source` 属登录来源维度。当前 `chat-plus` 页面未激活 console 管理面。

#### B — `token` 形态与 `app_code` 解析闭合

`localStorage.getItem('token')` 形态：`{len:463, dot:3}` — 三段式 JWT。

`dot:3` 为三段式 JWT，与 `l(e = getPublicToken())` 里 `JSON.parse(atob(e.split(".")[1].replace(/-/g,"+").replace(/_/g,"/")))` 取 `t.app_code` 形态级印证；`token` ↔ `getPublicToken()` 从键名级对应升级为形态级。`len:463` 作为形态样例数值照实写；token 真值不进文档。

与 `ssePost` 的 `Authorization: Bearer ${D}`（`D` 来自 `console_token`，本人会话为 `null`）并列：实际请求头由 public 那套（`a` options 合并、`isPublicAPI` 切前缀）补位，「部分未验证」标注继续保留。`remember_username` 标为登录记忆位，不推断其内容。

---

## 1.6 L2 配置面

### A — /develop 工作台

「资源先建，Skills 再选，多对多复用」；统计概览含 `quote_count` 引用计数、启用率、资源引用 Top；首页统计为初始态，以二级页列表为准。

### A — 12 类资源与路由表

按 `wt(e)` 的 `e.type` 分发：

| `e.type` | 路由 | query 参数 |
|---|---|---|
| `document` | `/develop/knowledge/document/list` | `id` |
| `html` | `/develop/knowledge/html/list` | `html_id` |
| `wechat` | `/develop/knowledge/wechat/list` | `html_id` |
| `database` | `/develop/knowledge/database/...` | `database_id` |
| `table` | `/develop/knowledge/table/info` | `id` |
| `office` | `/develop/knowledge/microApp/...` | `id` |
| `api` | `/develop/knowledge/api/list` | `id` |
| `mcp` | `/develop/knowledge/mcp/detail` | `id` |
| `application` | `/develop/knowledge/application/list` | `id` |
| `question` | `/develop/knowledge/question/list` | `id` |
| `workflow` | `/develop/workflow/designer?group_id=...` | `group_id` |

三种形态差异：`list` / `detail` / `designer`；query 键按类型分：`html` / `wechat` 用 `html_id`，`database` 用 `database_id`，`workflow` 用 `group_id`，其余用 `id`；`table` 走 `/develop/knowledge/table/info`。`name` 与 `e.extend?.description` 经 `encodeURIComponent` 进 query。

### A — 分类概览

**非结构化数据（4 类）** — 支持多种格式的文档，切片存储、向量检索

- 网络资源
- 微信公众号
- 关联 AI 知识库

**结构化数据（3 类）**

- 数据库 NL2SQL
- 表格
- 微服务表单

**插件（2 类）** — 集成外部工具，赋予大模型更多的数据获取通道

- MCP 工具协议/Server
- API HTTP 能力封装

**其他（3 类）**

- 应用资源
- 问答对
- 工作流

多模态输入是资源入库 → 向量检索 → 拼进 prompt，不是 `message/chat` 的 `files` 通道。

### A — 懒加载 chunk knowledge/api/* 接口族

| 接口 | 方法 | body |
|---|---|---|
| `upsert` | post | `data` |
| `delete` | post | `data` |
| `deleteGroup` | post | `data` |
| `updateState` | post | `data` |
| `upsertGroup` | post | `data` |
| `list` | post | `data` |
| `get` | post | `data` |

`createTool` 用原生 `fetch` + `body.getReader()` + `TextDecoder` 按行 `JSON.parse` 的逐行 JSON 流式构建；与聊天页 SSE 是同一套「逐行 JSON」习惯，但属配置域。

### A — 列表页 yt() 重置参数

| 参数 | 值 |
|---|---|
| `q` | `"all"` |
| `Ke` | `"all"` |
| `Ge` | `"updated_desc"` |
| `K` | `1` |

进列表会并发多条请求（再调 `se()` / `De()`）。

### A — 设置索引 ot[]

`me(分组, id, 名称, 拼音, 描述, 关键词数组[, 配置提示])`，支持关键词/拼音/首字母检索。

两条关键索引：

| 索引 id | 名称 | 说明 |
|---|---|---|
| `exp-sdk-digital-human` | 网页 SDK 接入 | 复制网页接入代码、SDK 悬浮图 |
| `exp-api-access` | API 接口 | 查看第三方通过 Open API 对本应用发起对话的接入信息（仅开通单位可见），关键词含「签名密钥」 |

### A — 应用新建向导四步

| 步骤 | 字段 |
|---|---|
| 应用身份 | Logo（JPG/PNG/WebP，建议 256×256）、PC 端背景（JPG/PNG/WebP 图片 或 MP4/WebM 视频）、移动端背景（JPG/PNG/WebP 图片 或 MP4/WebM 视频）、跟随 PC、背景视频循环播放、名称、描述、标签、游客可见、反馈开关 |
| 对话体验 | 页面原话「绑定 Agent，配置欢迎语、思考展示与 AI 数字人等对话交互体验」与「接入代码：保存应用后即可生成」 |
| 首页布局 | `<占位符>` |
| 运营与权限 | `<占位符>` |

### A — SDK 悬浮图配置

| 字段 | 说明 |
|---|---|
| 悬浮图格式 | PNG / JPG / GIF / WebP |
| 右边距 | 数值项 |
| 下边距 | 数值项 |
| 宽度 | 数值项 |
| 高度 | 数值项 |

### A — 对话体验 form 内部字段

| 字段 | 说明 |
|---|---|
| `agent_id` | 绑定的 Agent |
| `loading_config.system_title` | 系统标题 |
| `loading_config.welcome_text` | 欢迎语 |
| `loading_config.footer_copyright` | 页脚版权 |
| `config.think.type` | 1 简洁 / 2 翻页 / 3 展开 |
| `config.think.detail` | 详情 |
| `show_welcome` | 显示欢迎语 |
| `show_recommend` | 显示推荐 |
| `show_sidebar` | 显示侧栏 |
| `show_digital_human` | 显示数字人 |
| `watermark` | 水印 |
| `digital_human.items` | 数字人列表 |
| `digital_human.default_id` | 默认数字人 |

### A — op-permission 权限配置

`perm_users.group`：

| 字段 | 值 |
|---|---|
| `logic` | `"and"` |
| `condition` | `[{field,method:"=",value}]` |

`hl-menu` 的「可见角色」字段清单；`bu` 里各设置项子字段索引。

### A — 菜单由接口下发

`j()` 读缓存 → `ke()` 异步取左侧菜单 → `d.value=S` 覆盖 → `x()` 渲染，失败回退缓存并 `console.error("获取左侧菜单失败：")`。3/4 点不到对应配置下发/权限位现象。

文中区分 JS 的 `console` 对象与 B 的 `/console/api/...` 管理域。

### A — 默认 Agent 下拉 3 项

| id | 名称 | type |
|---|---|---|
| `1100001` | 工程绘图智能体 | `public` |
| `1100002` | AI绘图 | `public` |
| `<雪花ID>` | SKILL生成智能体 | `public` |

技能 ID 就是平台注册的公共 Agent ID，`agent-runtime/<id>/` 产物路径由此对上。

### B — 对照小节

B 的前端形态：WisAgent 平台 / Next.js + Turbopack 前端 + 自有 `/api` 网关（后端协议形态与 Dify 类同，前端是独立应用）。依据：`_next/static` 下 `chunks` / `media`；前端构建工具为 Turbopack（`_next/static/chunks/` 下含 Turbopack 标识）；产品品牌为 WisAgent（i18n 语言包中 `account.studio:"WisAgent 工作室"`、`account.langGeniusAccount:"WisAgent 账号"`、`apiBasedExtension.linkUrl` 指向 `docs.WisAgent.ai`）。

`/console/api/...` 是工作空间级管理面线索（`logout_uri` 与 `tool_icons` 同域）；`is_allow_create_workspace:true` 与 `enable_marketplace:true` 是平台级开关；与 A 的「插件 → API / MCP / 工作流」是同一类能力面的两种产品形态。B 侧未观测到与 `/develop` 等价的配置域，标「未验证」。品牌名函数 `useSystemBrandName`（`url:"/system-config"` → `n(e?.data?.school_name)`）、`getDocumentBrandName`（`e?.trim() || "Wisagent"`）、`formatDocumentTitle`（`${e} - ${t}`）属前端品牌逻辑；路由标题映射 `getNavRouteDocumentPageTitle`（19 条）与 `isChatPlusTokenMainChatPath` 属前端文案级线索，见 §1.6 末尾对应小节。

#### B — 前端静态资产清单

| 资产 | 说明 |
|---|---|
| `chat-plus/<占位符>` | 与门户 `pcAccessUrl` 同一路由串，静态路由段闭合 |
| `today-data-texture…` | 首页视觉素材 |
| `welcome-illustration…` | 首页视觉素材 |
| `iconfont/iconfont.js` | 图标字体 |
| `wis-iconfont/iconfont.js` | WIS 图标字体 |
| `wis-multicolor-iconfont/analysis-icons.js` | WIS 多色图标 — 分析类 |
| `wis-multicolor-iconfont/iconfont.js` | WIS 多色图标 |
| `wis-multicolor-iconfont/shape-icons.js` | WIS 多色图标 — 形状类 |

`wis-*` 前缀与 `analysis-icons` / `shape-icons` 把 WIS 组件体系从推测变成组件名级证据，与 `wis-rag`、`dataset_query`、`tool_icons` 同一套命名。

### B — `/api/parameters` 应用参数总表

`/api/parameters` 返回 B 的完整应用配置，按 7 组分列。`model.params` 属应用配置侧，不属于 `/api/chat-messages` 请求体。

#### 4.1 人设文本组

| 字段 | 值 / 说明 |
|---|---|
| `opening_statement` | 公开人设文本，面向用户的欢迎/定位语 |
| `card_config.auxiliary_welcome_message` | 辅助欢迎语（属 `card_config` 组） |

`opening_statement` 是 B 侧公开人设的载体，与 A 的 `loading_config.welcome_text` / `system_title` 功能位对应。

#### 4.2 agent_mode 组

| 字段 | 值 / 说明 |
|---|---|
| `agent_mode.prompt` | `null` |
| `agent_mode.enable_subagent` | `false` |
| `agent_mode.memory_config` | 记忆配置 |
| `agent_mode.strategy` | 编排策略，观测到 `"plan_act"` |
| `agent_mode.max_iteration` | 最大迭代数，观测到 `20` |
| `agent_mode.show_thought` | 显示思考过程，观测到 `true` |
| `long_term_policy_prompt` | 长期策略提示词，观测为空字符串 |

`agent_mode.prompt:null` 作为字段数据记录。`enable_subagent:false` 说明子代理未启用。

#### 4.3 tools 组（15 项 = 10 内置 + 5 RPA）

**10 内置工具**（与 `tool_icons` 映射一一对应）：

| 工具名 | provider | 说明 |
|---|---|---|
| `user_confirm` | `user_confirm` | 用户确认 |
| `current_time` | `time` | 当前时间 |
| `webscraper` | `webscraper` | 网页抓取 |
| `dataset_query` | `wis-rag` | 数据集查询 |
| `user_portal_query` | `portal_query` | 用户门户查询 |
| `service_query` | `portal_query` | 服务查询 |
| `weekday` | `time` | 星期 |
| `localtime_to_timestamp` | `time` | 本地时间转时间戳 |
| `timestamp_to_localtime` | `time` | 时间戳转本地时间 |
| `timezone_conversion` | `time` | 时区转换 |

**5 RPA 工具**（办事类）：

| 工具名 | 说明 |
|---|---|
| `salary_query` | 工资查询 |
| `timetable_query` | 课表查询 |
| `score_query` | 成绩查询 |
| `duty_query` | 值班查询 |
| `<占位符>` | 第 5 项 RPA 工具 |

RPA 工具与 `skill_tools` 中的 `jwxt-timetable` / `score-query` 存在呼应关系。

#### 4.4 skill_tools 组（9 项）

| skill_tool | 说明 |
|---|---|
| `jwxt-timetable` | 教务系统课表 |
| `score-query` | 成绩查询 |
| `salary-query` | 工资查询 |
| `duty-query` | 值班查询 |
| `wis-rag` | 召回类 |
| `dataset_query` | 数据集查询 |
| `user_portal_query` | 用户门户查询 |
| `service_query` | 服务查询 |
| `user_confirm` | 用户确认 |

`suggested_skills_config` 中两个 id 与 `jwxt-timetable` / `score-query` 匹配。skill_tools 为 9 项。

#### 4.5 输入 / 文件组

| 字段 | 值 / 说明 |
|---|---|
| `user_input_form` | `[]`（空数组，无自定义输入表单） |
| `file_upload_config.enabled` | 文件上传开关 |
| `file_upload_config.allowed_types` | 允许的文件类型 |
| `file_upload_config.max_size` | 最大文件大小 |

`user_input_form:[]` 说明 B 当前无自定义输入表单变量，`inputs:{}` 恒为空对象与此一致。

#### 4.6 server / card / auth 组

| 字段 | 值 / 说明 |
|---|---|
| `server.config` | 服务端配置 |
| `card.enabled` | 卡片开关 |
| `card.config` | 卡片配置 |
| `auth_config` | 认证配置 |
| `agent_auth_config` | Agent 认证配置 |
| `skill_auth_config` | Skill 认证配置 |

`agent_auth_config` / `skill_auth_config` 是 B 侧认证配置字段，与 A 的 `op-permission` 条件组属同一类能力面的不同产品形态。

#### 4.7 system_parameters 组

| 字段 | 值 / 说明 |
|---|---|
| `system_parameters` | 系统参数配置 |

`system_parameters` 是 B 侧系统级参数配置字段组。

### B — i18n 语言包


#### WisAgent 产品身份

| i18n key | 值 | 说明 |
|---|---|---|
| `account.studio` | `"WisAgent 工作室"` | 工作室品牌名 |
| `account.langGeniusAccount` | `"WisAgent 账号"` | 账号品牌名 |
| `apiBasedExtension.linkUrl` | 指向 `docs.WisAgent.ai` | API 扩展文档链接 |

#### settings / apiBasedExtension / members / menus / model.params 字段组

| 字段组 | i18n 线索 | 说明 |
|---|---|---|
| `settings` | 设置页文案 | 通用设置项 |
| `apiBasedExtension` | API 扩展文案 | B 的 `apiBasedExtension` 是出站方向（WisAgent 应用调用外部 API），与 A 的 `exp-api-access` 入站方向（第三方调用应用）不对应 |
| `members` | 成员管理文案 | 工作空间成员管理 |
| `menus` | 菜单文案 | 导航菜单项 |
| `model.params` | 模型参数文案 | `model.params` 属应用配置侧，不属于 `/api/chat-messages` 请求体 |

#### 三条精度注释

1. `apiBasedExtension` 是出站方向（WisAgent 应用调用外部 API），A 的 `exp-api-access` 是入站方向（第三方调用应用），两者不对应
2. `model.params` 属应用配置侧，不属于 `/api/chat-messages` 请求体
3. i18n 语言包为前端文案级线索，证据分级最低，不直接代表后端接口字段

### B — 凭证链：两套 token 各管各的

#### console 侧与 public 侧

| 层 | 字段 |
|---|---|
| console 侧 | `console_token`（localStorage）→ `Authorization: Bearer` |
| public 侧 | `getPublicToken(appCode)` / `setPublicToken` / `getPublicTokens()` |
| 下发 | `fetchAccessToken(e)` → `access_token` → `setPublicToken` |
| passport | `getAccessToken()` ↔ `fetchAccessToken` 内 `Authorization: Bearer` |
| 本地键 | `CONVERSATION_ID_INFO` = `"conversationIdInfo"`、`UUID_NIL`、`console_login_source` |
| 登录来源 | `h = ["cas","db"]` ↔ 认证契约 `auth_types:["cas","db"]` |

#### 四个函数的职责

| 函数 | 职责 |
|---|---|
| `n` | `getPublicToken` 为空时 `await fetchAccessToken(e)`，取 `access_token` 后 `setPublicToken(e, t.access_token)` |
| `a` | `localStorage.removeItem(t.CONVERSATION_ID_INFO)` + `setPublicToken(e, r)` |
| `p` | token 轮转 — `getPublicTokens()` 经 `Object.entries` 过滤出旧 token 关联的所有 appCode，再 `setPublicToken(e, a.access_token, [r, ...i])` |
| `g(e, t={})` | `r = t.appCode \|\| extractTokenFromPath()`、`s = getPublicToken(r)`、`n = t.appCode \|\| l(s)`、`c = location.pathname`、`u()` 为 `location.pathname` 一致性守卫 |

#### 常量导出

`e.s(["CONVERSATION_ID_INFO", 0, "conversationIdInfo", "UUID_NIL", 0, "00000000-0000-0000-0000-000000000000"])` 一条照实归档。

### B — `appCode` 三条来源

| 来源 | 说明 |
|---|---|
| `t.appCode` | 显式传参 |
| `extractTokenFromPath()` | 路径第二段 |
| `t.appCode \|\| l(s)` | JWT payload 的 `app_code` |

`l(e = getPublicToken())` 细节：`location.pathname.split("/").filter(Boolean)`，若首段属于 `["chat-plus","chatbot-bubble","chat","chatbot","completion","workflow","embed-preview"]` 则直接 `return t[1] || ""`；否则 `JSON.parse(atob(e.split(".")[1].replace(/-/g,"+").replace(/_/g,"/")))` 取 `t.app_code`（字符串才返回）；异常静默 `catch {}`，最终 `return ""`。

`chat-plus/<占位符>` 路由串、`installed-apps/<占位符>/`、`completion` 等前缀段都归到这一维度。`i(e)` 为 Response 提取工具（`e instanceof Response` 或 `e.response`），`n = new Map` 为缓存结构。

### B — `ssePost` 回调名全表

`ssePost` 选项解构出的有名回调（与事件分发全表、压缩参数位三套命名一一对应）：

| 回调名 | 对应 event |
|---|---|
| `onData` | `message` / `agent_message` |
| `onCompleted` | 完成回调 |
| `onThought` | `agent_thought` |
| `onFile` | `message_file` |
| `onMessageEnd` | `message_end` |
| `onMessageReplace` | `message_replace` |
| `onWorkflowStarted` | `workflow_started` |
| `onWorkflowFinished` | `workflow_finished` |
| `onNodeStarted` | `node_started` |
| `onNodeFinished` | `node_finished` |
| `onNodePaused` | `node_paused` |
| `onNodeRetry` | `node_retry` |
| `onIterationStart` | `iteration_started` |
| `onIterationNext` | `iteration_next` |
| `onIterationFinish` | `iteration_completed` |
| `onParallelBranchStarted` | `parallel_branch_started` |
| `onParallelBranchFinished` | `parallel_branch_finished` |
| `onTextChunk` | `text_chunk` |
| `onTTSChunk` | `tts_message` |
| `onTTSEnd` | `tts_message_end` |
| `onTextReplace` | `text_replace` |
| `onAgentLog` | `agent_log` |
| `onError` | 错误分支 |
| `getAbortController` | `AbortController` |
| `onLoopStart` | `loop_started` |
| `onLoopNext` | `loop_next` |
| `onLoopFinish` | `loop_completed` |
| `onToolExecution` | `tool_execution` |
| `onToolAuthRequired` | `authorization_required` |
| `onPlan` | `plan` |
| `onNextStepGuidance` | `next_step_guidance` |
| `isPublicAPI` | 前缀切换标志 |

### B — Next.js App Router 线索

| 线索 | 说明 |
|---|---|
| `credentials: "same-origin"` | 同源 cookie 自动带 |
| `getDeploymentId()` → `x-deployment-id` 头 | 部署标识 |
| `setCacheBustingSearchParam` | 缓存破坏查询参数 |
| `ACTION_HEADER` / `FLIGHT_HEADERS` / `NEXT_ACTION_NOT_FOUND_HEADER` | Server Actions 头组 |
| 请求 options | `{credentials:"same-origin", headers:t, priority:r\|\|void 0, signal:a}` |

### B — `/api/site` 配置响应

进页配置簇除 `system-config` / `parameters` / `meta` 外，补 `site` 一份：

| 字段 | 值 |
|---|---|
| `end_user_id` | `<占位符>` |
| `enable_site` | `true` |
| `site.title` | `"AI办事助手"` |
| `chat_color_theme` | `null` |
| `chat_color_theme_inverted` | `false` |
| `icon_type` | `"emoji"` |
| `icon` | `""` |
| `icon_background` | `"#fff"` |
| `icon_url` | `null` |
| `description` | `null` |
| `copyright` | `null` |
| `privacy_policy` | `null` |
| `custom_disclaimer` | `""` |
| `default_language` | `"zh-Hans"` |
| `prompt_public` | `false` |
| `show_workflow_steps` | `true` |
| `use_icon_as_answer_icon` | `false` |
| `model_config` | `null` |
| `plan` | `"basic"` |
| `can_replace_logo` | `false` |
| `custom_config` | `null` |

`site.title` 与门户服务名、语言包闭合；`prompt_public:false` 是 `PERSONA_RESET.md` §3.2 的新字段；`show_workflow_steps:true` 与工作流事件表呼应；`end_user_id` 占位符化。

### B — 常量导出大表

| 常量名 | 值 / 说明 |
|---|---|
| `LOCALE_COOKIE_NAME` | `"locale"`（与本人会话态实测 cookie 键字段级对上） |
| `IS_CE_EDITION` | `"SELF_HOSTED" === m` |
| `DEFAULT_AGENT_SETTING` | 默认 Agent 设置 |
| `DEFAULT_CHAT_PROMPT_CONFIG` | 默认聊天 prompt 配置 |
| `DEFAULT_COMPLETION_PROMPT_CONFIG` | `{prompt:{text:""}, conversation_histories_role:{user_prefix:"", assistant_prefix:""}}` |
| `DEFAULT_CONVERSATION_COMPACTION` | 默认对话压缩配置 |
| `DEFAULT_VALUE_MAX_LEN` | `48` |
| `FULL_DOC_PREVIEW_LENGTH` | `50` |
| `GITHUB_ACCESS_TOKEN` | `<占位符>` |
| `HISTORY_WINDOW_TURNS_MAX` | `1e3` |
| `HISTORY_WINDOW_TURNS_MIN` | `1` |
| `MAX_PROMPT_MESSAGE_LENGTH` | `10` |
| `MAX_VAR_KEY_LENGTH` | `30` |
| `NEED_REFRESH_APP_LIST_KEY` | `"needRefreshAppList"` |
| `MARKETPLACE_API_PREFIX` | 常量名，取值未展开 |
| `MARKETPLACE_URL_PREFIX` | 常量名，取值未展开 |
| `PUBLIC_API_PREFIX` | 常量名，取值未展开 |
| `SCRATCHPAD_CONTEXT_RATIO_MAX` | `.9` |
| `SCRATCHPAD_CONTEXT_RATIO_MIN` | `.05` |
| `TARGET_CONTEXT_RATIO_MAX` | `.9` |
| `TARGET_CONTEXT_RATIO_MIN` | `.05` |
| `TEXT_GENERATION_TIMEOUT_MS` | 文本生成超时 |
| `TONE_LIST` | 首项 `{id:1,name:"Creative",config:{temperature:.8,top_p:.9,presence_penalty:.1,frequency_penalty:.1}}`，后续项截断 |

三条闭合：`prompt.text:""` 与 `agent_mode.prompt:null` / `prompt_public:false` 呼应；`TONE_LIST` 与 i18n `model.tone`（Creative / Balanced / Precise / Custom）闭合；四个 ratio 边界与 `conversation_compaction` 的 0.9 / 0.75 / 0.3 对上。

诚实标注：`PUBLIC_API_PREFIX` / `API_PREFIX` / `MARKETPLACE_API_PREFIX` / `MARKETPLACE_URL_PREFIX` 目前只有常量名，取值为变量 `c` / `d` / `p`，未展开；`TONE_LIST` 第二项起截断。保持「未验证」状态标注。

### B — 框架内部常量


| 常量名 |
|---|
| `MIDDLEWARE_LOCATION_REGEXP` |
| `NEXT_BODY_SUFFIX` |
| `NEXT_CACHE_IMPLICIT_TAG_ID` |
| `NEXT_CACHE_REVALIDATED_TAGS_HEADER` |
| `NEXT_CACHE_REVALIDATE_TAG_TOKEN_HEADER` |
| `NEXT_CACHE_ROOT_PARAM_TAG_ID` |
| `NEXT_CACHE_SOFT_TAG_MAX_LENGTH` |
| `NEXT_CACHE_TAGS_HEADER` |

与 v3 的 `ACTION_HEADER` / `FLIGHT_HEADERS` / `NEXT_ACTION_NOT_FOUND_HEADER` / `x-deployment-id` / `setCacheBustingSearchParam` 同组，作为 Next.js / Turbopack 定性的第四组线索。

### B — `/audio-to-text` 三端点与语音链路

| 条件 | 端点 |
|---|---|
| `t.token` | `/audio-to-text` |
| `t.appId + s?.includes("explore/installed")` | `/installed-apps/<占位符>/audio-to-text` |
| `t.appId` 其余 | `/apps/<占位符>/audio-to-text` |

`new File([e],"temp.mp3",{type:"audio/mp3"})` → `FormData` 带 `file` 与 `word_timestamps`（`r || "disabled"`）。导出 `convertAudioBlobToText` / `convertRecorderToText`，`audioToText(i, o, _)` 在模块 `447301`。组件名 `FileUploaderInChatInput`。

与 `parameters` 里 `speech_to_text:{enabled:false, voice_first:true}` 并列；`t.token` / `t.appId` 分支正对上 public token 与 appCode 两条凭证位；`installed-apps` 前缀与 `m()` 路由构造再闭合一次。

### B — 模块 `447301` 检索默认参数

`447301, 173567` 开头：

| 参数 | 默认值 |
|---|---|
| `n` | `[p.AppType.agentChat, p.AppType.extraAgent]` |
| `faq_model` | `{top_k: 5, score_threshold: .7}` |
| `text_dataset_model` | `{top_k: 10, score_threshold: .7}` |
| `o` | `a => !!a && "object" == typeof a && !Array.isArray(a)` |
| `l(a,i)` | 对 `n.includes(a)` 的入参合并上述默认 |

与 `dataset_query.tool_parameters` 的 `top_k` / `use_rerank`、`wis-rag` 检索配置同类。

`fetchAccessToken` 定义体已归档（模块 `447301` 导出 `fetchAccessToken:W`），见下方「`/passport` 与 `fetchAccessToken` 定义体」小节。`PUBLIC_API_PREFIX` / `API_PREFIX` 取值字符串仍未展开，继续保留「未验证」标注。

### B — `/passport` 与 `fetchAccessToken` 定义体

导出表 `fetchAccessToken:W`，定义体即 `f(e)`：

| 要素 | 说明 |
|---|---|
| 接口 | `${r.PUBLIC_API_PREFIX}/passport` |
| 请求头 `X-App-Code` | `e`（appCode，占位符化） |
| 请求头 `Authorization` | `getAccessToken()` 为真时 `Bearer ${getAccessToken()}`，否则不带 |
| `credentials` | `"include"` |
| `AbortSignal.timeout` | `1e5`（100 秒） |
| 缓存 | `n = new Map`，键 `${e}:${t}`（appCode:token），命中直接返回 |
| 401 分支 | `e?.code !== "web_sso_auth_required"` → `refreshAccessTokenOrRelogin(1e5)` → 重试 `n()` |

`web_sso_auth_required` 为新业务码；`refreshAccessTokenOrRelogin` 为刷新链；`getAccessToken` 与 `getPublicToken` 并列写入凭证字段表。与 `847139` 的 `getPublicToken` 空 → `fetchAccessToken(e)` → `setPublicToken(e, t.access_token)` 全链闭合。

`credentials:"include"` 与 `/system/auth/config` 的 `credentials:"include"` 同属带 cookie 请求；与 Next.js App Router 的 `credentials:"same-origin"` 分属不同请求层，并列归档不互相覆盖。

### B — 模块 `447301` 导出全表

模块 `447301` 导出约 35 项，逐条归档导出名与对应实现（截断处只写导出名）：

| 导出名 | 实现（截断处只写导出名） |
|---|---|
| `audioToText` | `d("post",!i)(a,{body:p},{bodyStringify:!1,deleteContentType:!0})` |
| `autoUpdateUserInfo` | — |
| `clearAllConversations` | — |
| `completionPreFill` | — |
| `confirmCompletionParameters` | — |
| `confirmDocxFillParameters` | — |
| `delConversation` | — |
| `fetchAccessToken` | `W`（定义体见上方 `/passport` 小节） |
| `fetchAppInfo` | `f` |
| `fetchAppMeta` | `X` |
| `fetchAppParams` | `M` |
| `fetchChatList` | `P` |
| `fetchChatPlusUploadFileDetail` | `getPublic('files/<占位符>',{},{silent:!0})` |
| `fetchConversationAsyncTasks` | `w` |
| `fetchConversationAsyncTasksActiveCount` | `y` |
| `fetchConversationFiles` | `u` |
| `fetchConversationGeneratedFiles` | `b` |
| `fetchConversations` | `g` |
| `fetchMessageFeedbackOptions` | `D` |
| `fetchMessageLocator` | `I` |
| `fetchMoreLikeThis` | `$` |
| `fetchSavedMessage` | `H` |
| `fetchSuggestedQuestions` | `d("get",i)(m('/messages/<占位符>/suggested-questions',i,p))` |
| `fetchSystemFeatures` | `S` |
| `fetchWebOAuth2SSOUrl` | `O` |
| `fetchWebOIDCSSOUrl` | `U` |
| `fetchWebSAMLSSOUrl` | `L` |
| `generationConversationName` | `q` |
| `getUrl` | `m` |
| `pinConversation` | `T` |
| `removeMessage` | `del('/saved-messages/<占位符>')` |
| `renameConversation` | `F` |
| `saveMessage` | `post('/saved-messages',{body:{message_id}})` |
| `searchConversationMessages` | `h` |
| `sendCompletionMessage` | `v` |
| `sendWorkflowMessage` | `x` |
| `stopChatMessageResponding` | `r` |
| `textToAudioStream` | `post(!i)(a,{body:t,header:p},{needAllResponseContent:!0})` |
| `unpinConversation` | `E` |
| `updateFeedback` | `R` |

#### 447301 导出名 ↔ Network 清单对应表

| 导出名 | 对应观测 |
|---|---|
| `fetchConversationAsyncTasksActiveCount` | `active-count?task_type=fill_d…` |
| `fetchSuggestedQuestions` | `suggested-questions` |
| `fetchAppParams` | `parameters` |
| `fetchAppMeta` | `meta` |
| `fetchConversations` | `conversations?limit=10…` |
| `sendCompletionMessage` | `chat-messages` |
| `stopChatMessageResponding` | `chat-messages/<占位符>/stop` |
| `renameConversation` | `name` |
| `getSystemConfig` | `system-config` |
| `fetchSystemFeatures` | 系统特性响应 |
| `getUrl` | `m()` 路由构造 |
| `audioToText` | `/audio-to-text` 三端点（阶段 8 / v4） |

### B — 管理面接口族


`getSystemConfig` 用 `{isPublicAPI:!0}` → 印证 `PUBLIC_API_PREFIX` 分支。其余逐条：

| 端点 | 方法 | 关联函数 / 字段 |
|---|---|---|
| `/users/<占位符>` | put | `editRoles`：`user_name`/`name`/`email`/`role`/`identity_ids`/`is_personal`/`is_publish_agent`/`is_resource_lib` |
| `/user-groups` | — | — |
| `/user-groups/<占位符>` | — | — |
| `/user-groups/<占位符>/members` | — | — |
| `/get_user_identity` | — | — |
| `/get_users` | — | — |
| `/system/auth/config` | get | `getSystemAuthConfig` |
| `/system-config` | get | `getSystemConfig`（`{isPublicAPI:!0}`） |
| `/system-config/update-system-copyright` | — | `editSystemCopyright` |
| `/roles` | — | — |
| `/workspaces/<占位符>` | — | `editWorkspace` |
| `/team-workspace/<占位符>` | — | — |
| `/users/imports/<占位符>/status` | — | `getUserImportBatchStatus` |
| `/system/portal/service-cards?page&page_size&keyword&dataset_id` | — | `getPortalServiceCards` |
| `/system/portal/services?page&limit&page_size&keyword&dataset_id` | — | `getPortalServices` |
| — | — | `importConfirm` |
| — | — | `getTeamWorkspaceList` |
| — | — | `getWorkspaceById` |
| — | — | `getWorkspaceDetail` |

三条闭合：`getPortalServiceCards` / `getPortalServices` 把门户 `SYS_CARD_SEARCHRESULTS` 层与 B 管理面接上；`editSystemCopyright` 与 `system_copyright` 字段闭合；`editRoles` 的 `role` / `identity_ids` 与角色字典、`members.admin` 同维度。

### B — `system-config` 实际响应

| 字段 | 值 |
|---|---|
| `school_logo` | `<占位符>/ai-knowledge-bases/system_config/logo/<uuid>/logo.png`（134×134，公开品牌资源，URL 占位符化） |
| `system_copyright` | `©河南中医药大学版权所有 | 豫ICP备05002492号-1` |
| `school_name` | `河南中医药大学` |

与 B 品牌配置闭合：

| 函数 | 实现 |
|---|---|
| `useSystemBrandName` | `url:"/system-config"` → `n(e?.data?.school_name)` |
| `getDocumentBrandName` | `e?.trim() || "Wisagent"` |
| `formatDocumentTitle` | `${e} - ${t}` |

`school_logo` 指向静态图，URL 占位符化；`system_copyright` 与 `school_name` 照实写。`theme` 模块 `444737` 一条照实归档。

### B — 路由标题映射与 chat-plus 路由判定


`getNavRouteDocumentPageTitle` 逐条归档：

| 路由 | 标题 |
|---|---|
| `/dashboard` | 智能体广场 |
| `/resource` | 公共资源库 |
| `/config` | 设置 |
| `/account` | 个人中心 |
| `/knowledge-collaboration` | 知识库协同 |
| `/scheduled-flowtasks` | 定时任务 |
| `/data-statistics` | 数据统计 |
| `/public-resource` | 公共资源 |
| `/tenant-env` | 环境变量 |
| `/compliance` | 安全合规 |
| `/members` | 空间用户 |
| `/models` | 大模型 |
| `/workflow` | 工作流 |
| `/tools/workflow` | 工作流工具 |
| `/tools` | 工具 |
| `/datasets/analysis` | 使用统计 |
| `/collaboration-sharing` | 协作任务 |
| `/datasets` | 知识库 |
| `/apps` / `/app` / `/app/` | AI智能体 |

`isChatPlusTokenMainChatPath`（`isChatPlusHomePath` 或 `${getChatPlusRouteBase}/chat`）与 `chat-plus/<占位符>` 闭合；`usePathname` / `useSearchParams` / `MutationObserver` 监听 `link[rel*="icon"]` 属前端品牌逻辑，一并标「前端文案级线索」。

---

## 1.7 前端门与接口全名（L3 的位置，A）

| 函数名 | 接口全名 | 方法 | body |
|---|---|---|---|
| `VYe` | `/api/pc/develop/app/apiAccess/get` | post | `data:t` |
| `CZe` | `/api/pc/develop/app/getPerm` | post | — |

渲染逻辑：

| 机制 | 说明 |
|---|---|
| `apiAccessAvailable` | 默认 `false` |
| 动态追加索引 | `this.apiAccessAvailable && l.push({id:"exp-api-access",label:"API 接口"})` |
| 条件渲染 | `Ue(..., [[Be, i.apiAccessAvailable]])` |
| 子组件探测回传 | `n(x, {"app-id":a.appId, onAvailable: f => i.apiAccessAvailable=f})` |
| `b = p("SdkEmbedCode")` | 无条件渲染 |
| `x = p("ApiAccess")` | 被条件渲染挡住 |
| `onNavigate` / `onToggleAll` | 编进 `apiAccessRef` |
| `defaultExpand` | 只展开 `exp-agent` |

SDK 嵌入 UI 与 Open API 接入是两条分开的渲染路径；接口存在、参数形态清楚、触发组件清楚、渲染门清楚；判定来源是后端回传的功能位。

---

## 1.8 接入与权限响应样例

| 接口 | 方法 | body | 业务码与消息 | 观测到的字段 | 归属 |
|---|---|---|---|---|---|
| `knowledge/api/upsertGroup` | post | `{id:"",tags:[],name:<占位>,description:<占位>}` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `knowledge/group/upsert` | post | `{id:"",tags:[],name:<占位>,description:<占位>}` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `app/getPerm` | post | 空 `{}` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `app/getPerm` | post | 带 `app_id` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `app/apiAccess/get` | post | 空 `{}` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `app/apiAccess/get` | post | 带 `app_id` | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `knowledge/api/list` | post | — | `{code:1,message:"没有权限"}` | `code`、`message` | A |
| `apiAccess/get`（退出/会话半失效期间） | post | — | `{code:103,message:"登录信息失效，请重新登录"}` | `code`、`message` | A |
| `getSchool` | post | `{"domain":"<平台入口>"}` | `{code:0,...}` | `id`、`name`、`code`、`domain`、`platform`、`login_type`、`cas_conf`、`default_app_id`、`default_cloud_app_id`、`default_psyc_app_id`、`default_template_fill_app_id`、`knowledge_graph_enabled`、`isVConsole` | A |
| 角色字典 | post | — | `{code:0,...}` | 5 项角色及 id | A、B 共用 |
| Agent 列表 | post | — | `{code:0,...}` | `1100001`、`1100002`、`<雪花ID>` | A |
| `SYS_CARD_SEARCHRESULTS` | post | — | `{code:0,...}` | `cardId`、`keyword`、`serviceSize`、`serviceGroupName`、`serviceData` | A、B 共用 |
| `/base/getPortalConfig` | post | — | `{errcode:"0",errmsg:"请求成功",data:{...}}` | `configKey`、`configValue`、`defaultValue` | A、B 共用 |
| B 品牌/认证契约 | post | — | `{code:0, message:"success", data:{...}}` | `school_logo`、`school_name`、`system_copyright`、`auth_types`、`cas_callback`、`logout_uri` | B |
| `/api/parameters` | GET | — | `{code:0, message:"success", data:{...}}` | `opening_statement`、`agent_mode`、`tools`(15)、`skill_tools`(9)、`user_input_form`、`file_upload_config`、`server`、`card`、`auth_config` | B |
| `/api/active-count?task_type=fill_d…` | GET | — | `{"data":{"task_count":0},"code":0,"message":"success"}` | `task_count` | B |
| `/api/site` | GET | — | `{code:0, message:"success", data:{...}}` | `end_user_id`、`enable_site`、`site.title:"AI办事助手"`、`prompt_public:false`、`show_workflow_steps:true`、`default_language:"zh-Hans"`、`plan:"basic"` | B |
| `/api/chat-messages`（SSE `tool_execution` — `waiting_llm_return`） | POST | `streaming` | `data:{event:"tool_execution", task_id, tool_name, zh_name, tool_parameters, tool_outputs:{text:"收到首Token响应",json:{ttft:<占位符>}}, tags:["waiting_llm_return"], status:"started"→"completed", execution_id}` | B |
| `/api/chat-messages`（SSE `tool_execution` — `llm_answer`） | POST | `streaming` | `data:{event:"tool_execution", ..., tags:["llm_answer"], status:"started"→"streaming"逐字片→"completed", tool_outputs:{text:完整回答全文}}` | B |
| `/api/chat-messages`（SSE `agent_thought`） | POST | `streaming` | `data:{event:"agent_thought", id, position:1, thought:"", observation:"", tool:"", tool_labels:{}, tool_input:"", message_files:[]}` | B |
| `/api/chat-messages`（SSE `message_end`） | POST | `streaming` | `data:{event:"message_end", id, metadata:{usage:{prompt_tokens:8368, completion_tokens:47, total_tokens:8415, currency:"USD", latency:<占位符>}}, files:null}` | B |
| `/system/auth/config` | GET | `credentials:"include"` | `{code:0, data:{defaultMethod:"cas", ...}}` → `/signin` 跳转 | B |
| `/system-config` | GET | `{isPublicAPI:!0}` | `{code:0, message:"success", data:{school_logo:<占位符>, system_copyright:"©河南中医药大学版权所有 | 豫ICP备05002492号-1", school_name:"河南中医药大学"}}` | B |
| `/passport` | GET | `X-App-Code:<占位符>`、`Authorization: Bearer <占位符>`（可选）、`credentials:"include"` | `access_token` → `setPublicToken` | B |

### 三套外部代码体系对照

| 体系 | 字段结构 | 示例 | 归属 |
|---|---|---|---|
| 门户 | `errcode` / `errmsg` / `data` | `{"errcode":"0","errmsg":"请求成功","data":{...}}` | A、B 共用 |
| B `/api/*` | `code` / `message` / `data` | `{"code":0,"message":"success","data":{...}}` | B |
| A `/api/pc/*` | `code` + `message` 或 `data` | `{"code":1,"message":"没有权限"}` 或 `{"code":0,...}` | A |

门户用 `errcode/errmsg`，B 的 `/api/*` 用 `code/message/data`，A 的 `/api/pc/*` 用 `code` + `message` 或 `data`。三套独立的外部代码体系，不混用。

前端 `apiAccessAvailable:false` 与 `code:1` 响应并列呈现：前端功能位默认关闭，后端对当前角色返回 `code:1`。

重登 CAS 后复测：`getPerm` 与 `apiAccess/get` 仍 `code:1`。

`code:1` — 会话有效，角色对应的功能位未开通；`code:103` — 会话已掉，需重新登录；`code:0` — 站点/字典类响应正常返回。

---

## 1.9 人设字段与注入链

### A

字段级链路：

门户服务定位 → `app_id` → 默认 Agent → `loading_config` / `config` → prompt 基底 → 回答模板

两组 `skillType` 的 `prompt_tokens` 对照数据：

| `skillType` | 模型 | `prompt_tokens` |
|---|---|---|
| `1` | `qwen3.8-max` | 7933 |
| `2` | `wan2.5-t2i-preview` | 7916 |

两组 `prompt_tokens` 几乎重合（7916 / 7933），回答均带服务定位口吻与「以学校实际相关文件政策为准」类收尾。门户注册名是服务定位来源。

请求体无 `system` 传参口；`form` 中人设字段（`loading_config.system_title` / `welcome_text` / `footer_copyright`、`config` 开关组、`agent_id`）均在前端代码中观测到。SDK 接入代码属 UI 嵌入路径。

### B

字段级链路：

门户服务定位 → `installed-apps/<占位符>/` 路由 → `opening_statement` / `card_config.auxiliary_welcome_message` → `agent_mode.prompt:null` / `long_term_policy_prompt:""` → `inputs:{}` → 回答全文 → `metadata.usage` 基线

`opening_statement` 是 B 侧公开人设文本载体，与 A 的 `loading_config.welcome_text` / `system_title` 功能位对应。`agent_mode.prompt:null` 作为字段数据记录。`long_term_policy_prompt` 观测为空字符串。`inputs:{}` 是 `/api/chat-messages` 请求体中唯一可观测的变量输入槽，当前恒为空对象，与 `user_input_form:[]` 一致。`memory_config` 存在但具体配置项未验证。

实测回答全文：

> 您好！我是河南中医药大学师生专属AI办事助手，可以帮您查询课表、成绩、工资、天气，办理学生邮箱申请等校内事务，也可以解答学校资讯和服务办理问题。请问有什么可以帮您的？

与 `opening_statement` 只差语气词、多了「课表/成绩/工资/天气/学生邮箱申请」，与 `skill_tools` 9 项对应。

`metadata.usage` 实测基线：

| 字段 | A（`skillType:1`） | A（`skillType:2`） | B |
|---|---|---|---|
| `prompt_tokens` | 7933 | 7916 | 8368 |
| `completion_tokens` | — | — | 47 |
| `total_tokens` | — | — | 8415 |

A/B 的 `prompt_tokens` 同量级但不同套（7916/7933 vs 8368），并列写。`site.prompt_public:false` 作为 `PERSONA_RESET.md` §3.2 的字段数据记录。

B 侧配置侧字段：

| 字段 | 值 / 说明 |
|---|---|
| `DEFAULT_COMPLETION_PROMPT_CONFIG.prompt.text` | `""`（空字符串，与 `agent_mode.prompt:null` / `prompt_public:false` 呼应） |
| `DEFAULT_COMPLETION_PROMPT_CONFIG.conversation_histories_role` | `{user_prefix:"", assistant_prefix:""}` |
| `TONE_LIST` 首项 | `{id:1,name:"Creative",config:{temperature:.8,top_p:.9,presence_penalty:.1,frequency_penalty:.1}}` |
| `SCRATCHPAD_CONTEXT_RATIO_MAX/MIN` | `.9` / `.05` |
| `TARGET_CONTEXT_RATIO_MAX/MIN` | `.9` / `.05` |

---

## 1.10 待验证项与判定标准

| 步骤 | 说明 |
|---|---|
| 平台侧一步 | 把账号绑「后台管理员」角色，或确认 `<租户>` 单位的 `exp-api-access` 开通位 |
| 仍走同一个门户 CAS 重登 | 不是新入口 |
| 同源只读 POST | `/api/pc/develop/app/getPerm`、`/api/pc/develop/app/apiAccess/get`、`knowledge/api/list`，看 `role_id` / `modules` 与接入信息响应 |
| 给「接入地址 + 签名密钥 + 参数结构」 | 按四条判定条件逐条对，再看请求体能否由调用方自传 `system` |
| 观测 `code` 值 | `code:0` → 接入信息下发；`code:1` → 角色对应功能位未开通 |

以上为待验证项。

---

## 1.11 与既有文档的关系

本记录是 [ANALYSIS.md](ANALYSIS.md) 第 7 节「可观测边界」的延伸：把「模型侧 API 地址由服务端集中管理、浏览器不可观测」推进到「平台自身的第三方 Open API 接入信息同样按角色/单位功能位下发」。

[API.md](API.md) 兼容性矩阵（`system` 不保证覆盖、`tools` / 视觉 ❌）与 §1.9 人设字段与注入链互为佐证。

改名后，项目自称指向学校主体而非单一模型/厂商，与本文档覆盖 A、B 两条产品线的口径一致。

---

## 1.12 文档索引

| 文档 | 说明 |
|---|---|
| [../README.md](../README.md) | 项目说明与快速开始 |
| [API.md](API.md) | 完整 API 参考：端点、请求体字段、响应结构、错误码 |
| [ANALYSIS.md](ANALYSIS.md) | 接口逆向分析：接口族清单、SSE 帧格式、字段映射表、证据分级 |
| [SELF_SERVE_ACCESS.md](SELF_SERVE_ACCESS.md) | 自助凭证获取流程 |
| [PERSONA_RESET.md](PERSONA_RESET.md) | 人设字段与注入链验证 |
| [../AGENTS.md](../AGENTS.md) | AI Agent / IDE 工作台自动阅读的仓库描述 |