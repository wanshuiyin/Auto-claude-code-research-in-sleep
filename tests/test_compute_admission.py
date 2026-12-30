"""Regression tests for queue_manager dependency blocking, resume re-check & batch isolation."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/experiment-queue/scripts/queue_manager.py"
SPEC = importlib.util.spec_from_file_location("admission_queue", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
queue = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(queue)

BM_SCRIPT = Path(__file__).resolve().parents[1] / "skills/experiment-queue/scripts/build_manifest.py"
BM_SPEC = importlib.util.spec_from_file_location("admission_build_manifest", BM_SCRIPT)
assert BM_SPEC is not None and BM_SPEC.loader is not None
build_manifest = importlib.util.module_from_spec(BM_SPEC)
BM_SPEC.loader.exec_module(build_manifest)


@pytest.fixture
def mock_env(monkeypatch):
    launches: list[tuple[str, int, str | None]] = []

    def launch(job, gpu, conda_env, cwd, log_dir, conda_hook, batch_id=None):
        launches.append((job["id"], gpu, batch_id))
        sname = f"EQ_{batch_id}_{job['id']}" if batch_id else f"EQ_{job['id']}"
        return sname, 123

    monkeypatch.setattr(queue, "run", lambda *a, **kw: pytest.fail("unexpected shell call"))
    monkeypatch.setattr(queue, "resolve_conda_hook", lambda _: "true")
    monkeypatch.setattr(queue, "gpu_memory_used", lambda: [0, 0, 0, 0])
    monkeypatch.setattr(queue, "screen_exists", lambda _: False)
    monkeypatch.setattr(queue, "launch_job", launch)
    return launches


def _make(tmp_path: Path, manifest: dict):
    path = str(tmp_path / "state.json")
    state = queue.load_state(path, manifest)
    queue.assign_jobs_to_phases(manifest, state)
    queue.save_state(state, path)
    return manifest, state, path, str(tmp_path)


def test_stuck_pilot_blocks_dependent_phase_and_terminates(tmp_path, mock_env):
    manifest = {
        "gpus": [0, 1],
        "max_parallel": 2,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python pilot.py"}]},
            {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "python full.py"}, {"id": "f2", "cmd": "python full.py"}]},
            {"name": "ablation", "depends_on": ["full"], "jobs": [{"id": "a1", "cmd": "python abl.py"}]},
            {"name": "independent", "jobs": [{"id": "ind1", "cmd": "python ind.py"}]},
        ],
    }
    args = _make(tmp_path, manifest)
    _, state, _, _ = args
    state["jobs"][0]["status"] = "stuck"

    queue.step(*args)
    by_id = {j["id"]: j for j in state["jobs"]}
    assert by_id["f1"]["status"] == "blocked"
    assert by_id["f2"]["status"] == "blocked"
    assert by_id["a1"]["status"] == "blocked"
    assert [x[0] for x in mock_env] == ["ind1"]

    by_id["ind1"]["status"] = "completed"
    assert queue.all_done(state) is True


def test_allow_failed_deps_opt_in_still_runs(tmp_path, mock_env):
    manifest = {
        "gpus": [0],
        "max_parallel": 1,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python p.py"}]},
            {"name": "cleanup", "depends_on": ["pilot"], "allow_failed_deps": True, "jobs": [{"id": "c1", "cmd": "python c.py"}]},
        ],
    }
    args = _make(tmp_path, manifest)
    args[1]["jobs"][0]["status"] = "stuck"
    queue.step(*args)
    assert [x[0] for x in mock_env] == ["c1"]


def test_resume_recomputes_stale_cached_completed_phase(tmp_path, mock_env):
    manifest = {
        "gpus": [0],
        "max_parallel": 1,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python p.py"}]},
            {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "python f.py"}]},
        ],
    }
    _, state, path, log_dir = _make(tmp_path, manifest)
    state["jobs"][0]["status"] = "stuck"
    state["phases"][0]["status"] = "completed"  # stale legacy cache
    queue.save_state(state, path)

    resumed = queue.load_state(path, manifest)
    assert resumed["phases"][0]["status"] == "failed"
    queue.step(manifest, resumed, path, log_dir)
    assert mock_env == []
    assert resumed["jobs"][1]["status"] == "blocked"


def test_assign_jobs_rejects_started_cmd_mismatch_but_allows_pending_edit(tmp_path, monkeypatch):
    launched_jobs: list[dict] = []

    def capture_launch(job, gpu, conda_env, cwd, log_dir, conda_hook, batch_id=None):
        launched_jobs.append(dict(job))
        sname = f"EQ_{batch_id}_{job['id']}" if batch_id is not None else f"EQ_{job['id']}"
        return sname, 123

    monkeypatch.setattr(queue, "run", lambda *a, **kw: pytest.fail("unexpected shell call"))
    monkeypatch.setattr(queue, "resolve_conda_hook", lambda _: "true")
    monkeypatch.setattr(queue, "gpu_memory_used", lambda: [0, 0, 0, 0])
    monkeypatch.setattr(queue, "screen_exists", lambda _: False)
    monkeypatch.setattr(queue, "launch_job", capture_launch)

    m1 = {
        "gpus": [0],
        "phases": [
            {
                "name": "m",
                "jobs": [
                    {"id": "j1", "cmd": "python v1.py", "expected_output": "out1.json"},
                    {"id": "j2", "cmd": "python p1.py", "expected_output": "out2_old.json"},
                ],
            }
        ],
    }
    _, state, path, log_dir = _make(tmp_path, m1)
    state["jobs"][0]["status"] = "completed"
    queue.save_state(state, path)

    # Editing pending j2 propagates updated cmd and expected_output into launch.
    m2_ok = {
        "gpus": [0, 1],
        "phases": [
            {
                "name": "m",
                "jobs": [
                    {"id": "j1", "cmd": "python v1.py", "expected_output": "out1.json"},
                    {"id": "j2", "cmd": "python p2.py", "expected_output": "out2_new.json"},
                ],
            }
        ],
    }
    queue.assign_jobs_to_phases(m2_ok, state)
    queue.step(m2_ok, state, path, log_dir)
    assert len(launched_jobs) == 1
    assert launched_jobs[0]["id"] == "j2"
    assert launched_jobs[0]["cmd"] == "python p2.py"
    assert launched_jobs[0]["expected_output"] == "out2_new.json"

    m2_bad = {"gpus": [0], "phases": [{"name": "m", "jobs": [{"id": "j1", "cmd": "python v2.py"}]}]}
    with pytest.raises(ValueError, match="different cmd"):
        queue.assign_jobs_to_phases(m2_bad, state)


def test_resume_resyncs_removed_allow_failed_deps_and_depends_on(tmp_path, mock_env):
    m1 = {
        "gpus": [0],
        "max_parallel": 1,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python p.py"}]},
            {"name": "full", "depends_on": ["pilot"], "allow_failed_deps": True, "jobs": [{"id": "f1", "cmd": "python f.py"}]},
        ],
    }
    _, state, path, log_dir = _make(tmp_path, m1)
    state["jobs"][0]["status"] = "stuck"
    queue.save_state(state, path)

    # Removing allow_failed_deps in manifest must revoke the cached flag on resume.
    m2 = {
        "gpus": [0],
        "max_parallel": 1,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python p.py"}]},
            {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "python f.py"}]},
        ],
    }
    resumed = queue.load_state(path, m2)
    assert resumed["phases"][1]["allow_failed_deps"] is False
    queue.step(m2, resumed, path, log_dir)
    assert mock_env == []
    assert resumed["jobs"][1]["status"] == "blocked"


def test_allow_failed_deps_rejects_non_boolean_string(tmp_path):
    cfg = {
        "phases": [
            {"name": "pilot", "template": {"id": "p1", "cmd": "true"}},
            {"name": "full", "depends_on": ["pilot"], "allow_failed_deps": "false", "template": {"id": "f1", "cmd": "true"}},
        ],
    }
    with pytest.raises(ValueError, match="must be a boolean"):
        build_manifest.build(cfg)

    bad_manifest = {
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "true"}]},
            {"name": "full", "depends_on": ["pilot"], "allow_failed_deps": "false", "jobs": [{"id": "f1", "cmd": "true"}]},
        ],
    }
    state_path = str(tmp_path / "state.json")
    with pytest.raises(ValueError, match="must be a boolean"):
        queue.load_state(state_path, bad_manifest)

    # Also reject on resume when cached state already exists.
    good_manifest = {
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "true"}]},
            {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "true"}]},
        ],
    }
    state = queue.load_state(state_path, good_manifest)
    queue.save_state(state, state_path)
    with pytest.raises(ValueError, match="must be a boolean"):
        queue.load_state(state_path, bad_manifest)


def test_batch_id_zero_prefixes_screen(tmp_path, monkeypatch):
    calls = []
    def fake_run(cmd, **_):
        calls.append(cmd)
        return ("", 0)
    monkeypatch.setattr(queue, "run", fake_run)
    monkeypatch.setattr(queue.time, "sleep", lambda _: None)
    sname, _ = queue.launch_job({"id": "f1", "cmd": "true"}, 0, "base", str(tmp_path), str(tmp_path), "true", batch_id=0)
    assert sname == "EQ_0_f1"
    assert any("EQ_0_f1" in c for c in calls)


def test_validate_manifest_deps_rejects_unknown_cycle_and_empty_upstream():
    with pytest.raises(ValueError, match="unknown phase"):
        queue._validate_manifest_deps({
            "phases": [{"name": "full", "depends_on": ["missing"], "jobs": [{"id": "f1", "cmd": "true"}]}]
        })

    with pytest.raises(ValueError, match="Circular phase dependency"):
        queue._validate_manifest_deps({
            "phases": [
                {"name": "a", "depends_on": ["b"], "jobs": [{"id": "a1", "cmd": "true"}]},
                {"name": "b", "depends_on": ["a"], "jobs": [{"id": "b1", "cmd": "true"}]},
            ]
        })

    with pytest.raises(ValueError, match="no jobs"):
        queue._validate_manifest_deps({
            "phases": [
                {"name": "pilot", "jobs": []},
                {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "true"}]},
            ]
        })

    # An empty phase with no dependents is harmless.
    queue._validate_manifest_deps({
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "true"}]},
            {"name": "notes", "jobs": []},
        ]
    })


def test_batch_id_forwarded_from_build_manifest_and_prefixes_screen(tmp_path, monkeypatch):
    cfg = {
        "batch_id": "m1",
        "phases": [
            {"name": "pilot", "template": {"id": "p1", "cmd": "true"}},
            {"name": "full", "depends_on": ["pilot"], "allow_failed_deps": True, "template": {"id": "f1", "cmd": "true"}},
        ],
    }
    manifest = build_manifest.build(cfg)
    assert manifest["batch_id"] == "m1"
    assert manifest["phases"][1]["allow_failed_deps"] is True

    calls = []
    def fake_run(cmd, **_):
        calls.append(cmd)
        return ("", 0)
    monkeypatch.setattr(queue, "run", fake_run)
    monkeypatch.setattr(queue.time, "sleep", lambda _: None)
    sname, _ = queue.launch_job({"id": "f1", "cmd": "true"}, 0, "base", str(tmp_path), str(tmp_path), "true", batch_id="m1")
    assert sname == "EQ_m1_f1"
    assert any("EQ_m1_f1" in c for c in calls)


def test_successful_upstream_launches_downstream(tmp_path, mock_env):
    manifest = {
        "gpus": [0],
        "max_parallel": 1,
        "phases": [
            {"name": "pilot", "jobs": [{"id": "p1", "cmd": "python p.py"}]},
            {"name": "full", "depends_on": ["pilot"], "jobs": [{"id": "f1", "cmd": "python f.py"}]},
        ],
    }
    args = _make(tmp_path, manifest)
    args[1]["jobs"][0]["status"] = "completed"
    queue.step(*args)
    assert [x[0] for x in mock_env] == ["f1"]
