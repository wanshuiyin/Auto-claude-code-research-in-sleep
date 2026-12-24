"""CPU-only regression tests for queue reservations across scheduler ticks."""

import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/experiment-queue/scripts/queue_manager.py"
SPEC = importlib.util.spec_from_file_location("reservation_queue", SCRIPT)
queue = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(queue)


@pytest.fixture
def launches(monkeypatch):
    calls = []

    def launch(job, gpu, *_):
        calls.append((job["id"], gpu))
        return "EQ_" + job["id"], 123

    monkeypatch.setattr(queue, "run", lambda *a, **kw: pytest.fail("unexpected shell call"))
    monkeypatch.setattr(queue, "resolve_conda_hook", lambda _: "true")
    monkeypatch.setattr(queue, "gpu_memory_used", lambda: [0, 0, 0])
    monkeypatch.setattr(queue, "launch_job", launch)
    return calls


def setup_queue(tmp_path, gpus, limit=3):
    jobs = [{"id": name, "cmd": "unused"} for name in ("a", "b", "c")]
    manifest = {"gpus": gpus, "max_parallel": limit, "phases": [{"name": "train", "jobs": jobs}]}
    path = str(tmp_path / "state.json")
    state = queue.load_state(path, manifest)
    queue.assign_jobs_to_phases(manifest, state)
    queue.save_state(state, path)
    return manifest, state, path, str(tmp_path)


def test_duplicate_gpu_entries_do_not_create_slots(tmp_path, launches):
    args = setup_queue(tmp_path, [2, 2, 0])
    queue.step(*args)
    assert launches == [("a", 2), ("b", 0)]
    assert args[1]["jobs"][2]["status"] == "pending"


def test_negative_indices_do_not_wrap_to_last_gpu(tmp_path, launches):
    queue.step(*setup_queue(tmp_path, [-1, 0, 3]))
    assert launches == [("a", 0)]


@pytest.mark.parametrize("limit, expected", [(1, []), (2, [("b", 1)])])
def test_failed_cleanup_holds_slot_until_screen_disappears(tmp_path, launches, monkeypatch, limit, expected):
    args = setup_queue(tmp_path, [0, 1], limit)
    manifest, state, path, log_dir = args
    state["jobs"][0].update(status="running", screen_name="EQ_a", gpu=0)
    monkeypatch.setattr(queue, "job_status_check", lambda job, *_:
                        ("completed" if job["id"] == "a" else "running", None))
    sessions = ["100.EQ_a", "200.EQ_a"]
    monkeypatch.setattr(queue, "screen_sessions", lambda name: sessions if name == "EQ_a" else [])
    queue.step(*args)
    assert state["jobs"][0]["status"] == "stuck"
    assert launches == expected

    # The reservation must survive a restart even when reported GPU memory is zero.
    resumed = queue.load_state(path, manifest)
    queue.step(manifest, resumed, path, log_dir)
    assert launches == expected
    sessions.clear()
    queue.step(manifest, resumed, path, log_dir)
    assert launches == expected + [("b" if limit == 1 else "c", 0)]


def test_interrupted_batch_keeps_first_gpu_reservation(tmp_path, launches, monkeypatch):
    args = setup_queue(tmp_path, [0, 1], 2)
    manifest, _, path, log_dir = args
    launch = queue.launch_job

    def interrupt_second(job, *rest):
        if job["id"] == "b":
            raise InterruptedError("interrupted before second launch")
        return launch(job, *rest)

    monkeypatch.setattr(queue, "launch_job", interrupt_second)
    with pytest.raises(InterruptedError):
        queue.step(*args)

    resumed = queue.load_state(path, manifest)
    assert resumed["jobs"][0]["status"] == "running"
    assert resumed["jobs"][1]["status"] == "pending"
    monkeypatch.setattr(queue, "launch_job", launch)
    monkeypatch.setattr(queue, "job_status_check", lambda *_: ("running", None))
    queue.step(manifest, resumed, path, log_dir)
    assert launches == [("a", 0), ("b", 1)]


def test_screen_start_failure_never_creates_a_running_reservation(tmp_path, monkeypatch):
    args = setup_queue(tmp_path, [0], 1)

    def reject(command, **_):
        if command == "screen -ls":
            return "", 1
        if command.startswith("screen -dmS "):
            return "", 1
        if command.startswith("ps "):
            return "", 0
        pytest.fail(f"unexpected command {command}")

    monkeypatch.setattr(queue, "resolve_conda_hook", lambda _: "true")
    monkeypatch.setattr(queue, "gpu_memory_used", lambda: [0])
    monkeypatch.setattr(queue, "run", reject)
    monkeypatch.setattr(queue.time, "sleep", lambda _: None)
    queue.step(*args)
    first = args[1]["jobs"][0]
    assert first["status"] == "stuck"
    assert first["gpu"] is None
    assert first["attempts"] == 0
    assert "EQ_a" in first["error"]


def test_retried_job_no_longer_has_a_completion_time(tmp_path, launches):
    args = setup_queue(tmp_path, [0], 1)
    args[0]["oom_retry"] = {"delay": 0}
    job = args[1]["jobs"][0]
    job.update(status="failed_oom", attempts=1, completed="2020-01-01T00:00:00Z")
    queue.step(*args)
    assert launches == [("a", 0)]
    assert job["attempts"] == 2 and job["completed"] is None
