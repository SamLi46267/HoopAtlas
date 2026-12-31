"""Opt-in commentary from a local Ollama service; never runs agent tools."""
import json
from threading import Lock

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()
_lock = Lock()
_origins = {
    f"http://{host}:{port}"
    for host in ("localhost", "127.0.0.1", "[::1]")
    for port in (5173, 5174, 8000)
}


class ReviewRequest(BaseModel):
    model: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
    prompt: str = Field(min_length=1, max_length=1_000_000)


@router.post("/api/agent/review")
def review(payload: ReviewRequest, request: Request):
    origin = request.headers.get("origin")
    if not request.client or request.client.host not in ("127.0.0.1", "::1") or (origin and origin not in _origins):
        raise HTTPException(403, "Local requests only")
    if "cloud" in payload.model.lower():
        raise HTTPException(422, "Choose a locally installed non-cloud model")
    if not _lock.acquire(blocking=False):
        raise HTTPException(409, "A local review is already running")
    try:
        with httpx.Client(timeout=180, trust_env=False, follow_redirects=False) as client:
            with client.stream(
                "POST",
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": payload.model,
                    "messages": [{"role": "user", "content": payload.prompt}],
                    "stream": False,
                    "options": {"num_predict": 2048},
                },
            ) as response:
                response.raise_for_status()
                chunks = bytearray()
                for chunk in response.iter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > 1_000_000:
                        raise ValueError("Oversized review")
                result = json.loads(chunks)
        text = result["message"]["content"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty review")
        return {"review": text}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
        raise HTTPException(502, "Local Ollama review unavailable") from error
    finally:
        _lock.release()
