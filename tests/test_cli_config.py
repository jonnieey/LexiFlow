from lexiflow.cli import _mask_secret


def test_mask_secret_masks_long_api_key():
    assert _mask_secret("OPENAI_API_KEY", "sk-1234567890") == "sk-1*****7890"


def test_mask_secret_redacts_short_key():
    assert _mask_secret("REVAI_API_KEY", "short") == "[REDACTED]"


def test_mask_secret_redacts_empty_key():
    assert _mask_secret("SPEECHMATIX_API_KEY", "") == "[REDACTED]"


def test_mask_secret_leaves_non_key_values_untouched():
    assert _mask_secret("AI_MODEL", "gpt-4o-mini") == "gpt-4o-mini"


def test_config_edit_mode_default_and_validation(tmp_path):
    from lexiflow.config import ConfigManager

    mgr = ConfigManager(config_file=tmp_path / "config.yaml")
    assert mgr.get("edit_mode", "emacs") == "emacs"

    mgr.set("edit_mode", "vi")
    assert mgr.get("edit_mode") == "vi"

    mgr.set("edit_mode", "EMACS")
    assert mgr.get("edit_mode") == "emacs"

    import pytest

    with pytest.raises(ValueError):
        mgr.set("edit_mode", "vim")


def test_cli_applies_edit_mode(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    import lexiflow.cli as cli_mod
    from lexiflow.config import ConfigManager

    mgr = ConfigManager(config_file=tmp_path / "config.yaml")
    mgr.set("edit_mode", "vi")
    monkeypatch.setattr(cli_mod, "config_manager", mgr)

    calls = []

    fake_rl = SimpleNamespace(
        rl_type=SimpleNamespace(name="GNU"),
        RlType=SimpleNamespace(NONE=object(), GNU=object()),
        readline=SimpleNamespace(parse_and_bind=lambda s: calls.append(s)),
    )
    # Make rl_type equal GNU sentinel
    fake_rl.rl_type = fake_rl.RlType.GNU
    monkeypatch.setattr(cli_mod.cmd2, "rl_utils", fake_rl, raising=False)

    app = MagicMock()
    app.config.edit_mode = "vi"
    app.base_dir.joinpath.return_value = tmp_path / ".history"
    app.CONFIG_DIR.joinpath.return_value = tmp_path / ".cmd2rc"

    cmd = cli_mod.LexiFlowCMD.__new__(cli_mod.LexiFlowCMD)
    cmd.app = app
    cmd.poutput = lambda *a, **k: None
    cmd._apply_edit_mode("vi")

    assert "set editing-mode vi" in calls
