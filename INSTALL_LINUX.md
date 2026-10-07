# Installation Instructions for Linux (source)

## Requirements

- **Python 3.12** (specifically 3.10–3.12, *not* 3.13+). See "Why 3.12" below.
- `uv` (recommended): https://docs.astral.sh/uv/

## Install

```bash
# From the repo root. Pin the interpreter explicitly.
uv tool install . --python 3.12
```

If a previous install exists (or the tool was accidentally built against
Python 3.13), force a rebuild:

```bash
uv tool install . --python 3.12 --force
```

## Run

```bash
lexiflow          # interactive CLI shell (default)
lexiflow tui      # TUI
lexiflow --help   # list all commands

# One-off commands run directly, e.g.:
lexiflow fill -t template.docx -m metadata.json
```

`process` and `transcribe submit` detach into a background process; each
writes a log under `base_dir/logs/` and prints its path. Use `-v`
(`lexiflow -v process ...`) for verbose logs; `process --wait` stays in the
foreground until the transcript is fetched.

## Verify the interpreter

```bash
"$(uv tool dir)/lexiflow/bin/python" -c "import sys; print(sys.version.split()[0])"
# expected: 3.12.x
```

## Why 3.12 (and not 3.13+)

`audioread` (used for media-duration detection) unconditionally imports the
stdlib modules `aifc`, `audioop`, and `sunau`, all of which were removed in
Python 3.13:

```
ModuleNotFoundError: No module named 'aifc'
```

This is enforced by `requires-python = ">=3.10,<3.13"` in `pyproject.toml`.
However, `uv tool install` deliberately ignores `requires-python` and
`.python-version` when picking a tool environment's interpreter (see uv's
["Python versions" docs](https://docs.astral.sh/uv/concepts/tools/#python-versions)),
so it defaults to the newest managed interpreter (3.13 here). Passing
`--python 3.12` is therefore required.

## Reinstall / upgrade

```bash
uv tool upgrade lexiflow --python 3.12
# or wipe and rebuild:
uv tool uninstall lexiflow && uv tool install . --python 3.12
```
