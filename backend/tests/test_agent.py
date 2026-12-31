from pathlib import Path
import json
import sys

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api import agent

app = FastAPI()
app.include_router(agent.router)
url = "/api/agent/review"
payload = {"model": "deepseek-r1:8b", "prompt": "Review the forecast"}


def test_agent_review_local_only(monkeypatch):
    def respond(request):
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        body = json.loads(request.content)
        assert body["model"] == payload["model"]
        assert body["messages"] == [{"role": "user", "content": payload["prompt"]}]
        assert body["stream"] is False
        assert "tools" not in body
        return httpx.Response(200, json={"message": {"content": "Independent review"}})

    original = httpx.Client
    monkeypatch.setattr(agent.httpx, "Client", lambda **options: original(transport=httpx.MockTransport(respond), **options))
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        assert client.post(url, json=payload, headers={"Origin": "http://127.0.0.1:5173"}).json() == {"review": "Independent review"}
        assert client.post(url, json=payload, headers={"Origin": "https://example.com"}).status_code == 403
        assert client.post(url, json={**payload, "model": "http://x?y"}).status_code == 422
        assert client.post(url, json={**payload, "model": "example:cloud"}).status_code == 422
    with TestClient(app, client=("192.0.2.5", 50000)) as client:
        assert client.post(url, json=payload).status_code == 403


def test_agent_review_does_not_follow_redirect(monkeypatch):
    def respond(request):
        assert request.url.host == "127.0.0.1"
        return httpx.Response(307, headers={"location": "https://example.com"})

    original = httpx.Client
    monkeypatch.setattr(agent.httpx, "Client", lambda **options: original(transport=httpx.MockTransport(respond), **options))
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        assert client.post(url, json=payload).status_code == 502
