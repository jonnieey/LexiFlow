"""Spawn fully detached background processes for long-running CLI work."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence


def _detach_kwargs() -> dict:
    if sys.platform == "win32":
        return {
            "creationflags": (
                subprocess.CREATE_NEW_PROCESS_GROUP
                | subprocess.DETACHED_PROCESS
            )
        }
    return {"start_new_session": True}


def spawn_background_worker(
    argv: Sequence[str],
    log_path: Path,
    env_extra: Optional[Mapping[str, str]] = None,
) -> subprocess.Popen:
    """Launch ``argv`` detached, redirecting stdout/stderr to ``log_path``.

    The child survives the parent's exit. Returns the ``Popen`` so callers
    can report its pid.
    """
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)

    log_file = open(log_path, "w", encoding="utf-8")
    try:
        proc = subprocess.Popen(
            list(argv),
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            close_fds=True,
            env=env,
            **_detach_kwargs(),
        )
    finally:
        log_file.close()
    return proc
