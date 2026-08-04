"""生成した SKILL.md 草稿に secret やローカルパスが残らないようにするフィルタ。"""

from __future__ import annotations

import re

# よくある secret / token 形式。誤検知より見逃し防止を優先する。
_SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key id
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),  # GitHub tokens
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # OpenAI/Anthropic style secret key
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),  # Slack token
    re.compile(
        r"(?i)(api[_-]?key|access[_-]?token|secret|password|passwd)\s*"
        r"[:=]\s*['\"]?[A-Za-z0-9\-_./+]{8,}['\"]?"
    ),
]

_REDACTED = "[REDACTED]"

# `C:\Users\<name>\...` や `/c/Users/<name>/...` のユーザー名部分
_WIN_USER_PATH = re.compile(r"([A-Za-z]:\\Users\\)([^\\]+)")
_POSIX_USER_PATH = re.compile(r"(/[a-zA-Z]/Users/|/home/)([^/]+)")


def redact_secrets(text: str) -> str:
    """API key / token らしき文字列を [REDACTED] に置き換える。"""
    if not text:
        return text
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(_REDACTED, text)
    return text


def redact_paths(text: str) -> str:
    """ローカルのユーザー名部分を伏せる（パス構造自体は残す）。"""
    if not text:
        return text
    text = _WIN_USER_PATH.sub(lambda m: m.group(1) + "***", text)
    text = _POSIX_USER_PATH.sub(lambda m: m.group(1) + "***", text)
    return text


def redact(text: str, redact_local_paths: bool = False) -> str:
    text = redact_secrets(text)
    if redact_local_paths:
        text = redact_paths(text)
    return text
