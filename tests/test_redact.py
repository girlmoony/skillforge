from skillforge.redact import redact, redact_paths, redact_secrets


def test_redacts_github_token():
    text = "use ghp_AbCdEfGhIjKlMnOpQrStUvWxYz012345 to auth"
    assert "ghp_" not in redact_secrets(text)
    assert "[REDACTED]" in redact_secrets(text)


def test_redacts_aws_key():
    text = "AKIAABCDEFGHIJKLMNOP is my key"
    assert redact_secrets(text) == "[REDACTED] is my key"


def test_redacts_generic_api_key_assignment():
    text = 'api_key: "sk_live_abcdefghijklmnop123456"'
    out = redact_secrets(text)
    assert "sk_live_abcdefghijklmnop123456" not in out


def test_leaves_normal_text_untouched():
    text = "Read the config file and run the tests"
    assert redact_secrets(text) == text


def test_redact_paths_masks_username_windows():
    text = r"C:\Users\thatb\OneDrive\project\file.py"
    out = redact_paths(text)
    assert "thatb" not in out
    assert out.startswith(r"C:\Users\***")


def test_redact_paths_off_by_default_in_redact():
    text = r"C:\Users\thatb\file.py"
    assert redact(text, redact_local_paths=False) == text
    assert "thatb" not in redact(text, redact_local_paths=True)
