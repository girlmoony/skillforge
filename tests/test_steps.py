from skillforge.parser import ToolEvent
from skillforge.steps import extract_steps, extract_touched_files


def _ev(seq, name, **input_kwargs):
    return ToolEvent(seq=seq, timestamp="t", name=name, input=input_kwargs)


def test_summarizes_known_tools():
    events = [
        _ev(1, "Read", file_path="a.py"),
        _ev(2, "Write", file_path="b.py"),
        _ev(3, "Edit", file_path="c.py"),
        _ev(4, "Bash", command="pytest -q", description="run tests"),
        _ev(5, "Grep", pattern="TODO"),
    ]
    steps = extract_steps(events)
    summaries = [s.summary for s in steps]
    assert summaries == [
        "Read a.py",
        "Write b.py",
        "Edit c.py",
        "Run: run tests",
        "Search content for 'TODO'",
    ]


def test_collapses_consecutive_duplicates():
    events = [
        _ev(1, "Read", file_path="a.py"),
        _ev(2, "Read", file_path="a.py"),
        _ev(3, "Read", file_path="a.py"),
        _ev(4, "Write", file_path="b.py"),
    ]
    steps = extract_steps(events)
    assert len(steps) == 2
    assert steps[0].summary == "Read a.py"
    assert steps[0].repeat == 3
    assert steps[1].repeat == 1


def test_non_consecutive_duplicates_not_collapsed():
    events = [
        _ev(1, "Read", file_path="a.py"),
        _ev(2, "Write", file_path="b.py"),
        _ev(3, "Read", file_path="a.py"),
    ]
    steps = extract_steps(events)
    assert len(steps) == 3


def test_sidechain_excluded_by_default():
    events = [ToolEvent(seq=1, timestamp="t", name="Read",
                         input={"file_path": "a.py"}, sidechain=True)]
    assert extract_steps(events) == []
    assert len(extract_steps(events, include_sidechain=True)) == 1


def test_unknown_tool_falls_back_to_name_and_hint():
    events = [_ev(1, "mcp__trend-radar__get_x_ai_trends", foo="bar baz")]
    steps = extract_steps(events)
    assert steps[0].summary.startswith("Call mcp__trend-radar__get_x_ai_trends")


def test_extract_touched_files_dedupes_and_preserves_order():
    events = [
        _ev(1, "Read", file_path="a.py"),
        _ev(2, "Write", file_path="b.py"),
        _ev(3, "Read", file_path="a.py"),
        _ev(4, "Edit", file_path="c.py"),
        _ev(5, "Read", file_path="d.py"),
    ]
    files = extract_touched_files(events)
    assert files["read"] == ["a.py", "d.py"]
    assert files["write"] == ["b.py"]
    assert files["edit"] == ["c.py"]
