# 自助凭证获取流程

> HACTCM-AI-Bridge
> 使用本人合法账号，从学校门户统一身份认证登录，读取平台下发给该账号的接入信息与签名密钥。

---

## 2.1 适用范围

使用本人合法账号，从学校门户统一身份认证登录；读取平台下发给该账号的接入信息与签名密钥；各自账号、各自凭证、各自配置，各自独立持有。

---

## 2.2 步骤（A / B 并列）

### A — AI辅导员（云犀OS）

1. **门户 CAS 登录**：从学校门户统一身份认证完成登录，进入 A 的 AI 对话框页面 `/<app_id>/chat`
2. **确认会话可用**：观测同源响应中的会话字段（`chat-info: {"app_id":"<占位符>","session_id":"<占位符>"}`、cookie 中 `route=<占位符>; YXSESSIONID=<占位符>`）
3. **读取接入信息**：POST `/api/pc/develop/app/apiAccess/get`，body 为 `{}` 或 `{"app_id":"<占位符>"}`；响应字段含接入地址、协议形态、签名密钥与参数结构（密钥一律 `<占位符>`，不进文档、不进提交）
4. **记录下发的接入信息**：接入地址、协议形态、签名密钥、参数结构；密钥只由本人持有，不落盘到文档或 git
5. **填入本地 `.env.example` 对应项**：`UPSTREAM_BASE`、`APP_ID`、`SESSION_ID`、`COOKIE`、`LOCAL_API_KEY`、`MODEL_ID`（只说填哪些项，不改 `.env.example` 文件本身），由使用者本人完成
6. **连通验证**：复用 [API.md](API.md) 兼容性矩阵与 `proxy.py` 的本地调用方式，`curl /health` 确认 `{"ok":true,"configured":true}`，再发一条流式请求确认收到 chunk 与 `[DONE]`

### B — AI办事助手（WisAgent / Next.js + Turbopack 前端 + 自有 `/api` 网关）

1. **门户 CAS 登录**：从学校门户统一身份认证完成登录，进入 B 的 AI 对话框页面 `/chat-plus/<占位符>`
2. **确认会话可用**：观测同源响应中的会话字段（JWT `sub` 为固定服务标识、cookie 中 `<占位符>`）；本人会话态观测：`localStorage` 仅 `token`（三段式 JWT，`{len:463,dot:3}`）与 `remember_username`，`console_token`/`conversationIdInfo`/`console_login_source` 均为 `null`；cookie 三键 `Hm_lvt_<占位符>`（统计类）/`locale`（↔ `LOCALE_COOKIE_NAME` / `default_language:"zh-Hans"`）/`APIVERSE_CAS_LOGOUT_URI`（↔ `cas_callback` / `logout_uri`）均为非凭证
3. **读取接入信息**：B 的对应管理接口路径未验证；已观测到的 B 侧字段：`/api/meta`（含 `tool_icons` 映射 10 条）、`/api/chat-messages`（请求体 6 字段：`response_mode`/`conversation_id`/`files`/`query`/`inputs`/`parent_message_id`）、`/api/chat-messages/<占位符>/stop`（中止对话）、`/api/conversations/<id>/name`、`/api/parameters`（7 组参数总表：人设文本 `opening_statement`/`card_config.auxiliary_welcome_message`、`agent_mode`（`prompt:null`、`enable_subagent:false`、`memory_config`、`strategy:"plan_act"`、`max_iteration:20`、`show_thought:true`、`long_term_policy_prompt:""`）、`tools` 15 项（10 内置 + 5 RPA）、`skill_tools` 9 项、`user_input_form:[]`/`file_upload_config`、`server`/`card_config`/`auth_config`/`agent_auth_config`/`skill_auth_config`、`system_parameters`）、`/api/site`（`enable_site:true`、`site.title:"AI办事助手"`、`prompt_public:false`、`show_workflow_steps:true`、`default_language:"zh-Hans"`、`plan:"basic"`）、`/api/active-count`（`{"data":{"task_count":0},"code":0,"message":"success"}`）、`/console/api/...` 工作空间管理面（`logout_uri` 与 `tool_icons` 同域）、`/console/api/workspaces/current`、前端路由构造 `m(a,i,p)`/`r`/`v`（`installed-apps/<占位符>/` 前缀、`completion-messages`、`chat-messages/<占位符>/stop`）、`console_token`（localStorage）→ `Authorization: Bearer`、`PUBLIC_API_PREFIX`/`API_PREFIX` 双前缀、`getPublicToken`/`setPublicToken`/`getPublicTokens`/`fetchAccessToken`→`access_token`/`getAccessToken`/`refreshAccessTokenOrRelogin`/`web_sso_auth_required`、`/passport`（`X-App-Code:<占位符>`、`Authorization: Bearer <占位符>`（可选）、`credentials:"include"`、`AbortSignal.timeout(1e5)`、`Map` 缓存键 `${appCode}:${token}`）、`CONVERSATION_ID_INFO`/`UUID_NIL`/`console_login_source`、`auth_types:["cas","db"]`、`default_auth_type:"cas"`、`is_allow_create_workspace:true`、`enable_marketplace:true`、`appCode` 三来源（`t.appCode`/`extractTokenFromPath()`/JWT `app_code`）与七路由段前缀（`chat-plus`/`chatbot-bubble`/`chat`/`chatbot`/`completion`/`workflow`/`embed-preview`）、`getDeploymentId()`→`x-deployment-id`、`credentials:"same-origin"`、`/system/auth/config`（`data.defaultMethod`、`/signin` 跳转、`credentials:"include"`）、`/audio-to-text` 三分支（`t.token`→`/audio-to-text`、`t.appId`+`installed`→`/installed-apps/<占位符>/audio-to-text`、`t.appId`其余→`/apps/<占位符>/audio-to-text`）、`LOCALE_COOKIE_NAME:"locale"`、常量导出大表（`DEFAULT_COMPLETION_PROMPT_CONFIG`/`TONE_LIST`/ratio 边界等）、框架内部常量（`NEXT_CACHE_*` 等）、模块 `447301` 检索默认参数（`faq_model:{top_k:5,score_threshold:.7}`/`text_dataset_model:{top_k:10,score_threshold:.7}`）、i18n 语言包（WisAgent 品牌：`account.studio:"WisAgent 工作室"`、`apiBasedExtension.linkUrl`→`docs.WisAgent.ai`）；B 的 `apiBasedExtension` 是出站方向（WisAgent 应用调用外部 API），与 A 的 `exp-api-access` 入站方向（第三方调用应用）不对应；具体接入面接口待验证
4. **记录下发的接入信息**：接入地址、协议形态、签名密钥、参数结构（如有）；密钥只由本人持有
5. **填入本地配置**：`B_UPSTREAM_BASE`、`B_APP_CODE`、`B_TOKEN`、`B_LOCAL_API_KEY`、`B_MODEL_ID`（只说填哪些项，不改 `.env.example` 文件本身），由使用者本人完成
6. **连通验证**：待验证

### 动作与观测位（B 侧）

以下7步负责读取 B 侧凭证字段并观测 SSE 响应帧；README 提示词代码块的7步负责 A 侧桥接启动与连通验证。

1. **CAS 登录**：从学校门户统一身份认证完成登录
2. **进入 B 对话页面**：浏览器访问 `/chat-plus/<占位符>`，以地址栏最终 URL 为准
3. **打开 DevTools**：F12 → Network → 勾选 Preserve log → 筛选 Fetch/XHR → 清空当前请求列表
4. **发送消息触发请求**：在对话框发一条任意消息，在 Network 列表中选中 `chat-messages` 请求行
5. **复制请求**：右键该请求行 → Copy → Copy as fetch
6. **在 Console 执行**：在同一页面 Console 中粘贴并执行（需同源会话态），观察 Response
7. **读取响应帧**：在 Response 中依次读取 `tool_execution`（工具调用）、`agent_thought`（思考过程）、`message_end`（收尾帧，含 `metadata.usage`）

---

## 2.3 响应样例区

| 接口 | 请求 | 返回字段 | 归属 |
|---|---|---|---|
| `/api/pc/develop/app/apiAccess/get` | `{}` 或 `{"app_id":"<占位符>"}` | `code:0` → 接入地址、协议形态、签名密钥、参数结构 | A |
| `/api/pc/develop/app/apiAccess/get` | `{}` 或 `{"app_id":"<占位符>"}` | `code:1` → `{"code":1,"message":"没有权限"}` | A |
| `/api/pc/develop/app/apiAccess/get` | — | `code:103` → `{"code":103,"message":"登录信息失效，请重新登录"}` | A |
| `/api/pc/develop/app/getPerm` | `{}` 或 `{"app_id":"<占位符>"}` | `code:0` → `role_id`、`modules` | A |
| `/api/pc/develop/app/getPerm` | `{}` 或 `{"app_id":"<占位符>"}` | `code:1` → `{"code":1,"message":"没有权限"}` | A |
| `/api/meta` | — | `tool_icons` 映射（10 条：`user_confirm`→`user_confirm`、`current_time`→`time`、`webscraper`→`webscraper`、`dataset_query`→`wis-rag`、`user_portal_query`→`portal_query`、`service_query`→`portal_query`、`weekday`→`time`、`localtime_to_timestamp`→`time`、`timestamp_to_localtime`→`time`、`timezone_conversion`→`time`） | B |
| `/api/parameters` | — | `{code:0, message:"success", data:{...}}` → `opening_statement`、`card_config.auxiliary_welcome_message`、`agent_mode`（`prompt:null`、`enable_subagent:false`、`memory_config`、`strategy:"plan_act"`、`max_iteration:20`、`show_thought:true`、`long_term_policy_prompt:""`）、`tools`(15: 10 内置+5 RPA)、`skill_tools`(9)、`user_input_form:[]`、`file_upload_config`、`server`、`card_config`、`auth_config`、`agent_auth_config`、`skill_auth_config`、`system_parameters` | B |
| `/api/site` | — | `{code:0, message:"success", data:{...}}` → `enable_site:true`、`site.title:"AI办事助手"`、`prompt_public:false`、`show_workflow_steps:true`、`default_language:"zh-Hans"`、`plan:"basic"` | B |
| `/api/active-count?task_type=fill_d…` | — | `{"data":{"task_count":0},"code":0,"message":"success"}` | B |
| `/api/chat-messages`（SSE `message_end`） | POST streaming | `data:{event:"message_end", id, metadata:{usage:{prompt_tokens:8368, completion_tokens:47, total_tokens:8415, currency:"USD"}}}` | B |
| `/system/auth/config` | GET `credentials:"include"` | `{code:0, data:{defaultMethod:"cas", ...}}` → `/signin` 跳转 | B |
| `/system-config` | GET `{isPublicAPI:!0}` | `{code:0, message:"success", data:{school_logo:<占位符>, system_copyright:"©河南中医药大学版权所有 | 豫ICP备05002492号-1", school_name:"河南中医药大学"}}` | B |
| `/passport` | GET `X-App-Code:<占位符>`、`Authorization: Bearer <占位符>`（可选）、`credentials:"include"` | `access_token` → `setPublicToken` | B |
| 本人 localStorage | 只读观测 | `Object.keys: ['token','remember_username']`；`console_token:null`、`conversationIdInfo:null`、`console_login_source:null`；`token` 形态 `{len:463,dot:3}` | B |
| 本人 cookie | 只读观测 | `document.cookie.split('; ')` 键名：`Hm_lvt_<占位符>`、`locale`、`APIVERSE_CAS_LOGOUT_URI`（三键均非凭证） | B |
| B 管理接口 | 待验证 | 待验证 | B |

判定点：看到 `code:0` → 接入信息已下发，进入步骤 4-6；看到 `code:1` → 当前角色对应的功能位未开通；看到 `code:103` → 会话已掉，回到步骤 1 重新登录。

---

## 2.4 A / B 差异列

| 维度 | A | B |
|---|---|---|
| 接入面接口 | `/api/pc/develop/app/apiAccess/get` | 待验证 |
| 功能位字段 | `apiAccessAvailable`（默认 `false`） | 未验证 |
| 索引条目 | `exp-api-access`（API 接口 / 签名密钥 / 仅开通单位可见） | 未验证 |
| 接入方向 | 入站（第三方调用应用） | 出站（WisAgent 应用调用外部 API，`apiBasedExtension`） |
| `app_id` 形态 | `/<app_id>/chat` | `/chat-plus/<占位符>` |
| Open API 对话接入 | 有（平台文案「第三方通过 Open API 对本应用发起对话的接入信息」） | 未验证 |
| 管理面 | `/develop` 配置域 | `/console/api/...` 工作空间级管理面线索 |
| 认证方式 | CAS | `auth_types:["cas","db"]`、`default_auth_type:"cas"` |
| 工作空间 | — | `is_allow_create_workspace:true` |
| 插件市场 | — | `enable_marketplace:true` |
| 登出 | — | `/console/api/logout` |
| 元数据接口 | — | `/api/meta`（含 `tool_icons` 映射 10 条） |
| 聊天接口 | — | `/api/chat-messages`（请求体 6 字段，含 `parent_message_id`） |
| 中止对话 | — | `/api/chat-messages/<占位符>/stop` |
| 会话命名 | — | `/api/conversations/<id>/name` |
| 参数配置 | — | `/api/parameters`（7 组参数总表，含 `system_parameters`） |
| 站点配置 | — | `/api/site`（`prompt_public:false`、`show_workflow_steps:true`） |
| 任务计数 | — | `/api/active-count`（`task_count:0`） |
| 路由构造 | — | `m(a,i,p)`/`r`/`v`（`installed-apps/<占位符>/` 前缀、`completion-messages`、`stop`） |
| 凭证链 | — | `console_token`→`Authorization: Bearer`、`PUBLIC_API_PREFIX`/`API_PREFIX`、`fetchAccessToken`→`access_token`、`getAccessToken`/`refreshAccessTokenOrRelogin`/`web_sso_auth_required` |
| `appCode` 来源 | — | 三来源：`t.appCode`/`extractTokenFromPath()`/JWT `app_code`；七路由段前缀 |
| 人设文本 | `loading_config.welcome_text` / `system_title` | `opening_statement` / `card_config.auxiliary_welcome_message` |
| `prompt_public` | — | `false`（`/api/site`） |
| `tool_icons` 复用 | — | `wis-rag`（`dataset_query`）、`portal_query`（`user_portal_query`/`service_query` 共用）、`time`（5 项共用） |
| 外部代码体系 | `code` + `message` 或 `data` | `code` / `message` / `data` |
| i18n 品牌 | 云犀OS | WisAgent（`account.studio:"WisAgent 工作室"`） |
| Next.js 头 | — | `credentials:"same-origin"`、`x-deployment-id`、Server Actions 头组 |
| 认证配置接口 | — | `/system/auth/config`（`data.defaultMethod`、`/signin`、`credentials:"include"`） |
| 语音转文字 | — | `/audio-to-text` 三分支（`t.token`/`t.appId`+`installed`/`t.appId`） |
| 常量表 | — | `LOCALE_COOKIE_NAME`/`DEFAULT_COMPLETION_PROMPT_CONFIG`/`TONE_LIST`/ratio 边界 |
| 框架内部常量 | — | `NEXT_CACHE_*` 等 |
| 检索默认参数 | — | 模块 `447301`：`faq_model:{top_k:5}`/`text_dataset_model:{top_k:10}` |
| 447301 导出全表 | — | 约 35 项（`audioToText`/`fetchAccessToken`/`fetchAppMeta`/`sendCompletionMessage`/`stopChatMessageResponding` 等） |
| 管理面接口族 | — | `/users`/`/user-groups`/`/roles`/`/workspaces`/`/system-config`/`/system/portal/service-cards`/`/system/portal/services` 等 |
| `/passport` | — | `X-App-Code`/`Authorization: Bearer`（可选）/`credentials:"include"`/`AbortSignal.timeout(1e5)`/`Map` 缓存键 `${appCode}:${token}`/`web_sso_auth_required`/`refreshAccessTokenOrRelogin` |
| `/system-config` 响应 | — | `school_logo`/`system_copyright:"©河南中医药大学版权所有 | 豫ICP备05002492号-1"`/`school_name:"河南中医药大学"` |
| 路由标题映射 | — | `getNavRouteDocumentPageTitle` 19 条 |
| localStorage 键 | — | 仅 `token`（三段式 JWT `{len:463,dot:3}`）/`remember_username`；`console_*` 均为 `null` |
| cookie 键 | — | 三键非凭证：`Hm_lvt_<占位符>`/`locale`/`APIVERSE_CAS_LOGOUT_URI` |

B 未观测到的环节标「未验证」。

---

## 2.5 脱敏与自检清单

- 密钥、cookie、真实 id 不落盘
- 凭证只由本人持有
- 本地密钥只由本人持有，不回显、不提交
- 文档只描述流程与字段名
- `.env` 已被 `.gitignore` 排除
- 服务只绑 `127.0.0.1`，不挂公网

---

## 文档索引

| 文档 | 说明 |
|---|---|
| [../README.md](../README.md) | 项目说明与快速开始 |
| [API.md](API.md) | 完整 API 参考 |
| [DEVELOP_ACCESS.md](DEVELOP_ACCESS.md) | 平台接入面与权限层探测记录 |
| [PERSONA_RESET.md](PERSONA_RESET.md) | 人设字段与注入链验证 |
| [ANALYSIS.md](ANALYSIS.md) | 接口逆向分析 |