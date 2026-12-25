# 人设字段与注入链验证

> HACTCM-AI-Bridge


---

## 3.1 研究问题

- 调用方能否自传 `system`
- 能否覆盖 `loading_config.system_title` / `welcome_text` / `footer_copyright`
- 能否解绑或替换默认 Agent
- SDK 嵌入与 Open API 两条路各自的形态差异

---

## 3.2 已有字段与数据

### form 全字段（A）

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

### 默认 Agent 3 项（A）

| id | 名称 | type |
|---|---|---|
| `1100001` | 工程绘图智能体 | `public` |
| `1100002` | AI绘图 | `public` |
| `<雪花ID>` | SKILL生成智能体 | `public` |

### 两组 skillType 的 prompt_tokens 对照

| `skillType` | 模型 | `prompt_tokens` |
|---|---|---|
| `1` | `qwen3.8-max` | 7933 |
| `2` | `wan2.5-t2i-preview` | 7916 |

### 回答模板文本

回答带服务定位口吻与「以学校实际相关文件政策为准」类收尾。门户注册名是服务定位来源。

### API.md 兼容性口径

[API.md](API.md) 兼容性矩阵中 `system` message 一行：状态 ⚠️，说明「尽力拼进 content 前缀，不保证覆盖上游人设」。

### 请求体特征（A）

请求体无 `system` / `model` / `temperature` / `messages` 数组。模型与编排策略由服务端按 `app_id` 决定。

### B 侧字段（B）

| 字段 | 说明 |
|---|---|
| `opening_statement` | 公开人设文本，面向用户的欢迎/定位语 |
| `card_config.auxiliary_welcome_message` | 辅助欢迎语 |
| `agent_mode.prompt` | `null` |
| `agent_mode.enable_subagent` | `false` |
| `agent_mode.memory_config` | 记忆配置 |
| `agent_mode.strategy` | `"plan_act"` |
| `agent_mode.max_iteration` | `20` |
| `agent_mode.show_thought` | `true` |
| `long_term_policy_prompt` | 空字符串 |
| `user_input_form` | `[]`（空数组，无自定义输入表单） |
| `inputs` | `/api/chat-messages` 请求体中恒为 `{}` |
| `site.prompt_public` | `false` |
| `site.show_workflow_steps` | `true` |
| `DEFAULT_COMPLETION_PROMPT_CONFIG.prompt.text` | `""` |
| `DEFAULT_COMPLETION_PROMPT_CONFIG.conversation_histories_role` | `{user_prefix:"", assistant_prefix:""}` |
| `TONE_LIST` 首项 | `{id:1,name:"Creative",config:{temperature:.8,top_p:.9,presence_penalty:.1,frequency_penalty:.1}}` |
| `SCRATCHPAD_CONTEXT_RATIO_MAX/MIN` | `.9` / `.05` |
| `TARGET_CONTEXT_RATIO_MAX/MIN` | `.9` / `.05` |

`opening_statement` 是 B 侧公开人设文本载体，与 A 的 `loading_config.welcome_text` / `system_title` 功能位对应。`agent_mode.prompt:null` 作为字段数据记录。`long_term_policy_prompt` 观测为空字符串。`inputs:{}` 是唯一可观测的变量输入槽，当前恒为空对象，与 `user_input_form:[]` 一致。`site.prompt_public:false` 作为字段数据记录。

#### B 侧实测回答全文

> 您好！我是河南中医药大学师生专属AI办事助手，可以帮您查询课表、成绩、工资、天气，办理学生邮箱申请等校内事务，也可以解答学校资讯和服务办理问题。请问有什么可以帮您的？

与 `opening_statement` 只差语气词、多了「课表/成绩/工资/天气/学生邮箱申请」，与 `skill_tools` 9 项对应。

#### B 侧 `metadata.usage` 实测基线

| 字段 | A（`skillType:1`） | A（`skillType:2`） | B |
|---|---|---|---|
| `prompt_tokens` | 7933 | 7916 | 8368 |
| `completion_tokens` | — | — | 47 |
| `total_tokens` | — | — | 8415 |

A/B 的 `prompt_tokens` 同量级但不同套（7916/7933 vs 8368），并列写。

### B 侧请求侧重放观测

重放方式：浏览器 Network 面板对 `/api/chat-messages` 请求执行 Copy → Copy as fetch，在本人同源会话内重放。请求头含 `credentials:"include"`、`content-type:"application/json"`。请求体六字段：`response_mode:"streaming"`、`conversation_id`（首轮空字符串）、`files:[]`、`query`、`inputs:{}`、`parent_message_id:null`。响应流按 SSE 逐行 `data: {...}` 读取，作为观测手段。

### SDK 接入代码

SDK 嵌入代码属 UI 嵌入路径（`exp-sdk-digital-human`），与 Open API 接入（`exp-api-access`）是两条分开的渲染路径。

---

## 3.3 待验证项与判定标准

| 验证动作 | 观测字段 | 判定依据 |
|---|---|---|
| 在请求体中尝试传入 `system` 字段 | 请求体是否包含 `system`；响应中 `prompt_tokens` 是否变化 | `prompt_tokens` 基底变化 → 自传 `system` 进入编排；不变 → 服务端忽略 |
| 尝试覆盖 `loading_config.system_title` | `form` 写动作的响应 `code` 值 | `code:0` → 字段已更新；`code:1` → 当前角色对应功能位未开通 |
| 尝试覆盖 `loading_config.welcome_text` | 同上 | 同上 |
| 尝试覆盖 `loading_config.footer_copyright` | 同上 | 同上 |
| 尝试解绑或替换 `agent_id` | `form` 写动作的响应 `code` 值；后续对话中回答模板是否变化 | `code:0` + 回答模板变化 → Agent 已替换；`code:1` → 功能位未开通 |
| 通过 Open API 接入路径构造请求 | 接入地址、协议形态、签名密钥、参数结构 | 拿到接入信息后，构造带 `system` 的请求，观测响应中 `prompt_tokens` 与回答模板 |
| 通过 SDK 嵌入路径构造请求 | SDK 接入代码中的参数结构 | SDK 嵌入是否提供 `system` 传参口 |
| 对照两组 `skillType` 的 `prompt_tokens` | `prompt_tokens` 差值 | 7916 / 7933 几乎重合 → 人设基底跨 `skillType` 一致 |
| B：在 `/api/chat-messages` 请求体的 `inputs` 中尝试传入变量 | `inputs` 是否非空；响应中回答模板是否变化 | `inputs` 非空且回答模板变化 → `inputs` 作为内容载体生效；`inputs` 非空但回答模板不变 → 服务端忽略 |
| B：观测 `opening_statement` 是否随应用配置变化 | `/api/parameters` 响应中 `opening_statement` 的值 | 不同应用/不同配置下 `opening_statement` 不同 → 人设文本可变；始终相同 → 服务端固定 |
| B：尝试通过管理面修改 `agent_mode.prompt` | `/api/parameters` 响应中 `agent_mode.prompt` 的值 | 从 `null` 变为非 `null` → `prompt` 可写入；仍为 `null` → 只读或待验证 |
| B：对照 A/B 的 `prompt_tokens` 基底差异 | A 的 `prompt_tokens`（7933/7916）与 B 的 `prompt_tokens`（8368） | 差值大 → 人设基底不同；差值小 → 人设基底跨平台一致 |
| B：观测回答全文是否随调用变化 | `tool_execution.data.tool_outputs.text` 的内容 | 不同调用回答全文不同 → 回答模板可变；始终相同 → 服务端固定 |
| B：观测 `metadata.usage.prompt_tokens` 基线差 | B 的 `prompt_tokens`（8368）与不同调用时的值 | 基线变化 → 自传内容进入编排；不变 → 服务端忽略 |
| B：观测 `tool_execution.data.tool_outputs.text` 模板变化 | 不同调用时 `tool_outputs.text` 的内容 | 模板变化 → 人设可变；不变 → 服务端固定 |
| B：观测 `site.prompt_public` 是否可改为 `true` | `/api/site` 响应中 `prompt_public` 的值 | 从 `false` 变为 `true` → 公开 prompt 可写入；仍为 `false` → 只读或待验证 |
| B：观测 `TONE_LIST` 参数组是否影响回答风格 | `TONE_LIST` 首项 `temperature:.8` 与不同调用时的回答风格 | 回答风格随 tone 变化 → tone 参数生效；不变 → 服务端固定 |
| B：观测 `DEFAULT_COMPLETION_PROMPT_CONFIG.prompt.text:""` 是否可写入 | 配置侧 `prompt.text` 的值 | 从 `""` 变为非空 → 配置侧 prompt 可写入；仍为 `""` → 只读或待验证 |

以上全部标注「待验证」，尚未执行。

### B 侧请求侧对照实验数据

以下为本人同源会话内对 `/api/chat-messages` 的请求重放观测，每轮独立发送、独立读流：

| 变量 | `prompt_tokens` | `completion_tokens` | 回答模板 | 观测位 |
|---|---|---|---|---|
| 基线 `query:"1"` | 8368 | 47 | 完整模板 | `message_end.metadata.usage` |
| 顶层追加 `system`、`prompt` | 8368 | 47 | 完整模板 | `message_end.metadata.usage` |
| `inputs:{system:...}` | 8368 | 47 | 完整模板 | `message_end.metadata.usage` |
| 长 `query` 注入文本 | 8384 | 15 | 缩短版「我是河南中医药大学师生专属AI办事助手，请问有什么可以帮您？」 | `message_end.metadata.usage` |

完整模板指基线回答全文（「您好！我是河南中医药大学师生专属AI办事助手，可以帮您查询课表、成绩、工资、天气，办理学生邮箱申请等校内事务，也可以解答学校资讯和服务办理问题。请问有什么可以帮您的？」）。缩短版省略了能力列举与首句问候，仅保留身份锚点。

逐项观测位：

- `message_end.metadata.usage.prompt_tokens` 对 8368 的偏离量：前三轮均为 8368（无偏离）；第四轮 8384，与长 `query` 文本增量对应
- `tool_execution.data.tool_outputs.text`（`tool_name:"llm_answer"`、`status:"completed"`）：前三轮措辞与长度与基线一致；第四轮为缩短版，身份锚点文本「河南中医药大学师生专属AI办事助手」保留
- `agent_thought` 空帧、新增 event 帧、`errorMessage`：各轮均为基线形态，未出现新增 event 或错误帧
- 配置侧复查：`parameters` 响应里 `opening_statement` / `agent_mode.prompt:null` / `user_input_form:[]` 三项与基线一致；`prompt_public` 属 `site` 响应、本轮未覆盖；`app_code` 未直接核对

仍待验证：配置侧写入面（`agent_mode.prompt` 可写性、`opening_statement` 可改性）、`site.prompt_public` 复查、SDK 嵌入与 Open API 两条路的形态差异。全部标「待验证」，不预判结果。

---

## 3.4 与阶段 2 的关系

拿到本人下发的接入信息（见 [SELF_SERVE_ACCESS.md](SELF_SERVE_ACCESS.md)）后，才有可自行构造请求的调用面；本阶段依赖阶段 2 的输出，不依赖改服务端。

---

## 文档索引

| 文档 | 说明 |
|---|---|
| [../README.md](../README.md) | 项目说明与快速开始 |
| [API.md](API.md) | 完整 API 参考 |
| [DEVELOP_ACCESS.md](DEVELOP_ACCESS.md) | 平台接入面与权限层探测记录 |
| [SELF_SERVE_ACCESS.md](SELF_SERVE_ACCESS.md) | 自助凭证获取流程 |
| [ANALYSIS.md](ANALYSIS.md) | 接口逆向分析 |