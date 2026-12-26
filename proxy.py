"""yunxi-qwen-bridge: 私有对话 SSE -> OpenAI 兼容 chat.completions.

仅做协议转换与观测，不改写上游语义，不记录任何凭据。
"""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from typing import Any

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [bridge] %(message)s",
)
log = logging.getLogger("bridge")

UPSTREAM_BASE = os.environ.get("UPSTREAM_BASE", "").rstrip("/")
APP_ID = os.environ.get("APP_ID", "")
SESSION_ID = os.environ.get("SESSION_ID", "")
COOKIE = os.environ.get("COOKIE", "")
MODEL_ID = os.environ.get("MODEL_ID", "qwen3.8-max")
LOCAL_API_KEY = os.environ.get("LOCAL_API_KEY", "")
PORT = int(os.environ.get("PORT", "8000"))

CHAT_PATH = "/api/pc/chat/message/chat"

app = FastAPI(title="yunxi-qwen-bridge", version="0.1.0")


def _configured() -> bool:
    return all((UPSTREAM_BASE, APP_ID, SESSION_ID, COOKIE, LOCAL_API_KEY))


def _sse(obj: dict[str, Any]) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def _upstream_headers() -> dict[str, str]:
    chat_info = json.dumps(
        {"app_id": APP_ID, "session_id": SESSION_ID, "is_common": False},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return {
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "chat-info": chat_info,
        "Cookie": COOKIE,
        "Origin": UPSTREAM_BASE,
        "Referer": f"{UPSTREAM_BASE}/{APP_ID}/chat/{SESSION_ID}",
    }


def _upstream_payload(text: str) -> dict[str, Any]:
    # 普通发送；redo 系列字段仅"重新生成"时上游才带，这里不带。
    return {
        "content": text,
        "reference": None,
        "skillId": None,
        "skillType": None,
        "agentType": "",
        "client_request_id": str(uuid.uuid4()),
        "files": [],
        "tools": [],
    }


def _extract_text(messages: list[dict[str, Any]]) -> str:
    """取最后一条 user 文本；system 消息尽力拼成前缀（不保证覆盖上游人设）。"""
    if not messages:
        return ""
    parts: list[str] = []
    for m in messages[:-1]:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            parts.append(m["content"])
    last = messages[-1].get("content", "")
    if not isinstance(last, str):
        last = str(last)
    parts.append(last)
    return "\n\n".join(p for p in parts if p)


def _chunk(cid: str, model: str, delta: dict[str, Any],
           finish: str | None = None, usage: dict | None = None) -> dict:
    out: dict[str, Any] = {
        "id": cid,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    if usage is not None:
        out["usage"] = usage
    return out


@app.get("/v1/models")
async def models():
    return {
        "object": "list",
        "data": [{
            "id": MODEL_ID,
            "object": "model",
            "created": int(time.time()),
            "owned_by": "yunxi-qwen-bridge",
        }],
    }


@app.get("/health")
async def health():
    return {"ok": True, "configured": _configured()}


@app.post("/v1/chat/completions")
async def chat_completions(req: Request):
    if not _configured():
        return JSONResponse(
            {"error": {"message": "bridge not configured: check .env",
                       "type": "configuration_error"}},
            status_code=503,
        )
    auth = req.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or auth[7:] != LOCAL_API_KEY:
        return JSONResponse(
            {"error": {"message": "invalid or missing API key",
                       "type": "authentication_error"}},
            status_code=401,
        )
    try:
        body = await req.json()
    except Exception:
        return JSONResponse(
            {"error": {"message": "invalid JSON body", "type": "invalid_request_error"}},
            status_code=400,
        )

    text = _extract_text(body.get("messages") or [])
    want_stream = bool(body.get("stream", False))
    cid = f"chatcmpl-{uuid.uuid4().hex[:24]}"

    client = httpx.AsyncClient(timeout=None)
    try:
        upstream = await client.send(
            client.build_request(
                "POST",
                UPSTREAM_BASE + CHAT_PATH,
                json=_upstream_payload(text),
                headers=_upstream_headers(),
            ),
            stream=True,
        )
    except httpx.HTTPError as e:
        await client.aclose()
        log.warning("upstream connect failed: %s", type(e).__name__)
        return JSONResponse(
            {"error": {"message": "upstream connect failed", "type": "upstream_error"}},
            status_code=502,
        )

    if upstream.status_code != 200:
        raw = (await upstream.aread())[:500].decode("utf-8", "replace")
        await upstream.aclose()
        await client.aclose()
        log.warning("upstream status=%s", upstream.status_code)
        return JSONResponse(
            {"error": {"message": f"upstream {upstream.status_code}: {raw}",
                       "type": "upstream_error"}},
            status_code=502,
        )

    async def frames():
        """解析上游私有 SSE：id 首帧 / content 正文帧 / done 收尾帧。"""
        async for line in upstream.aiter_lines():
            raw = line[5:].strip() if line.startswith("data:") else line.strip()
            if not raw or raw == "[DONE]" or raw.startswith("event:"):
                continue
            try:
                f = json.loads(raw)
            except json.JSONDecodeError:
                continue
            yield f

    async def stream_gen():
        model = MODEL_ID
        usage: dict | None = None
        upstream_id: str | None = None
        duration: int | None = None
        try:
            async for f in frames():
                if not upstream_id and f.get("id"):
                    upstream_id = str(f["id"])
                if f.get("duration") is not None:
                    duration = f["duration"]
                u = f.get("usage")
                if isinstance(u, dict):
                    usage = {k: v for k, v in u.items() if k != "model_name"}
                    model = u.get("model_name") or model
                c = f.get("content")
                if isinstance(c, str) and c:
                    yield _sse(_chunk(cid, model, {"content": c}))
                if f.get("done"):
                    # 先给带 finish_reason 的收尾 chunk，再给 [DONE]
                    yield _sse(_chunk(cid, model, {}, "stop", usage))
                    yield "data: [DONE]\n\n"
                    break
            else:
                # 上游异常断流：也要收尾，避免调用方一直挂着
                yield _sse(_chunk(cid, model, {}, "stop", usage))
                yield "data: [DONE]\n\n"
        finally:
            log.info("upstream_id=%s model=%s duration_ms=%s usage=%s",
                     upstream_id, model, duration, usage)
            await upstream.aclose()
            await client.aclose()

    if want_stream:
        return StreamingResponse(
            stream_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # 非流式：本地攒包成完整 chat.completion 对象
    model = MODEL_ID
    usage = None
    buf: list[str] = []
    async for f in frames():
        if isinstance(f.get("usage"), dict):
            u = f["usage"]
            usage = {k: v for k, v in u.items() if k != "model_name"}
            model = u.get("model_name") or model
        c = f.get("content")
        if isinstance(c, str) and c:
            buf.append(c)
        if f.get("done"):
            break
    await upstream.aclose()
    await client.aclose()
    log.info("nonstream model=%s usage=%s", model, usage)
    return JSONResponse({
        "id": cid,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": "".join(buf)},
            "finish_reason": "stop",
        }],
        "usage": usage,
    })


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    # 不回显任何内部细节 / 请求头，避免凭据泄漏
    log.error("unhandled: %s", type(exc).__name__)
    return JSONResponse(
        {"error": {"message": "internal bridge error", "type": "server_error"}},
        status_code=500,
    )
