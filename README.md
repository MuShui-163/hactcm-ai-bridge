# HACTCM-AI-Bridge

本仓库汇总对河南中医药大学两个 AI 项目（A「AI辅导员」、B「AI办事助手」）的接口、字段、配置结构与响应样例，逐层展示测到了什么。
同时给出自助凭证获取流程：使用本人合法登录后，读取平台下发给该账号的对应接入信息与签名密钥，各自配置、各自使用。
在上述基础上，后续验证：调用方能否自传 `system`、覆盖应用配置、解绑默认 Agent。

[English](README.en.md)

把本校 AI 对话框的私有 SSE 接口，在本地封装成 **OpenAI 兼容的 `/v1/chat/completions`**，让任何支持 OpenAI 协议的客户端（OpenAI SDK、LangChain、Open WebUI、各类 Agent Harness）可以直接调用。

实测模型为 **qwen3.8-max**（由流式收尾帧 `usage.model_name` 实锤）。本项目是私有对话接口的协议适配与 OpenAI 兼容封装（API Adapter / Bridge）：以自有会话凭据做本地中继，只做观测与格式翻译，不改写上游请求语义。

---

## 能干什么

用你自己的本校账号登录一次，把校内 AI 对话框变成能在自己电脑上调用的接口，两个实例都能用，之后任何支持 OpenAI 的客户端都能连。

## 能获得什么

一个只在你本机的地址、模型名 `qwen3.8-max`、以及三行填到客户端里的设置。

## 最后拿到什么

本地服务跑起来后，回报里会有这两组三行（直接复制用）：

A 侧（AI辅导员）：
```
OPENAI_BASE_URL=http://127.0.0.1:8000/v1
OPENAI_API_KEY=<your_local_api_key>
OPENAI_MODEL=qwen3.8-max
```

B 侧（AI办事助手）：
```
OPENAI_BASE_URL=http://127.0.0.1:8001/v1
OPENAI_API_KEY=<your_local_api_key>
OPENAI_MODEL=<your_local_model_name>
```

两个地址各有一把自己定的密钥、B 那边的名字也是自己本机定的。不用懂原理，也不用记命令。

## 怎么去使用

1. 复制下面整段，发给你用的 AI 工作台；它会自己去找这个仓库并按里面的说明做
2. 在它提供的浏览器里登录一次自己的账号
3. 工作台按你登录的入口自动选 A 或 B，回报对应的三行设置，填进客户端即可

---

## 给 AI 工作台的提示词（同学用）

复制下面整段发给你所用的 AI 工作台（自带内核浏览器、能操作电脑的 Agent），再按它要求在它提供的浏览器里登录一次自己的账号即可。配置、依赖安装、启动、验证全部由 AI 工作台自动完成。

```
先打开或克隆这个仓库：https://github.com/MuShui-163/hactcm-ai-bridge，读 AGENTS.md 与 README.md 的文档索引，按仓库里的上手步骤执行。
我只会做一件事：在你提供的浏览器里，用我自己的本校账号登录那个 AI 对话框页面。
其余全部由你自动完成；不要让我开 DevTools、不要让我复制粘贴任何东西。
我会在你提供的浏览器里打开本校 AI 对话框；两个入口为 https://ai2-hactcm.wzxy.com/<app_id>/chat/<session_id> 与 https://aibanshi.hactcm.edu.cn/chat-plus/<app_code>，登录后以地址栏最终 URL 为准。
如需「新对话」，你替我点一次即可。

先读 README.md 与 docs/API.md / docs/API_B.md 了解结构，但以本提示词为准。

文档阅读顺序（按最终 URL 判定 A 或 B）：
A → docs/SELF_SERVE_ACCESS.md §2.2 A → docs/INSTANCE.md 抓取入口 → docs/DEVELOP_ACCESS.md §1.5 A / §1.8 → docs/API.md 调用示例
B → docs/SELF_SERVE_ACCESS.md §2.2 B 动作与观测位 → docs/INSTANCE_B.md 抓取入口 → docs/DEVELOP_ACCESS.md §1.5 B / §1.6 B → docs/API_B.md 调用示例
占位符来源类型：地址栏域名、路由段、同域请求头字段名（A：chat-info 与 cookie 中 route= / YXSESSIONID=；B：localStorage 键名 token、JWT payload 字段、请求头 Authorization 与 X-App-Code）。
观测位：DevTools → Network → Fetch/XHR 请求行 → Headers 标签（A：chat-info 与 cookie；B：Authorization 与 X-App-Code）→ Payload 标签（请求体字段）→ EventStream 标签（A：id / content / done 三段式帧，收尾帧 usage.model_name；B：tool_execution / agent_thought / message_end，收尾帧 metadata.usage）。
.env 字段类型：A 侧 UPSTREAM_BASE（地址栏域名）、APP_ID（路由段 /<app_id>/）、SESSION_ID（路由段 /chat/<session_id>）、COOKIE（请求头 cookie 整行）、LOCAL_API_KEY（本人自定）、MODEL_ID（可选，默认 qwen3.8-max）、TOOL_BRIDGE_ENABLED（可选，默认关闭）；B 侧 B_UPSTREAM_BASE（地址栏域名）、B_APP_CODE（路由段 /chat-plus/<app_code>/）、B_TOKEN（localStorage token 键值）、B_LOCAL_API_KEY（本人自定）、B_MODEL_ID（可选，默认 qwen3.8-max）、B_TOOL_BRIDGE_ENABLED（可选，默认关闭）。
验证位：A 侧流式收尾帧 usage.model_name 确认模型名、/health 确认 configured:true、端口 8000；B 侧 message_end 收尾帧 metadata.usage、/health 确认 configured:true、端口 8001；两侧 SSE 逐块收到 choices[0].delta.content、finish_reason:"stop"、最后 data: [DONE]。

执行步骤：
1. 若仓库不在本地，先按上面的地址 clone 或下载解压到当前工作区。
2. 按最终 URL 判定 A 或 B，各自读取对应字段：
   A：地址栏拆出 UPSTREAM_BASE、APP_ID（/<app_id>/chat/...）、SESSION_ID（/chat/<session_id>）；同域请求（优先 /api/pc/chat/message/chat；若还没有，让页面发一条任意消息触发，只发一条）的 Request Headers 里 cookie 整行：route=...; YXSESSIONID=...；从网络请求头读，不要依赖 document.cookie（YXSESSIONID 常为 HttpOnly，读不到是正常的）
   B：地址栏拆出 B_UPSTREAM_BASE、B_APP_CODE（/chat-plus/<app_code>/）；localStorage 的 token 键值（三段式 JWT）；从 Network 请求头读 Authorization: Bearer ... 与 X-App-Code: ...
3. 在仓库目录本地创建 .env，写入对应侧的变量。A 侧四项 + LOCAL_API_KEY（本人自定）+ MODEL_ID=qwen3.8-max；B 侧三项 + B_LOCAL_API_KEY（本人自定）+ B_MODEL_ID=qwen3.8-max。密钥在本机生成，不回显到对话。.env 已被 .gitignore 排除。
4. 建虚拟环境、安装 requirements.txt。A 侧以 127.0.0.1:8000 启动 uvicorn proxy:app；B 侧以 127.0.0.1:8001 启动 uvicorn proxy_b:app。
5. 自己 curl /health 确认 {"ok":true,"configured":true}，再发一条流式请求（带 Authorization: Bearer <本机 .env 里自己定的那把>）确认能收到 chunk 与 [DONE]。
6. 若仓库含 AGENTS.md，按其中对应侧的「可复现验证清单」逐条跑完（整个自检只发一条探针消息），全部通过后再回报。
7. 只简短回报：是否跑通、模型名（A 以 usage.model_name 为准，B 以 B_MODEL_ID 为准）、本地调用地址、自检 6 条是否全过，以及三行：
   A 侧：
   OPENAI_BASE_URL=http://127.0.0.1:8000/v1
   OPENAI_API_KEY=<your_local_api_key>
   OPENAI_MODEL=qwen3.8-max
   B 侧：
   OPENAI_BASE_URL=http://127.0.0.1:8001/v1
   OPENAI_API_KEY=<your_local_api_key>
   OPENAI_MODEL=<your_local_model_name>

硬性规则：
- 本项目校验本地密钥：api_key / OPENAI_API_KEY 填本机 .env 里自己定的那把（A 侧 LOCAL_API_KEY，B 侧 B_LOCAL_API_KEY），不回显、不提交；真正的上游认证是我自己账号的会话（A 侧 cookie，B 侧 Bearer token）。
- 不要把 cookie、token、.env 内容、app_id、session_id、app_code 的真实值回显到对话里、写进文档、提交 git 或发到任何地方，只在本地文件使用。
- 服务只绑 127.0.0.1，不挂公网、不部署公共 PaaS、不共享地址。
- 只面向本校实例：不做多模型路由、不切换模型、不绕过上游系统提示词与角色设定、不提取平台侧 API Key。
- 不高频调用、不刷限流、不使用他人会话。
- 某步失败（cookie / token 过期、接口变更）时，自己重读一次请求头重试；仍失败就用一句话说明卡在哪，不要让我从头手动操作。

语气：中文，简短汇报，不解释原理。
```

---

## 文档索引

| 文档 | 内容 |
|---|---|
| [README.en.md](README.en.md) | 英文版 README |
| [AGENTS.md](AGENTS.md) | AI Agent 仓库描述 |
| [docs/SELF_SERVE_ACCESS.md](docs/SELF_SERVE_ACCESS.md) | 自助凭证获取流程 |
| [docs/INSTANCE.md](docs/INSTANCE.md) | 实例 A 实测配置 |
| [docs/INSTANCE_B.md](docs/INSTANCE_B.md) | 实例 B 实测配置 |
| [docs/DEVELOP_ACCESS.md](docs/DEVELOP_ACCESS.md) | 接入面与权限层记录 |
| [docs/PERSONA_RESET.md](docs/PERSONA_RESET.md) | 人设字段与注入链验证 |
| [docs/ANALYSIS.md](docs/ANALYSIS.md) | 接口逆向分析 |
| [docs/API.md](docs/API.md) | A 侧 API 参考 |
| [docs/API_B.md](docs/API_B.md) | B 侧 API 参考 |

---

## 本地运行说明

服务绑定 `127.0.0.1`，仅本地访问。凭据仅存本地 `.env`，已被 `.gitignore` 排除，A 侧端口 8000，B 侧端口 8001。

## 许可

MIT，见 [LICENSE](LICENSE)。
