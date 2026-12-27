"""Measure how often AI answers mention a brand."""

from __future__ import annotations

import json
from pathlib import Path

from .match import Answer, Brand, Reading, read
from .metrics import brand_stats, by_engine, gaps, top_sources, wilson

__version__ = "0.1.0"
__all__ = [
    "Answer", "Brand", "Reading", "brand_stats", "by_engine", "gaps",
    "load_answers", "load_brands", "read", "top_sources", "wilson",
]


def load_brands(path: str | Path) -> list[Brand]:
    brands = [Brand(**item) for item in json.loads(Path(path).read_text(encoding="utf-8"))]
    if sum(b.own for b in brands) != 1:
        raise ValueError('mark exactly one brand with "own": true')
    if len({b.name for b in brands}) != len(brands):
        raise ValueError("brand names must be unique")
    return brands


def load_answers(path: str | Path) -> list[Answer]:
    answers = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                item = json.loads(line)
                answers.append(Answer(item["engine"], item["prompt"], item["text"], item.get("citations") or []))
            except (json.JSONDecodeError, KeyError, TypeError) as error:
                raise ValueError(f"{path}, line {number}: {error!r}") from error
    return answers
