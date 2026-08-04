"""tool call の列を、SKILL.md に書けるレベルの「手順」に要約する。"""

from __future__ import annotations

from dataclasses import dataclass

from .parser import ToolEvent

_MAX_CMD_LEN = 90


@dataclass
class Step:
    seq: int
    summary: str
    key: str  # 連続重複判定用の正規化キー
    repeat: int = 1
    failed: bool = False


def _truncate(text: str, limit: int = _MAX_CMD_LEN) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _summarize(ev: ToolEvent) -> tuple[str, str]:
    """(summary, key) を返す。key は連続重複の判定に使う。"""
    name = ev.name
    inp = ev.input or {}

    if name == "Read":
        fp = inp.get("file_path", "?")
        return f"Read {fp}", f"Read:{fp}"
    if name == "Write":
        fp = inp.get("file_path", "?")
        return f"Write {fp}", f"Write:{fp}"
    if name in ("Edit", "MultiEdit"):
        fp = inp.get("file_path", "?")
        return f"Edit {fp}", f"Edit:{fp}"
    if name == "NotebookEdit":
        fp = inp.get("notebook_path", "?")
        return f"Edit notebook {fp}", f"NotebookEdit:{fp}"
    if name == "Bash":
        desc = inp.get("description") or inp.get("command", "")
        return f"Run: {_truncate(desc)}", f"Bash:{_truncate(inp.get('command', ''), 50)}"
    if name == "Glob":
        pattern = inp.get("pattern", "?")
        return f"Search files matching '{pattern}'", f"Glob:{pattern}"
    if name == "Grep":
        pattern = inp.get("pattern", "?")
        return f"Search content for '{pattern}'", f"Grep:{pattern}"
    if name == "WebFetch":
        url = inp.get("url", "?")
        return f"Fetch {url}", f"WebFetch:{url}"
    if name == "WebSearch":
        q = inp.get("query", "?")
        return f"Web search: '{q}'", f"WebSearch:{q}"
    if name == "Skill":
        sk = inp.get("skill", "?")
        return f"Invoke skill '{sk}'", f"Skill:{sk}"
    if name in ("Task", "Agent"):
        desc = inp.get("description") or _truncate(str(inp.get("prompt", "")), 60)
        return f"Run subagent: {desc}", f"Agent:{desc}"

    # mcp__* やその他の未知 tool: name と代表的な入力値を出す
    hint = ""
    for v in inp.values():
        if isinstance(v, str) and v.strip():
            hint = _truncate(v, 50)
            break
    summary = f"Call {name}" + (f" ({hint})" if hint else "")
    return summary, f"{name}:{hint}"


def extract_steps(
    tool_events: list[ToolEvent],
    include_sidechain: bool = False,
    include_failed: bool = True,
) -> list[Step]:
    """tool_events を人間可読な手順リストに要約する。連続する同一操作は1件にまとめる。"""
    steps: list[Step] = []
    for ev in tool_events:
        if ev.sidechain and not include_sidechain:
            continue
        if ev.denied and not include_failed:
            continue
        summary, key = _summarize(ev)
        if steps and steps[-1].key == key:
            steps[-1].repeat += 1
            steps[-1].failed = steps[-1].failed or ev.is_error
            continue
        steps.append(Step(seq=ev.seq, summary=summary, key=key, failed=ev.is_error))
    return steps


_FILE_TOOLS = {
    "Read": ("read", "file_path"),
    "Write": ("write", "file_path"),
    "Edit": ("edit", "file_path"),
    "MultiEdit": ("edit", "file_path"),
    "NotebookEdit": ("edit", "notebook_path"),
}


def extract_touched_files(tool_events: list[ToolEvent]) -> dict[str, list[str]]:
    """Read/Write/Edit 系 tool から触られたファイルを操作種別ごとに重複なく集める（出現順維持）。"""
    result: dict[str, list[str]] = {"read": [], "write": [], "edit": []}
    seen: dict[str, set[str]] = {"read": set(), "write": set(), "edit": set()}
    for ev in tool_events:
        mapping = _FILE_TOOLS.get(ev.name)
        if not mapping:
            continue
        category, field = mapping
        fp = ev.input.get(field) if ev.input else None
        if not fp or fp in seen[category]:
            continue
        seen[category].add(fp)
        result[category].append(fp)
    return result
