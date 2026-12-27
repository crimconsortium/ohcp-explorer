"""Talk to a language model. Two kinds, never mixed: one on this computer, or one the user connects with their own key.

There is no fallback. If the chosen model fails, the user sees the failure.
"""
from __future__ import annotations
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlparse

LOCAL = "http://127.0.0.1:11434"


class ModelError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def _call(url: str, body: dict | None = None, headers: dict | None = None, timeout: float = 600, local: bool = False) -> dict:
    req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"} | (headers or {}))
    # A local call ignores any proxy settings, and no call follows a redirect to somewhere else.
    parts = [_NoRedirect()] + ([urllib.request.ProxyHandler({})] if local else [])
    try:
        with urllib.request.build_opener(*parts).open(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ModelError(f"The AI service answered with error {e.code}.") from None
    except (OSError, ValueError) as e:
        raise ModelError(f"The AI service could not be reached or gave an unreadable reply ({type(e).__name__}).") from None


class LocalModel:
    kind = "local"

    def __init__(self, name: str = "", host: str | None = None, context: int = 16384):
        self.host = (host or os.environ.get("EXPLORER_OLLAMA") or LOCAL).rstrip("/")
        if urlparse(self.host).hostname not in ("127.0.0.1", "localhost", "::1"):
            raise ModelError("Local AI must run on this computer. That address is somewhere else.")
        self.name, self.context = name, context

    def available(self) -> list[dict]:
        """Installed models. Ones that Ollama would run on its own servers are left out: they are not local."""
        rows = _call(self.host + "/api/tags", timeout=3, local=True).get("models", [])
        return [{"name": m["name"], "digest": m.get("digest", "")[:12]} for m in rows if not m.get("remote_host") and not m.get("remote_model") and "cloud" not in m["name"].split(":")[-1]]

    def chat(self, system: str, user: str, schema: dict) -> tuple[dict, dict]:
        found = {m["name"]: m["digest"] for m in self.available()}
        if self.name not in found:
            raise ModelError(f"The model '{self.name}' is not installed on this computer.")
        r = _call(self.host + "/api/chat", {"model": self.name, "stream": False, "think": False, "format": schema,
                  "options": {"temperature": 0, "seed": 1, "num_ctx": self.context}, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, local=True)
        if r.get("done_reason") == "length":
            raise ModelError("The model ran out of room before finishing. Try fewer passages.")
        return _json(r.get("message", {}).get("content", "")), {"model": self.name, "digest": found[self.name], "tokens_in": r.get("prompt_eval_count"), "tokens_out": r.get("eval_count")}


class ConnectedModel:
    """Any service that follows the common "chat completions" format. The key stays in memory and is never written down."""
    kind = "connected"

    def __init__(self, base_url: str, name: str, key: str):
        u = urlparse(base_url)
        if u.scheme != "https" or not u.hostname:
            raise ModelError("The service address must start with https://")
        self.base, self.name, self.key, self.host = base_url.rstrip("/"), name, key, u.hostname

    def chat(self, system: str, user: str, schema: dict) -> tuple[dict, dict]:
        r = _call(self.base + "/chat/completions", {"model": self.name, "temperature": 0, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                  "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}}, {"Authorization": f"Bearer {self.key}"}, timeout=180)
        try:
            text = r["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ModelError("The AI service gave an unreadable reply.") from None
        u = r.get("usage") or {}
        return _json(text), {"model": self.name, "digest": "", "service": self.host, "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens")}


def _json(text: str) -> dict:
    try:
        d = json.loads(text)
    except (TypeError, ValueError):
        raise ModelError("The model did not reply in the required form, so nothing is shown.") from None
    if not isinstance(d, dict):
        raise ModelError("The model did not reply in the required form, so nothing is shown.")
    return d
