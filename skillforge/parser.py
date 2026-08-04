"""Claude Code session JSONL を正規化された timeline に変換する。

schema は agentaudit/parser.py での観測 (2026-07 時点) を踏襲する:
  - type=assistant: message.content[] に {type:text} と {type:tool_use, id, name, input}
  - type=user:      message.content が str (ユーザー発話) または
                    [] 内に {type:tool_result, tool_use_id, content, is_error}
  - type=ai-title:  rec.aiTitle にセッションの自動生成タイトルが入ることがある
schema は非公開仕様のため、未知のフィールドは無視し、欠損には耐える設計とする。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ToolEvent:
    seq: int
    timestamp: str
    name: str
    input: dict
    result_text: str = ""
    is_error: bool = False
    denial_kind: str | None = None
    sidechain: bool = False

    @property
    def denied(self) -> bool:
        return self.denial_kind is not None or (
            self.is_error and "denied" in self.result_text.lower()
        )

    @property
    def kind(self) -> str:
        return "tool"


@dataclass
class TextEvent:
    seq: int
    timestamp: str
    role: str  # "user" | "assistant"
    text: str
    sidechain: bool = False

    @property
    def kind(self) -> str:
        return "text"


@dataclass
class Session:
    path: str
    session_id: str = ""
    cwd: str = ""
    title: str = ""
    first_ts: str = ""
    last_ts: str = ""
    events: list = field(default_factory=list)
    parse_errors: int = 0

    @property
    def tool_events(self) -> list[ToolEvent]:
        return [e for e in self.events if isinstance(e, ToolEvent)]

    @property
    def text_events(self) -> list[TextEvent]:
        return [e for e in self.events if isinstance(e, TextEvent)]

    @property
    def user_texts(self) -> list[TextEvent]:
        return [e for e in self.text_events if e.role == "user"]


def _result_to_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict) and c.get("type") == "text":
                parts.append(str(c.get("text", "")))
        return "\n".join(parts)
    return ""


def parse_session(path: str | Path) -> Session:
    path = Path(path)
    session = Session(path=str(path))
    pending: dict[str, ToolEvent] = {}
    seq = 0

    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                session.parse_errors += 1
                continue

            rtype = rec.get("type")
            if rtype == "ai-title" and not session.title:
                session.title = str(rec.get("aiTitle", ""))
                continue
            if rtype not in ("user", "assistant"):
                continue

            sidechain = bool(rec.get("isSidechain"))
            ts = str(rec.get("timestamp", ""))
            if ts:
                if not session.first_ts:
                    session.first_ts = ts
                session.last_ts = ts
            if not session.session_id:
                session.session_id = str(rec.get("sessionId", ""))
            if not session.cwd and rec.get("cwd"):
                session.cwd = str(rec["cwd"])

            msg = rec.get("message")
            if not isinstance(msg, dict):
                continue
            content = msg.get("content")

            if rtype == "assistant":
                if not isinstance(content, list):
                    continue
                text_parts = []
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "text":
                        text_parts.append(str(block.get("text", "")))
                    elif btype == "tool_use":
                        seq += 1
                        ev = ToolEvent(
                            seq=seq,
                            timestamp=ts,
                            name=str(block.get("name", "?")),
                            input=block.get("input") or {},
                            sidechain=sidechain,
                        )
                        session.events.append(ev)
                        tid = block.get("id")
                        if tid:
                            pending[tid] = ev
                joined = "\n".join(p for p in text_parts if p.strip())
                if joined.strip():
                    seq += 1
                    session.events.append(TextEvent(
                        seq=seq, timestamp=ts, role="assistant",
                        text=joined, sidechain=sidechain,
                    ))

            elif rtype == "user":
                if isinstance(content, str):
                    if content.strip():
                        seq += 1
                        session.events.append(TextEvent(
                            seq=seq, timestamp=ts, role="user",
                            text=content, sidechain=sidechain,
                        ))
                    continue
                if not isinstance(content, list):
                    continue
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "tool_result":
                        ev = pending.pop(block.get("tool_use_id", ""), None)
                        if ev is not None:
                            ev.result_text = _result_to_text(block.get("content"))
                            ev.is_error = bool(block.get("is_error"))
                            dk = rec.get("toolDenialKind")
                            if dk:
                                ev.denial_kind = str(dk)
                    elif btype == "text":
                        t = str(block.get("text", ""))
                        if t.strip() and not t.lstrip().startswith("<system-reminder>"):
                            seq += 1
                            session.events.append(TextEvent(
                                seq=seq, timestamp=ts, role="user",
                                text=t, sidechain=sidechain,
                            ))
    return session
