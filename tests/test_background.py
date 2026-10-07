import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from lexiflow.utils.background import spawn_background_worker


def test_spawn_detaches_and_redirects_to_log(tmp_path):
    log = tmp_path / "logs" / "worker.log"

    with patch("lexiflow.utils.background.subprocess.Popen") as MockPopen:
        MockPopen.return_value = MagicMock(pid=4242)
        proc = spawn_background_worker(
            [sys.executable, "-m", "lexiflow.worker", "/p.json"],
            log,
            env_extra={"LEXIFLOW_LOG_LEVEL": "INFO"},
        )

    assert proc.pid == 4242
    assert log.parent.exists()

    args, kwargs = MockPopen.call_args
    assert args[0] == [sys.executable, "-m", "lexiflow.worker", "/p.json"]
    assert kwargs["stdin"] == subprocess.DEVNULL
    assert kwargs["stderr"] == subprocess.STDOUT
    assert Path(kwargs["stdout"].name) == log
    assert kwargs["env"]["LEXIFLOW_LOG_LEVEL"] == "INFO"

    if sys.platform == "win32":
        assert "creationflags" in kwargs
    else:
        assert kwargs["start_new_session"] is True


def test_spawn_without_env_extra_inherits_parent(tmp_path, monkeypatch):
    monkeypatch.setenv("LEXIFLOW_EXISTING", "yes")

    with patch("lexiflow.utils.background.subprocess.Popen") as MockPopen:
        MockPopen.return_value = MagicMock(pid=1)
        spawn_background_worker(["x"], tmp_path / "w.log")

    _, kwargs = MockPopen.call_args
    assert kwargs["env"]["LEXIFLOW_EXISTING"] == "yes"
