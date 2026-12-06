"""Loads knowledge/*.md fact cards.

Each `## id: title` section is a card. Cards whose title contains "DO NOT QUOTE" are kept for the
team's reference but never shown to the model, which is the lowest-layer way to stop it quoting them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from . import config

HEADING = re.compile(r"^## ([a-z0-9_]+): (.+)$", re.MULTILINE)
WORD = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)


@dataclass(frozen=True)
class Card:
    id: str
    title: str
    body: str
    file: str

    @property
    def quotable(self) -> bool:
        return "DO NOT QUOTE" not in self.title

    @property
    def source(self) -> str:
        m = re.search(r"^- Source: (.+)$", self.body, re.MULTILINE)
        return m.group(1).strip() if m else ""

    @property
    def status(self) -> str:
        m = re.search(r"^- Status: (.+)$", self.body, re.MULTILINE)
        return m.group(1).strip() if m else ""

    @property
    def text(self) -> str:
        """The fact itself, without the Source/Checked/Status lines."""
        lines = [ln for ln in self.body.splitlines() if not ln.startswith(("- Source:", "- Checked:", "- Status:"))]
        return "\n".join(lines).strip()


@lru_cache(maxsize=1)
def load_cards() -> tuple[Card, ...]:
    cards: list[Card] = []
    for path in sorted(config.KNOWLEDGE_DIR.glob("*.md")):
        if path.name == "README.md":
            continue
        raw = path.read_text(encoding="utf-8")
        matches = list(HEADING.finditer(raw))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
            body = raw[m.end():end].strip()
            cards.append(Card(id=m.group(1), title=m.group(2).strip(), body=body, file=path.name))
    return tuple(cards)


def quotable_cards() -> list[Card]:
    return [c for c in load_cards() if c.quotable]


def render_for_prompt() -> str:
    """Knowledge block appended to the system prompt."""
    parts = []
    for c in quotable_cards():
        status = c.status.split(".")[0]
        parts.append(f"[{c.id}] {c.title} (status: {status})\n{c.text}")
    return "<knowledge>\n" + "\n\n".join(parts) + "\n</knowledge>"


def search(query: str, limit: int = 3) -> list[dict]:
    q = {w.lower() for w in WORD.findall(query) if len(w) > 2}
    if not q:
        return []
    scored = []
    for c in quotable_cards():
        hay = f"{c.id} {c.title} {c.text}".lower()
        words = set(WORD.findall(hay))
        score = sum(3 if w in c.title.lower() or w in c.id else 1 for w in q if w in words or w in hay)
        if score:
            scored.append((score, c))
    scored.sort(key=lambda t: t[0], reverse=True)
    return [
        {"id": c.id, "title": c.title, "fact": c.text, "source": c.source, "status": c.status}
        for _, c in scored[:limit]
    ]
