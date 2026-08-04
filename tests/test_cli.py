from skillforge.cli import main

from conftest import ai_title, tool_call, user_text, write_session


def test_cli_generate_writes_output_file(tmp_path, capsys):
    records = [
        ai_title("Sync dashboards"),
        user_text("sync the dashboards"),
        *tool_call("Bash", {"command": "python sync.py", "description": "sync dashboards"}),
    ]
    transcript = write_session(tmp_path, records)
    out = tmp_path / "SKILL.md"

    rc = main(["generate", str(transcript), "-o", str(out)])

    assert rc == 0
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "name: sync-dashboards" in content
    captured = capsys.readouterr()
    assert "SKILL.md" in captured.out


def test_cli_generate_missing_file_returns_error(capsys):
    rc = main(["generate", "does-not-exist.jsonl"])
    assert rc == 1
    captured = capsys.readouterr()
    assert "見つかりません" in captured.err


def test_cli_generate_prints_to_stdout_when_no_output(tmp_path, capsys):
    records = [user_text("hello"), *tool_call("Read", {"file_path": "a.py"})]
    transcript = write_session(tmp_path, records)

    rc = main(["generate", str(transcript)])

    assert rc == 0
    captured = capsys.readouterr()
    assert "## Steps" in captured.out
