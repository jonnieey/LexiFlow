import json
from pathlib import Path
from unittest.mock import patch

import pytest

from lexiflow.worker import main, run


def test_run_process_payload_dispatches_with_paths():
    args = {
        "audio": "/a.mp3",
        "notice": "/n.pdf",
        "pbs": None,
        "template": "/t.docx",
        "output_dir": "/out",
        "provider": "revai",
        "wait": False,
        "job_id": 7,
    }

    with patch("lexiflow.worker.LexiFlowCMD") as MockCMD:
        run({"kind": "process", "args": args})

    cmd = MockCMD.return_value
    cmd._process_worker.assert_called_once()
    kwargs = cmd._process_worker.call_args.kwargs
    assert kwargs["audio"] == Path("/a.mp3")
    assert kwargs["notice"] == Path("/n.pdf")
    assert kwargs["pbs"] is None
    assert kwargs["template"] == Path("/t.docx")
    assert kwargs["output_dir"] == Path("/out")
    assert kwargs["provider"] == "revai"
    assert kwargs["wait"] is False
    assert kwargs["job_id"] == 7


def test_run_submit_payload_dispatches():
    with patch("lexiflow.worker.LexiFlowCMD") as MockCMD:
        run(
            {
                "kind": "submit",
                "args": {
                    "job_id": 3,
                    "provider": "revai",
                    "vocabulary": ["Jane", "Doe"],
                },
            }
        )

    MockCMD.return_value._submit_transcription_worker.assert_called_once_with(
        job_id=3, provider="revai", vocabulary=["Jane", "Doe"]
    )


def test_run_worker_is_headless():
    with patch("lexiflow.worker.LexiFlowCMD") as MockCMD:
        run({"kind": "submit", "args": {"job_id": 1}})

    MockCMD.assert_called_once_with(history=False, alias=False)


def test_run_unknown_kind_raises():
    with patch("lexiflow.worker.LexiFlowCMD"):
        with pytest.raises(ValueError):
            run({"kind": "bogus", "args": {}})


def test_main_reads_payload_runs_and_deletes(tmp_path):
    payload_path = tmp_path / "p.json"
    payload_path.write_text(json.dumps({"kind": "submit", "args": {}}))

    with patch("lexiflow.worker.run") as mock_run:
        rc = main([str(payload_path)])

    assert rc == 0
    mock_run.assert_called_once_with({"kind": "submit", "args": {}})
    assert not payload_path.exists()


def test_main_run_failure_returns_1(tmp_path):
    payload_path = tmp_path / "p.json"
    payload_path.write_text(json.dumps({"kind": "submit", "args": {}}))

    with patch("lexiflow.worker.run", side_effect=RuntimeError("boom")):
        rc = main([str(payload_path)])

    assert rc == 1


def test_main_missing_payload_returns_1():
    assert main([]) == 1


def test_main_unreadable_payload_returns_1(tmp_path):
    assert main([str(tmp_path / "missing.json")]) == 1
