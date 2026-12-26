"""wisagent-bridge: B 侧私有对话 SSE -> OpenAI 兼容 chat.completions.

仅做协议转换与观测，不改写上游语义，不记录任何凭据。
与 proxy.py（A 侧）并列，互不导入，绑端口 8001。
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
    format="%(asctime)s %(levelname)s [bridge-b] %(message)s",
)
log = logging.getLogger("bridge-b")

B_UPSTREAM_BASE = os.environ.get("B_UPSTREAM_BASE", "").rstrip("/")
B_APP_CODE = os.environ.get("B_APP_CODE", "")
B_TOKEN = os.environ.get("B_TOKEN", "")
B_MODEL_ID = os.environ.get("B_MODEL_ID", "qwen3.8-max")
B_LOCAL_API_KEY = os.environ.get("B_LOCAL_API_KEY", "")
B_PORT = int(os.environ.get("B_PORT", "8001"))

CHAT_PATH = "/api/chat-messages"

app = FastAPI(title="wisagent-bridge", version="0.1.0")

_last_conversation_id: str = ""


def _configured() -> bool:
    return all((B_UPSTREAM_BASE, B_APP_CODE, B_TOKEN, B_LOCAL_API_KEY))


def _sse(obj: dict[str, Any]) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def _upstream_headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Authorization": f"Bearer {B_TOKEN}",
        "X-App-Code": B_APP_CODE,
    }


def _upstream_payload(text: str) -> dict[str, Any]:
    return {
        "response_mode": "streaming",
        "conversation_id": _last_conversation_id,
        "files": [],
        "query": text,
        "inputs": {},
        "parent_message_id": None,
    }


def _extract_text(messages: list[dict[str, Any]]) -> str:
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
            "id": B_MODEL_ID,
            "object": "model",
            "created": int(time.time()),
            "owned_by": "wisagent-bridge",
        }],
    }


@app.get("/health")
async def health():
    return {"ok": True, "configured": _configured()}


@app.post("/v1/chat/completions")
async def chat_completions(req: Request):
    global _last_conversation_id

    if not _configured():
        return JSONResponse(
            {"error": {"message": "bridge not configured: check .env",
                        "type": "configuration_error"}},
            status_code=503,
        )
    auth = req.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or auth[7:] != B_LOCAL_API_KEY:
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

    messages = body.get("messages") or []
    if not messages:
        return JSONResponse(
            {"error": {"message": "messages is empty", "type": "invalid_request_error"}},
            status_code=400,
        )

    text = _extract_text(messages)
    want_stream = bool(body.get("stream", False))
    cid = f"chatcmpl-{uuid.uuid4().hex[:24]}"

    client = httpx.AsyncClient(timeout=None)
    try:
        upstream = await client.send(
            client.build_request(
                "POST",
                B_UPSTREAM_BASE + CHAT_PATH,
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
        """解析上游 B 侧 SSE：逐行 data: {...}，event 名在 JSON 内。"""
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
        model = B_MODEL_ID
        usage: dict | None = None
        full_text: str | None = None
        try:
            async for f in frames():
                global _last_conversation_id
                conv_id = f.get("conversation_id")
                if isinstance(conv_id, str) and conv_id:
                    _last_conversation_id = conv_id

                event = f.get("event")
                data = f.get("data") or {}

                if event == "tool_execution" and isinstance(data, dict):
                    if data.get("tool_name") == "llm_answer" and data.get("status") == "completed":
                        outputs = data.get("tool_outputs") or {}
                        t = outputs.get("text")
                        if isinstance(t, str) and t:
                            full_text = t

                elif event == "message_end":
                    metadata = f.get("metadata") or {}
                    u = metadata.get("usage")
                    if isinstance(u, dict):
                        usage = {
                            "prompt_tokens": u.get("prompt_tokens"),
                            "completion_tokens": u.get("completion_tokens"),
                            "total_tokens": u.get("total_tokens"),
                        }

                if full_text is not None:
                    for i in range(0, len(full_text), 80):
                        piece = full_text[i:i + 80]
                        yield _sse(_chunk(cid, model, {"content": piece}))
                    yield _sse(_chunk(cid, model, {}, "stop", usage))
                    yield "data: [DONE]\n\n"
                    break
            else:
                yield _sse(_chunk(cid, model, {}, "stop", usage))
                yield "data: [DONE]\n\n"
        finally:
            log.info("model=%s usage=%s conv_id=%s", model, usage, _last_conversation_id)
            await upstream.aclose()
            await client.aclose()

    if want_stream:
        return StreamingResponse(
            stream_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    model = B_MODEL_ID
    usage = None
    full_text: str | None = None
    async for f in frames():
        conv_id = f.get("conversation_id")
        if isinstance(conv_id, str) and conv_id:
            _last_conversation_id = conv_id

        event = f.get("event")
        data = f.get("data") or {}

        if event == "tool_execution" and isinstance(data, dict):
            if data.get("tool_name") == "llm_answer" and data.get("status") == "completed":
                outputs = data.get("tool_outputs") or {}
                t = outputs.get("text")
                if isinstance(t, str) and t:
                    full_text = t

        elif event == "message_end":
            metadata = f.get("metadata") or {}
            u = metadata.get("usage")
            if isinstance(u, dict):
                usage = {
                    "prompt_tokens": u.get("prompt_tokens"),
                    "completion_tokens": u.get("completion_tokens"),
                    "total_tokens": u.get("total_tokens"),
                }

        if full_text is not None:
            break

    await upstream.aclose()
    await client.aclose()
    log.info("nonstream model=%s usage=%s conv_id=%s", model, usage, _last_conversation_id)
    return JSONResponse({
        "id": cid,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": full_text or ""},
            "finish_reason": "stop",
        }],
        "usage": usage,
    })


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.error("unhandled: %s", type(exc).__name__)
    return JSONResponse(
        {"error": {"message": "internal bridge error", "type": "server_error"}},
        status_code=500,
    )