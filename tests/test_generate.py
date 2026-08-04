from skillforge.generate import build_skill_md, slugify
from skillforge.parser import parse_session
from skillforge.steps import extract_steps, extract_touched_files

from conftest import ai_title, tool_call, user_text


def test_slugify_basic():
    assert slugify("Deploy the Staging Environment!") == "deploy-the-staging-environment"
    assert slugify("") == "untitled-skill"


def test_build_skill_md_end_to_end(make_session):
    records = [
        ai_title("Deploy staging"),
        user_text("Deploy the staging environment please"),
        *tool_call("Read", {"file_path": "deploy.yaml"}),
        *tool_call("Bash", {"command": "make deploy", "description": "run deploy script"}),
        *tool_call("Write", {"file_path": "deploy.log"}),
    ]
    session = parse_session(make_session(records))
    steps = extract_steps(session.tool_events)
    files = extract_touched_files(session.tool_events)

    md = build_skill_md(session, steps, files)

    assert "name: deploy-staging" in md
    assert "## Goal" in md
    assert "## Steps" in md
    assert "1. Read deploy.yaml" in md
    assert "2. Run: run deploy script" in md
    assert "## Files touched" in md
    assert "Read: deploy.yaml" in md
    assert "Write: deploy.log" in md


def test_build_skill_md_redacts_secret_in_goal(make_session):
    # ai-title が無い session では、user の最初の発話が Goal になる。
    # その発話に secret が含まれていてもデフォルトで redact される。
    records = [
        user_text("Deploy the staging environment, API_KEY=sk-abcdefghijklmnopqrstuv"),
        *tool_call("Bash", {"command": "make deploy"}),
    ]
    session = parse_session(make_session(records))
    steps = extract_steps(session.tool_events)
    files = extract_touched_files(session.tool_events)

    md = build_skill_md(session, steps, files)

    assert "sk-abcdefghijklmnopqrstuv" not in md
    assert "[REDACTED]" in md


def test_build_skill_md_redacts_local_paths_when_requested(make_session):
    records = [
        user_text("fix the bug"),
        *tool_call("Edit", {"file_path": r"C:\Users\thatb\proj\app.py"}),
    ]
    session = parse_session(make_session(records))
    steps = extract_steps(session.tool_events)
    files = extract_touched_files(session.tool_events)

    md_plain = build_skill_md(session, steps, files, redact_local_paths=False)
    md_redacted = build_skill_md(session, steps, files, redact_local_paths=True)

    assert "thatb" in md_plain
    assert "thatb" not in md_redacted


def test_build_skill_md_handles_no_tool_calls(make_session):
    records = [user_text("just chatting, no tools used")]
    session = parse_session(make_session(records))
    md = build_skill_md(session, [], extract_touched_files(session.tool_events))
    assert "(tool call が検出されませんでした)" in md
    assert "(なし)" in md
