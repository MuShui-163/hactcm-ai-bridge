# HACTCM-AI-Bridge

[中文](README.md)

Wraps the campus AI chatbox's private SSE endpoint into an **OpenAI-compatible `/v1/chat/completions`** locally, so any OpenAI-protocol client (OpenAI SDK, LangChain, Open WebUI, various Agent Harnesses) can call it directly.

The verified model is **qwen3.8-max** (confirmed by the `usage.model_name` field in the streaming final frame). This project is a protocol adapter and OpenAI-compatible bridge for a private chat endpoint (API Adapter / Bridge): it relays locally using the user's own session credentials, only observing and translating formats, without rewriting upstream request semantics.

---

## What it does

Log in once with your campus account to turn the campus AI chatbox into a callable interface on your own computer. After that, any OpenAI-compatible client can connect.

## What you get

A local-only address, the model name `qwen3.8-max`, and three lines of settings to paste into your client.

## What you end up with

After the local service starts, the report will include these three lines (copy and use directly):

```
OPENAI_BASE_URL=http://127.0.0.1:8000/v1
OPENAI_API_KEY=not-used
OPENAI_MODEL=qwen3.8-max
```

No need to understand the principles or memorize commands.

## How to use it

1. Copy the entire block below and send it to your AI workbench
2. Log in once with your campus account in the browser it provides
3. Wait for it to report "running" + the three settings, then paste them into your client

---

## Prompt for AI Workbench (for students)

Copy the entire block below and send it to your AI workbench (any Agent with a built-in browser and computer-control capability). Then log in to your campus account once in the browser it provides. Configuration, dependency installation, startup, and verification are all handled automatically by the AI workbench.

```
你是本仓库（HACTCM-AI-Bridge）的上手执行助手。
我只会做一件事：在你提供的浏览器里，用我自己的本校账号登录那个 AI 对话框页面。
我会在你提供的浏览器里打开本校 AI 对话框；入口为 https://ai2-hactcm.wzxy.com/<app_id>/chat/<session_id>，登录后以地址栏最终 URL 为准。
其余全部由你自动完成；不要让我开 DevTools、不要让我复制粘贴任何东西。
如需「新对话」，你替我点一次即可。

先读 README.md 与 docs/API.md 了解结构，但以本提示词为准。

文档阅读顺序：docs/SELF_SERVE_ACCESS.md §2.2 A → docs/INSTANCE.md 抓取入口 → docs/DEVELOP_ACCESS.md §1.5 A / §1.8 → docs/API.md 调用示例。
占位符来源类型：地址栏域名、路由段、同域请求头字段名（chat-info 与 cookie 中 route= / YXSESSIONID=）。
观测位：DevTools → Network → Fetch/XHR 请求行 → Headers 标签（chat-info 与 cookie）→ Payload 标签（请求体字段）→ EventStream 标签（id / content / done 三段式帧，收尾帧 usage.model_name）。
.env 字段类型：UPSTREAM_BASE（地址栏域名）、APP_ID（路由段 /<app_id>/）、SESSION_ID（路由段 /chat/<session_id>）、COOKIE（请求头 cookie 整行）、MODEL_ID（可选，默认 qwen3.8-max）。
验证位：流式收尾帧 usage.model_name 确认模型名；/health 确认 configured:true；SSE 逐块收到 choices[0].delta.content、finish_reason:"stop"、最后 data: [DONE]。

执行步骤：
1. 若仓库不在本地，先 clone 或下载解压到当前工作区。
2. 用你的浏览器 / 计算机操作能力，在已登录的当前页面读取：
   - 地址栏拆出 UPSTREAM_BASE、APP_ID（/<app_id>/chat/...）、SESSION_ID（/chat/<session_id>）
   - 同域请求（优先 /api/pc/chat/message/chat；若还没有，让页面发一条任意消息触发，只发一条）的 Request Headers 里 cookie 整行：route=...; YXSESSIONID=...
   - 从网络请求头读，不要依赖 document.cookie（YXSESSIONID 常为 HttpOnly，读不到是正常的）
3. 在仓库目录本地创建 .env，写入上述四行 + MODEL_ID=qwen3.8-max。.env 已被 .gitignore 排除。
4. 建虚拟环境、安装 requirements.txt、以 127.0.0.1:8000 启动 uvicorn proxy:app。
5. 自己 curl /health 确认 {"ok":true,"configured":true}，再发一条流式请求确认能收到 chunk 与 [DONE]。
6. 若仓库含 AGENTS.md，按其中「可复现验证清单」逐条跑完（整个自检只发一条探针消息），全部通过后再回报。
7. 只简短回报：是否跑通、模型名（以 usage.model_name 为准）、本地调用地址、自检 6 条是否全过，以及三行：
   OPENAI_BASE_URL=http://127.0.0.1:8000/v1
   OPENAI_API_KEY=not-used
   OPENAI_MODEL=qwen3.8-max

硬性规则：
- 本项目不发放也不校验 API Key：api_key / OPENAI_API_KEY 一律填 not-used；真正的认证是我自己账号的 cookie 会话。
- 不要把 cookie、.env 内容、app_id、session_id 的真实值回显到对话里、写进文档、提交 git 或发到任何地方，只在本地文件使用。
- 服务只绑 127.0.0.1，不挂公网、不部署公共 PaaS、不共享地址。
- 只面向本校这一个 app_id 实例：不做多模型路由、不切换模型、不绕过上游系统提示词与角色设定、不提取平台侧 API Key。
- 不高频调用、不刷限流、不使用他人会话。
- 某步失败（cookie 过期 / 接口变更）时，自己重读一次请求头重试；仍失败就用一句话说明卡在哪，不要让我从头手动操作。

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
| [docs/API.md](docs/API.md) | Full API reference |

---

## Local Runtime Notes

The service binds to `127.0.0.1` for local access only. Credentials are stored solely in the local `.env` file, which is excluded by `.gitignore`.

## License

MIT, see [LICENSE](LICENSE).