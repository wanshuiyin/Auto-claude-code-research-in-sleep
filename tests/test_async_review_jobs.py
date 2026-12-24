"""Deterministic launch and poll interleavings for the two review workers."""

import importlib.util
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.fixture(params=["claude", "gemini"])
def review(request, tmp_path, monkeypatch):
    name = request.param
    path = Path(__file__).resolve().parents[1] / "mcp-servers" / f"{name}-review" / "server.py"
    spec = importlib.util.spec_from_file_location(f"{name}_review_worker", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "STATE_DIR", tmp_path)
    monkeypatch.setattr(module, "JOBS_DIR", tmp_path / "jobs")
    monkeypatch.setattr(module, "DEBUG_LOG", tmp_path / "debug.log")
    monkeypatch.setattr(module, f"run_{name}_review", Mock(return_value=({"response": "done"}, None)))
    return module


def test_worker_finishes_at_first_opportunity(review, monkeypatch):
    def spawn(args, **kwargs):
        job_id = args[-1]

        def finish():
            assert review.run_async_job(job_id) == 0

        if kwargs["stdin"] != subprocess.PIPE:
            finish()
            return SimpleNamespace(pid=301)
        # A buffered pipe releases the worker when the launcher closes it.
        pipe = Mock()
        pipe.close.side_effect = finish
        return SimpleNamespace(pid=301, stdin=pipe)

    monkeypatch.setattr(review.subprocess, "Popen", spawn)
    started, error = review.start_async_review("test")
    assert error is None
    job = review.read_json(review.job_state_path(started["jobId"]))
    assert job["status"] == "completed"
    assert job["result"]["response"] == "done"


@pytest.mark.parametrize("terminal", ["completed", "failed"])
def test_worker_finishes_during_liveness_check(review, monkeypatch, terminal):
    path = review.job_state_path("job1")
    job = {"jobId": "job1", "status": "running", "workerPid": 302}
    review.write_json(path, job)

    def finish_then_exit(pid):
        assert pid == 302
        job["status"] = terminal
        if terminal == "completed":
            job["result"] = {"response": "done"}
        else:
            job["error"] = "original diagnostic"
        review.write_json(path, job)
        return False

    monkeypatch.setattr(review, "is_pid_alive", finish_then_exit)
    status, error = review.get_review_status("job1")
    assert error is None and status["done"]
    assert status["status"] == terminal
    assert review.read_json(path) == job


def test_worker_that_really_exited_still_fails(review, monkeypatch):
    path = review.job_state_path("job1")
    review.write_json(path, {"jobId": "job1", "status": "running", "workerPid": 303})
    monkeypatch.setattr(review, "is_pid_alive", lambda pid: False)
    status, error = review.get_review_status("job1")
    assert error is None
    assert status["status"] == "failed"
    assert "exited" in status["error"]


@pytest.mark.parametrize("launch", [b"", b"1"])
def test_worker_requires_commit_from_launcher(review, monkeypatch, launch):
    from io import BytesIO

    init = "_init_stdio" if hasattr(review, "_init_stdio") else "_configure_stdio_for_mcp"
    monkeypatch.setattr(review, init, lambda: None)
    monkeypatch.setattr(review.sys, "argv", ["server.py", "--run-queued-job", "job1"])
    monkeypatch.setattr(review.sys, "stdin", BytesIO(launch))
    worker = Mock(return_value=0)
    monkeypatch.setattr(review, "run_async_job", worker)
    with pytest.raises(SystemExit) as exit_status:
        review.main()
    if launch:
        worker.assert_called_once_with("job1")
        assert exit_status.value.code == 0
    else:
        worker.assert_not_called()
        assert exit_status.value.code != 0
