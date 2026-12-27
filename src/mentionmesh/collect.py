"""Ask an OpenAI-compatible chat API each prompt and store the raw answers."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Iterator

from .match import Answer


def ask(base_url: str, model: str, prompt: str, key: str = "", timeout: float = 90, retries: int = 2) -> Answer:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "mentionmesh/0.1"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", body, headers)
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                data = json.load(reply)
            break
        except urllib.error.HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == retries:
                raise
            after = error.headers.get("Retry-After", "")
            time.sleep(min(int(after), 60) if after.isdigit() else 2**attempt)
    # Some providers return a "citations" list next to the message.
    links = [c for c in data.get("citations") or [] if isinstance(c, str)]
    return Answer(model, prompt, data["choices"][0]["message"]["content"] or "", links)


def collect(base_url: str, models: list[str], prompts: list[str], key: str = "", repeat: int = 1) -> Iterator[Answer]:
    for prompt in prompts:
        for model in models:
            for _ in range(repeat):
                yield ask(base_url, model, prompt, key)
