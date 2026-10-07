from unittest.mock import MagicMock, patch

import pytest

from lexiflow.main import main


@patch("lexiflow.main.sys.platform", "linux")
@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.tui_main")
@patch("lexiflow.main.argparse.ArgumentParser.parse_args")
def test_main_cli_default(mock_parse_args, mock_tui_main, mock_cli_main):
    # Case 1: No arguments provided -> run CLI (default on Linux)
    mock_args = MagicMock()
    mock_args.command = None
    del mock_args.func  # Ensure func attribute is missing
    mock_parse_args.return_value = mock_args

    main(argv=[])
    mock_cli_main.assert_called_once()
    mock_tui_main.assert_not_called()


@patch("lexiflow.main.sys.platform", "win32")
@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.tui_main")
@patch("lexiflow.main.argparse.ArgumentParser.parse_args")
def test_main_tui_default_windows(
    mock_parse_args, mock_tui_main, mock_cli_main
):
    # Case 1b: No arguments provided -> run TUI (default on Windows)
    mock_args = MagicMock()
    mock_args.command = None
    del mock_args.func  # Ensure func attribute is missing
    mock_parse_args.return_value = mock_args

    main(argv=[])
    mock_tui_main.assert_called_once()
    mock_cli_main.assert_not_called()


@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.tui_main")
@patch("lexiflow.main.argparse.ArgumentParser.parse_args")
def test_main_cli_explicit(mock_parse_args, mock_tui_main, mock_cli_main):
    # Case 2: 'cli' command provided -> run CLI
    mock_args = MagicMock()
    mock_args.command = "cli"
    mock_args.func = mock_cli_main  # argparse sets the default func
    mock_args.cli_args = ["some", "args"]
    mock_parse_args.return_value = mock_args

    main(argv=["cli", "some", "args"])
    mock_cli_main.assert_called_with(argv=["some", "args"])
    mock_tui_main.assert_not_called()


@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.tui_main")
@patch("lexiflow.main.argparse.ArgumentParser.parse_args")
def test_main_tui(mock_parse_args, mock_tui_main, mock_cli_main):
    # Case 3: 'tui' command provided -> run TUI
    mock_args = MagicMock()
    mock_args.command = "tui"
    mock_args.func = mock_tui_main
    mock_parse_args.return_value = mock_args

    main(argv=["tui"])
    mock_tui_main.assert_called_once()
    mock_cli_main.assert_not_called()


@patch("lexiflow.main.sys.exit")
@patch("lexiflow.main.argparse.ArgumentParser")
def test_main_invalid_command(mock_argparser, mock_sys_exit):
    # Case 4: command set but no func -> print help and exit 1
    mock_args = MagicMock()
    # Ensure 'func' is NOT present
    del mock_args.func
    # Set command to something not None, but func is missing
    mock_args.command = "invalid"

    mock_parser_instance = mock_argparser.return_value
    mock_parser_instance.parse_args.return_value = mock_args

    main(argv=[])

    mock_parser_instance.print_help.assert_called_once()
    mock_sys_exit.assert_called_once_with(1)


@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.tui_main")
def test_main_falls_through_app_command_to_cli(mock_tui_main, mock_cli_main):
    # Any first token that isn't tui/cli/option is a CLI command
    argv = ["fill", "-t", "My Template.docx", "-m", "meta data.json"]
    main(argv=argv)
    mock_cli_main.assert_called_once_with(argv=argv)
    mock_tui_main.assert_not_called()


@patch("lexiflow.main.cli_main")
@patch("lexiflow.main.argparse.ArgumentParser")
def test_main_top_level_help_prints_command_list(
    mock_argparser, mock_cli_main
):
    # Top-level --help delegates to the cmd2 command list, not argparse
    main(argv=["--help"])
    mock_cli_main.assert_called_once_with(argv=["help"])
    mock_argparser.assert_not_called()


@patch("lexiflow.main.cli_main")
def test_main_short_help_delegates(mock_cli_main):
    main(argv=["-h"])
    mock_cli_main.assert_called_once_with(argv=["help"])


@patch("lexiflow.main.cli_main")
def test_main_cli_help_delegates(mock_cli_main):
    # `lexiflow cli --help` also shows the full command list
    main(argv=["cli", "--help"])
    mock_cli_main.assert_called_once_with(argv=["help"])


def test_main_version_exits(capsys):
    from lexiflow.utils import get_version

    with pytest.raises(SystemExit) as excinfo:
        main(argv=["--version"])
    assert excinfo.value.code == 0
    assert get_version() in capsys.readouterr().out


def test_main_verbose_strips_flag_and_enables_debug():
    import logging

    root = logging.getLogger("lexiflow")
    old = root.level
    try:
        with patch("lexiflow.main.cli_main") as mock_cli_main:
            main(argv=["-v", "show", "version"])
        mock_cli_main.assert_called_once_with(argv=["show", "version"])
        assert root.level == logging.DEBUG
    finally:
        root.setLevel(old)


def test_main_verbose_long_flag():
    import logging

    root = logging.getLogger("lexiflow")
    old = root.level
    try:
        with patch("lexiflow.main.cli_main") as mock_cli_main:
            main(argv=["--verbose", "fill", "-t", "x.docx"])
        mock_cli_main.assert_called_once_with(
            argv=["fill", "-t", "x.docx"]
        )
        assert root.level == logging.DEBUG
    finally:
        root.setLevel(old)
