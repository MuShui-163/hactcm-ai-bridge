# HACTCM-AI-Bridge

This repository documents the interfaces, fields, configuration structures, and response samples for two AI projects at Henan University of Chinese Medicine — A ("AI Counselor") and B ("AI Assistant") — layer by layer, showing what was measured.

It also provides a self-serve credential acquisition flow: after logging in with your own legitimate account, read the access information and signing keys issued by the platform to that account, and configure each side independently.

On this basis, subsequent verification: whether the caller can self-transmit `system`, override application configuration, and unbind the default Agent.

[中文](README.md)

Wraps the campus AI chatbox's private SSE endpoint into an **OpenAI-compatible `/v1/chat/completions`** locally, so any OpenAI-protocol client (OpenAI SDK, LangChain, Open WebUI, various Agent Harnesses) can call it directly.

The verified model is **qwen3.8-max** (confirmed by the `usage.model_name` field in the streaming final frame). This project is a protocol adapter and OpenAI-compatible bridge for a private chat endpoint (API Adapter / Bridge): it relays locally using the user's own session credentials, only observing and translating formats, without rewriting upstream request semantics.

---

## What it does

Log in once with your campus account to turn the campus AI chatbox into a callable interface on your own computer. Both instances work. After that, any OpenAI-compatible client can connect.

## What you get

A local-only address, the model name `qwen3.8-max`, and three lines of settings to paste into your client.

## What you end up with

After the local service starts, the report will include these two sets of three lines (copy and use directly):

A-side (AI Counselor):
```
OPENAI_BASE_URL=http://127.0.0.1:8000/v1
OPENAI_API_KEY=<your_local_api_key>
OPENAI_MODEL=qwen3.8-max
```

B-side (AI Assistant):
```
OPENAI_BASE_URL=http://127.0.0.1:8001/v1
OPENAI_API_KEY=<your_local_api_key>
OPENAI_MODEL=<your_local_model_name>
```

Each address has its own self-set key, and the B-side model name is also self-configured locally. No need to understand the principles or memorize commands.

## How to use it

1. Copy the entire block below and send it to your AI workbench; it will find this repository and follow the instructions inside
2. Log in once with your campus account in the browser it provides
3. The workbench auto-selects A or B based on your login entry point, reports the corresponding three-line settings, and you paste them into your client

---

## Prompt for AI Workbench (for students)

Copy the entire block below and send it to your AI workbench (any Agent with a built-in browser and computer-control capability). Then log in to your campus account once in the browser it provides. Configuration, dependency installation, startup, and verification are all handled automatically by the AI workbench.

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

## Documentation Index

| Document | Content |
|---|---|
| [README.md](README.md) | Chinese README |
| [AGENTS.md](AGENTS.md) | AI Agent repository description |
| [docs/SELF_SERVE_ACCESS.md](docs/SELF_SERVE_ACCESS.md) | Self-serve credential acquisition flow |
| [docs/INSTANCE.md](docs/INSTANCE.md) | Instance A verified configuration |
| [docs/INSTANCE_B.md](docs/INSTANCE_B.md) | Instance B verified configuration |
| [docs/DEVELOP_ACCESS.md](docs/DEVELOP_ACCESS.md) | Access surface and permission layer record |
| [docs/PERSONA_RESET.md](docs/PERSONA_RESET.md) | Persona field and injection chain verification |
| [docs/ANALYSIS.md](docs/ANALYSIS.md) | Reverse-engineering analysis |
| [docs/API.md](docs/API.md) | A-side API reference |
| [docs/API_B.md](docs/API_B.md) | B-side API reference |

---

## Local Runtime Notes

The service binds to `127.0.0.1` for local access only. Credentials are stored solely in the local `.env` file, which is excluded by `.gitignore`. A-side port 8000, B-side port 8001.

## License

MIT, see [LICENSE](LICENSE).