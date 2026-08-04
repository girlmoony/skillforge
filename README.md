# SkillForge

Claude Code の session transcript（`.jsonl`）から、再利用可能な `SKILL.md` の草稿を自動生成する CLI。

画面録画や外部サービス（GitHub Copilot CLI 等）は不要。Claude Code が既に保持している
session ログを直接パースし、ローカル完結で動作する。

## モチベーション

GitHub trending の `microsoft/skill-recorder`（画面録画 → Copilot CLI で意図＋手順を再構成 →
Skill/Automation 生成）と同じ課題意識だが、Claude Code は録画なしでも構造化された
session ログを持っているため、より軽量に同じ価値を実現できる。

## Install

```bash
python -m venv .venv
.venv/Scripts/pip install -e .
```

## Usage

```bash
python -m skillforge generate <session.jsonl> -o SKILL.md
```

オプション:
- `--name <slug>`: SKILL.md の `name`（省略時は session title / 最初のユーザー発話から自動生成）
- `--redact-paths`: `C:\Users\<name>\...` のユーザー名部分を伏せる
- `--include-sidechain`: サブエージェント (sidechain) の tool call も手順に含める（デフォルト除外）
- `--exclude-failed`: 失敗した tool call を手順から除外する（デフォルトは `[!failed]` 付きで含める）

出力先を省略すると標準出力に SKILL.md 本文を書き出す。

## 生成される SKILL.md の構成

```markdown
---
name: <slug>
description: <session の意図を1行で>
---

# <タイトル>

## Goal
<session title、無ければ最初のユーザー発話>

## Steps
1. Read foo.py
2. Run: pytest  (3回)
...

## Files touched
- Read: ...
- Write: ...
- Edit: ...

## Notes
自動生成メタ情報（session id、期間、tool call数、失敗数）
```

草稿はあくまで下書き。実際に Skill として使う前に人手でレビュー・編集することを前提としている。

## Secret / パスの扱い

- API key / token らしき文字列（AWS key, GitHub token, `sk-...` 等）はデフォルトで常に `[REDACTED]` に置換される。
- ローカルのユーザー名を含むパスは `--redact-paths` を付けた場合のみ伏せられる（デフォルトはパス構造をそのまま残す）。

## テスト

```bash
.venv/Scripts/python.exe -m pytest -q
```
