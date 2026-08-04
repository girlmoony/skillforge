import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_SEQ = {"n": 0}


def _uid() -> str:
    _SEQ["n"] += 1
    return f"toolu_{_SEQ['n']:04d}"


def ai_title(title):
    return {"type": "ai-title", "aiTitle": title}


def assistant_text(text, ts="2026-08-04T09:00:00Z"):
    return {
        "type": "assistant", "timestamp": ts,
        "sessionId": "sess-test", "cwd": "C:\\proj",
        "message": {"role": "assistant",
                    "content": [{"type": "text", "text": text}]},
    }


def tool_call(name, tool_input, result="ok", is_error=False, denial=None,
              sidechain=False, ts="2026-08-04T09:00:00Z"):
    """assistant の tool_use と user の tool_result の 2 レコードを返す。"""
    tid = _uid()
    use = {
        "type": "assistant", "timestamp": ts,
        "sessionId": "sess-test", "cwd": "C:\\proj",
        "isSidechain": sidechain,
        "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": name, "input": tool_input}]},
    }
    res = {
        "type": "user", "timestamp": ts, "isSidechain": sidechain,
        "sessionId": "sess-test",
        "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid,
             "content": result, "is_error": is_error}]},
    }
    if denial:
        res["toolDenialKind"] = denial
    return [use, res]


def user_text(text, ts="2026-08-04T09:00:00Z"):
    return {
        "type": "user", "timestamp": ts,
        "sessionId": "sess-test",
        "message": {"role": "user", "content": text},
    }


def write_session(tmp_path, records, name="session.jsonl"):
    p = tmp_path / name
    with p.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return p


@pytest.fixture()
def make_session(tmp_path):
    def _make(records, name="session.jsonl"):
        return write_session(tmp_path, records, name)
    return _make
