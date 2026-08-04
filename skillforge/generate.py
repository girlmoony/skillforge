"""Session + steps + touched files から SKILL.md 草稿の文字列を組み立てる。"""

from __future__ import annotations

import re

from .parser import Session
from .redact import redact
from .steps import Step

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str, fallback: str = "untitled-skill") -> str:
    text = (text or "").strip().lower()
    slug = _SLUG_RE.sub("-", text).strip("-")
    return slug[:60] or fallback


def _intent(session: Session) -> str:
    if session.title.strip():
        return session.title.strip()
    for ev in session.user_texts:
        if ev.text.strip():
            return ev.text.strip()
    return "(intent not found in transcript)"


def _first_line(text: str, limit: int = 140) -> str:
    line = text.strip().splitlines()[0] if text.strip() else ""
    line = " ".join(line.split())
    if len(line) > limit:
        line = line[: limit - 1].rstrip() + "…"
    return line


def build_skill_md(
    session: Session,
    steps: list[Step],
    files: dict[str, list[str]],
    name: str | None = None,
    redact_local_paths: bool = False,
) -> str:
    intent_full = redact(_intent(session), redact_local_paths)
    description = _first_line(intent_full)
    slug = name or slugify(session.title or description)

    lines: list[str] = []
    lines.append("---")
    lines.append(f"name: {slug}")
    lines.append(f"description: {description}")
    lines.append("---")
    lines.append("")
    lines.append(f"# {session.title.strip() or description}")
    lines.append("")
    lines.append("## Goal")
    lines.append(intent_full)
    lines.append("")
    lines.append("## Steps")
    if steps:
        for i, step in enumerate(steps, start=1):
            text = redact(step.summary, redact_local_paths)
            suffix = f"  ({step.repeat}回)" if step.repeat > 1 else ""
            flag = "  [!failed]" if step.failed else ""
            lines.append(f"{i}. {text}{suffix}{flag}")
    else:
        lines.append("(tool call が検出されませんでした)")
    lines.append("")
    lines.append("## Files touched")
    for category, label in (("read", "Read"), ("write", "Write"), ("edit", "Edit")):
        paths = files.get(category) or []
        if not paths:
            continue
        redacted_paths = [redact(p, redact_local_paths) for p in paths]
        lines.append(f"- {label}: {', '.join(redacted_paths)}")
    if not any(files.get(c) for c in ("read", "write", "edit")):
        lines.append("(なし)")
    lines.append("")
    lines.append("## Notes")
    n_tools = len(session.tool_events)
    n_failed = sum(1 for e in session.tool_events if e.is_error)
    lines.append(
        f"SkillForge が session `{session.session_id or '?'}` から自動生成した草稿です "
        f"({session.first_ts or '?'} – {session.last_ts or '?'}, tool call {n_tools} 件, "
        f"failed {n_failed} 件)。実際の Skill として使う前に内容を確認・編集してください。"
    )
    lines.append("")
    return "\n".join(lines)
