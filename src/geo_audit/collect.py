"""Bounded OpenAI-compatible capture. Replay never makes network requests."""

import json
import os
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .schema import require


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def collect(plan, base_url, model, key_env, timeout, max_tokens):
    parsed = urlsplit(base_url)
    require(parsed.hostname and not parsed.username and not parsed.password, "invalid API base URL")
    require(not parsed.query and not parsed.fragment, "base URL must have no query or fragment")
    require(
        parsed.scheme == "https"
        or (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}),
        "use HTTPS or a loopback HTTP API",
    )
    require(0 < timeout <= 180 and 0 < max_tokens <= 32768, "invalid collection limits")
    require(bool(model.strip()), "model must be non-empty")
    key = os.environ.get(key_env) if key_env else None
    require(not key_env or bool(key), f"API credential environment variable is unset: {key_env}")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    opener = build_opener(NoRedirect())
    endpoint = base_url.rstrip("/") + "/chat/completions"
    return [
        capture(opener, endpoint, headers, attempt, model, timeout, max_tokens)
        for attempt in plan["attempts"]
    ]


def capture(opener, endpoint, headers, attempt, model, timeout, max_tokens):
    payload = {
        "model": model, "messages": [{"role": "user", "content": attempt["prompt"]}],
        "temperature": 0, "max_tokens": max_tokens, "stream": False,
    }
    row = {
        "id": attempt["id"], "model": model, "source": "api", "status": "missing",
        "answer": None, "citations": [], "finish_reason": None, "response_id": None,
        "error": None, "review": None, "captured_at": datetime.now(timezone.utc).isoformat(),
    }
    request = Request(endpoint, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with opener.open(request, timeout=timeout) as response:
            content = response.read(2_000_001)
        require(len(content) <= 2_000_000, "API response too large")
        body = json.loads(content)
        choice = body["choices"][0]
        message = choice["message"]
        answer = message.get("content")
        finish = choice.get("finish_reason")
        require(answer is None or isinstance(answer, str), "unsupported answer format")
        require(finish is None or isinstance(finish, str), "invalid finish reason")
        row["answer"] = answer
        row["finish_reason"] = finish
        if isinstance(body.get("id"), str):
            row["response_id"] = body["id"]
        if isinstance(body.get("model"), str) and body["model"].strip():
            row["model"] = body["model"]
        row["citations"] = native_citations(body, message)
        if finish == "stop" and answer and answer.strip() and not message.get("refusal"):
            row["status"] = "complete"
        else:
            row["error"] = "incomplete_or_empty"
    except HTTPError as exc:
        row["error"] = f"http_{exc.code}"
        exc.close()
    except (URLError, OSError):
        row["error"] = "transport_error"
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        row["error"] = "invalid_api_response"
    return row


def native_citations(body, message):
    candidates = body.get("citations", [])
    urls = list(candidates) if isinstance(candidates, list) else []
    annotations = message.get("annotations", [])
    if isinstance(annotations, list):
        for entry in annotations:
            if isinstance(entry, dict) and entry.get("type") == "url_citation":
                link = entry.get("url_citation", entry)
                if isinstance(link, dict):
                    urls.append(link.get("url"))
    return list(dict.fromkeys(url for url in urls if isinstance(url, str) and re.match(r"https?://", url)))
