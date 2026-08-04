from skillforge.parser import parse_session

from conftest import ai_title, tool_call, user_text


def test_parses_title_and_user_text(make_session):
    records = [
        ai_title("Deploy the staging environment"),
        user_text("deploy staging please"),
        *tool_call("Bash", {"command": "make deploy", "description": "deploy"}),
    ]
    session = parse_session(make_session(records))

    assert session.title == "Deploy the staging environment"
    assert session.session_id == "sess-test"
    assert len(session.tool_events) == 1
    assert session.tool_events[0].name == "Bash"
    assert session.tool_events[0].result_text == "ok"


def test_sidechain_flag_propagates(make_session):
    records = [
        user_text("go"),
        *tool_call("Read", {"file_path": "a.py"}, sidechain=True),
    ]
    session = parse_session(make_session(records))
    assert session.tool_events[0].sidechain is True


def test_malformed_line_counts_as_parse_error(tmp_path):
    p = tmp_path / "broken.jsonl"
    p.write_text('{"type": "user"\n{"bad json"\n', encoding="utf-8")
    session = parse_session(p)
    assert session.parse_errors >= 1


def test_denied_tool_call_flagged(make_session):
    records = [
        user_text("rm the file"),
        *tool_call("Bash", {"command": "rm -rf /"}, is_error=True, denial="user_rejected"),
    ]
    session = parse_session(make_session(records))
    ev = session.tool_events[0]
    assert ev.denied is True
    assert ev.denial_kind == "user_rejected"
