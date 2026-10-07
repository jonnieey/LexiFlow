"""Detached background worker for long-running CLI operations.

Invoked as ``python -m lexiflow.worker <payload.json>`` by
``lexiflow.utils.background.spawn_background_worker``. Reads a fully
resolved operation payload, runs it in-process, and removes the payload
file. Kept separate from the cmd2 one-shot dispatch so the child never
re-enters the background path (no recursion).
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Optional

from lexiflow.cli import LexiFlowCMD

logger = logging.getLogger(__name__)

_PATH_KEYS = ("audio", "notice", "pbs", "template", "output_dir")


def _with_paths(args: dict) -> dict:
    resolved = dict(args)
    for key in _PATH_KEYS:
        value = resolved.get(key)
        if value is not None:
            resolved[key] = Path(value)
    return resolved


def run(payload: dict) -> None:
    cmd = LexiFlowCMD(history=False, alias=False)
    kind = payload.get("kind")
    args = _with_paths(payload.get("args", {}))

    if kind == "process":
        cmd._process_worker(**args)
    elif kind == "submit":
        cmd._submit_transcription_worker(**args)
    else:
        raise ValueError(f"Unknown worker payload kind: {kind!r}")


def main(argv: Optional[list] = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv:
        logger.error("worker: missing payload path")
        return 1

    payload_path = Path(argv[0])
    try:
        payload = json.loads(payload_path.read_text())
    except Exception:
        logger.exception("worker: could not read payload %s", payload_path)
        return 1
    finally:
        try:
            payload_path.unlink()
        except OSError:
            pass

    try:
        run(payload)
    except Exception:
        logger.exception("worker: operation failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
