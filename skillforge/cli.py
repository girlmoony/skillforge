from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .generate import build_skill_md
from .parser import parse_session
from .steps import extract_steps, extract_touched_files


def _cmd_generate(args: argparse.Namespace) -> int:
    src = Path(args.transcript)
    if not src.is_file():
        print(f"error: transcript が見つかりません: {src}", file=sys.stderr)
        return 1

    session = parse_session(src)
    steps = extract_steps(
        session.tool_events,
        include_sidechain=args.include_sidechain,
        include_failed=not args.exclude_failed,
    )
    files = extract_touched_files(session.tool_events)
    md = build_skill_md(
        session,
        steps,
        files,
        name=args.name,
        redact_local_paths=args.redact_paths,
    )

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"SKILL.md 草稿を書き出しました: {out}")
    else:
        print(md)

    if session.parse_errors:
        print(
            f"warning: {session.parse_errors} 行のパースに失敗しました（無視して継続）",
            file=sys.stderr,
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skillforge",
        description="Claude Code session transcript から SKILL.md 草稿を生成する",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="1つの session transcript から SKILL.md 草稿を生成")
    gen.add_argument("transcript", help="session の .jsonl ファイルパス")
    gen.add_argument("-o", "--output", help="出力先 .md パス（省略時は標準出力）")
    gen.add_argument("--name", help="SKILL.md の name（省略時は session title から自動生成）")
    gen.add_argument(
        "--redact-paths", action="store_true",
        help="ローカルのユーザー名部分（C:\\Users\\<name>\\...）を伏せる",
    )
    gen.add_argument(
        "--include-sidechain", action="store_true",
        help="サブエージェント(sidechain)の tool call も手順に含める（デフォルトは除外）",
    )
    gen.add_argument(
        "--exclude-failed", action="store_true",
        help="失敗した tool call を手順から除外する（デフォルトは [!failed] 付きで含める）",
    )
    gen.set_defaults(func=_cmd_generate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
