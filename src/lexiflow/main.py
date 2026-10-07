import argparse
import logging
import sys

from lexiflow.cli import main as cli_main
from lexiflow.tui import main as tui_main
from lexiflow.utils import get_version


EXPLICIT_COMMANDS = ("tui", "cli")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    else:
        argv = list(argv)

    # `-v`/`--verbose` before the command turns on DEBUG logging for the
    # whole lexiflow package (and is inherited by any background worker).
    if argv and argv[0] in ("-v", "--verbose"):
        logging.getLogger("lexiflow").setLevel(logging.DEBUG)
        argv = argv[1:]

    # `--help` / `-h` at the top level (and `lexiflow cli --help`) show the
    # full list of CLI commands rather than the tui/cli-only argparse help.
    if argv and argv[0] in ("-h", "--help"):
        cli_main(argv=["help"])
        return
    if len(argv) >= 2 and argv[0] == "cli" and argv[1] in ("-h", "--help"):
        cli_main(argv=["help"])
        return

    # Fallthrough: any first token that isn't an explicit command or an
    # option is treated as a CLI command (e.g. `lexiflow fill ...`).
    if (
        argv
        and argv[0] not in EXPLICIT_COMMANDS
        and not argv[0].startswith("-")
    ):
        cli_main(argv=argv)
        return

    parser = argparse.ArgumentParser(
        description="LexiFlow CLI application. Transcribe audio files and manage transcriptions."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {get_version()}"
    )

    subparsers = parser.add_subparsers(
        dest="command", help="Available commands"
    )

    # TUI command
    tui_parser = subparsers.add_parser(
        "tui", help="Run the Terminal User Interface"
    )
    tui_parser.set_defaults(func=tui_main)

    # Default CLI command (if no subcommand is given)
    cli_parser = subparsers.add_parser(
        "cli", help="Run the command-line interface (default)"
    )
    cli_parser.add_argument(
        "cli_args",
        nargs=argparse.REMAINDER,
        help="Arguments to pass to the CLI",
    )
    cli_parser.set_defaults(func=cli_main)

    args = parser.parse_args(argv)

    if hasattr(args, "func"):
        if args.command == "cli":
            args.func(argv=args.cli_args)
        else:
            args.func()
    elif (
        args.command is None
    ):  # If no subcommand is specified, run the default CLI (or TUI on Windows)
        if sys.platform == "win32":
            tui_main()
        else:
            cli_main()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
