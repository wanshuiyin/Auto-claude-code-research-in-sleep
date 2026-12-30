#!/usr/bin/env python3
"""queue_manager.py — ARIS experiment-queue scheduler.

Runs on the SSH remote host (or locally for Modal/Vast.ai future support).
Reads a manifest, launches jobs across free GPUs via `screen`, retries on OOM,
cleans stale screens, and writes state continuously to disk.

Usage (on remote):
    nohup python3 queue_manager.py \\
        --manifest manifest.json \\
        --state queue_state.json \\
        --log-dir ./logs \\
        > queue_mgr.log 2>&1 &

(Pass --log-dir, NOT --log: --log is declared but unused; per-job log
files in --log-dir drive OOM detection and stale-screen cleanup.)

The manifest.json is either produced manually or by `build_manifest.py`.

State file format (queue_state.json):
{
  "meta": {"project": "...", "started": "ISO8601", "host": "..."},
  "phases": [{"name": "...", "depends_on": [...], "status": "..."}],
  "jobs": [
    {
      "id": "s200_N64_n50K",
      "phase": "distill",
      "status": "running",  # pending|running|completed|failed_oom|failed_other|stuck
      "gpu": 3,
      "screen_name": "EQ_s200_N64_n50K",
      "pid": 12345,
      "attempts": 1,
      "started": "...",
      "completed": null,
      "expected_output": "figures/distill_sw_N64_n50K_...json",
      "error": null
    }, ...
  ]
}
"""

import argparse
import glob
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


OOM_RE = re.compile(r"(CUDA out of memory|torch\.OutOfMemoryError)")
DEFAULT_GPU_FREE_THRESHOLD_MIB = 500
POLL_INTERVAL_SEC = 60


def resolve_conda_hook(manifest_hook=None):
    """Resolve conda hook command via (1) manifest, (2) env var, (3) auto-detect, (4) PATH.

    manifest_hook: value of `conda_hook` field in manifest (full hook command, e.g.
        `eval "$(/custom/path/conda shell.bash hook)"`), or a bare conda binary path
        which will be wrapped automatically.
    """
    def wrap(path_or_cmd):
        if path_or_cmd.startswith("eval"):
            return path_or_cmd
        return f'eval "$({path_or_cmd} shell.bash hook)"'

    # 1. Manifest override
    if manifest_hook:
        return wrap(manifest_hook)
    # 2. Env var override
    env_hook = os.environ.get("ARIS_CONDA_HOOK")
    if env_hook:
        return wrap(env_hook)
    # 3. Auto-detect common install paths
    for p in (
        os.path.expanduser("~/anaconda3/bin/conda"),
        os.path.expanduser("~/miniconda3/bin/conda"),
        os.path.expanduser("~/miniforge3/bin/conda"),
        "/opt/anaconda3/bin/conda",
        "/opt/miniconda3/bin/conda",
        "/opt/miniforge3/bin/conda",
        "/usr/local/anaconda3/bin/conda",
        "/opt/homebrew/anaconda3/bin/conda",
    ):
        if os.path.exists(p):
            return wrap(p)
    # 4. Fall back to PATH
    out, rc = run("command -v conda 2>/dev/null")
    if rc == 0 and out.strip():
        return wrap(out.strip())
    # 5. Last resort
    return 'eval "$(conda shell.bash hook)"'


def now():
    return datetime.utcnow().isoformat() + "Z"


def run(cmd, check=False, capture=True):
    """Run shell command, return (stdout, returncode)."""
    r = subprocess.run(cmd, shell=True, capture_output=capture, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"Command failed: {cmd}\n{r.stderr}")
    return r.stdout, r.returncode


def gpu_memory_used():
    """Return list of used MiB per GPU index."""
    out, rc = run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits")
    if rc != 0:
        return []
    return [int(x.strip()) for x in out.strip().split("\n") if x.strip()]


def free_gpus(allowed, threshold_mib=DEFAULT_GPU_FREE_THRESHOLD_MIB):
    """Return list of GPU indices with memory.used < threshold."""
    used = gpu_memory_used()
    # Respect manifest order, but offer each physical slot at most once.
    indices = (i for i in allowed if type(i) is int and 0 <= i < len(used))
    return [i for i in dict.fromkeys(indices) if used[i] < threshold_mib]


def screen_sessions(name):
    """`PID.name` of every screen session named exactly `name`."""
    out, _ = run("screen -ls")
    return re.findall(rf"^\s*(\d+\.{re.escape(name)})\s", out, re.MULTILINE)


def screen_exists(name):
    return bool(screen_sessions(name))


class ScreenError(RuntimeError):
    """A screen could not be identified or cleaned up safely."""


def kill_screen(name):
    # A short name is a prefix selector. Only a unique exact PID.name is safe.
    sessions = screen_sessions(name)
    if len(sessions) > 1:
        raise ScreenError(f"Ambiguous screen name {name!r}: {', '.join(sessions)}; preserved all sessions")
    if sessions:
        session = sessions[0]
        _, rc = run(f"screen -S {shlex.quote(session)} -X quit", check=False)
        if rc != 0 and session in screen_sessions(name):
            raise ScreenError(f"Could not quit screen {session}")


def detect_oom_in_log(log_path):
    if not log_path or not Path(log_path).exists():
        return False
    try:
        # Check tail of log for OOM marker
        out, _ = run(f"tail -c 10000 {shlex.quote(log_path)}")
        return bool(OOM_RE.search(out))
    except Exception:
        return False


def output_exists(path_pattern, cwd):
    """Check if output file exists (pattern supports shell glob)."""
    if not path_pattern:
        return False
    full = os.path.join(cwd, path_pattern) if not os.path.isabs(path_pattern) else path_pattern
    return bool(glob.glob(full))


def _normalize_depends_on(value):
    """A bare string was the shape our own docs showed until 2026-08; without this
    it would be iterated character by character and the phase never becomes ready."""
    return [value] if isinstance(value, str) else (value or [])


def _strict_bool(value, ctx):
    if value is None:
        return False
    if not isinstance(value, bool):
        raise ValueError(f"{ctx}: allow_failed_deps must be a boolean, got {value!r}")
    return value


def _validate_manifest_deps(manifest):
    phases = manifest.get("phases", [])
    by_name = {p.get("name"): p for p in phases}
    deps_map = {}
    referenced = set()
    for p in phases:
        pname = p.get("name")
        deps = _normalize_depends_on(p.get("depends_on"))
        for d in deps:
            if d not in by_name:
                raise ValueError(f"Phase {pname!r} depends on unknown phase {d!r}")
            referenced.add(d)
        deps_map[pname] = deps
    for d in sorted(referenced):
        if not by_name[d].get("jobs"):
            raise ValueError(
                f"Phase {d!r} has no jobs and cannot satisfy downstream dependencies"
            )
    visiting, visited = set(), set()
    def visit(n):
        if n in visiting:
            raise ValueError(f"Circular phase dependency involving {n!r}")
        if n in visited:
            return
        visiting.add(n)
        for d in deps_map.get(n, []):
            visit(d)
        visiting.remove(n)
        visited.add(n)
    for n in by_name:
        visit(n)


def load_state(state_file, manifest):
    """Load state from disk or initialize from manifest."""
    manifest_phases = {p.get("name"): p for p in manifest.get("phases", [])}
    if Path(state_file).exists():
        with open(state_file) as f:
            state = json.load(f)
        # Re-sync depends_on and allow_failed_deps from the current manifest
        # (removing allow_failed_deps turns it back off) so stale cached flags
        # cannot release downstream jobs after a failed dependency.
        for phase in state.get("phases", []):
            pname = phase.get("name")
            mp = manifest_phases.get(pname)
            if mp is not None:
                phase["depends_on"] = _normalize_depends_on(mp.get("depends_on"))
                phase["allow_failed_deps"] = _strict_bool(
                    mp.get("allow_failed_deps"), f"phase {pname!r}"
                )
            else:
                phase["depends_on"] = _normalize_depends_on(phase.get("depends_on"))
                phase["allow_failed_deps"] = _strict_bool(
                    phase.get("allow_failed_deps"), f"phase {pname!r}"
                )
        _refresh_phase_statuses(state)
        return state
    # Initialize from manifest
    state = {
        "meta": {
            "project": manifest.get("project", "unknown"),
            "started": now(),
            "manifest_path": str(manifest.get("_path", "")),
        },
        "phases": [
            {"name": p.get("name", f"phase_{i}"),
             "depends_on": _normalize_depends_on(p.get("depends_on")),
             "allow_failed_deps": _strict_bool(
                 p.get("allow_failed_deps"), f"phase {p.get('name', f'phase_{i}')!r}"
             ),
             "status": "pending"}
            for i, p in enumerate(manifest.get("phases", []))
        ],
        "jobs": [],
    }
    return state


def save_state(state, state_file):
    tmp = state_file + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.rename(tmp, state_file)


def phase_complete(phase_name, state):
    phase_jobs = [j for j in state["jobs"] if j.get("phase") == phase_name]
    if not phase_jobs:
        return False
    return all(j["status"] in ("completed", "stuck", "blocked") for j in phase_jobs)


def phase_succeeded(phase_name, state):
    phase_jobs = [j for j in state["jobs"] if j.get("phase") == phase_name]
    return bool(phase_jobs) and all(j["status"] == "completed" for j in phase_jobs)


def phase_failed(phase_name, state):
    phase_jobs = [j for j in state["jobs"] if j.get("phase") == phase_name]
    return (
        bool(phase_jobs)
        and all(j["status"] in ("completed", "stuck", "blocked") for j in phase_jobs)
        and any(j["status"] in ("stuck", "blocked") for j in phase_jobs)
    )


def _refresh_phase_statuses(state):
    """Derive phase status from actual jobs so stale cached status cannot leak on resume."""
    for phase in state.get("phases", []):
        name = phase.get("name")
        phase_jobs = [j for j in state.get("jobs", []) if j.get("phase") == name]
        if not phase_jobs:
            continue
        if all(j["status"] == "completed" for j in phase_jobs):
            phase["status"] = "completed"
        elif all(j["status"] in ("completed", "stuck", "blocked") for j in phase_jobs):
            phase["status"] = "blocked" if any(j["status"] == "blocked" for j in phase_jobs) else "failed"
        elif any(j["status"] == "running" for j in phase_jobs):
            phase["status"] = "running"
        else:
            phase["status"] = "pending"


def phase_ready(phase_name, state):
    """Check if all depends_on phases succeeded (or completed when allow_failed_deps=True)."""
    for p in state["phases"]:
        if p["name"] == phase_name:
            if not p["depends_on"]:
                return True
            allow_failed = bool(p.get("allow_failed_deps", False))
            for dep in p["depends_on"]:
                if allow_failed:
                    if not phase_complete(dep, state):
                        return False
                elif not phase_succeeded(dep, state):
                    return False
            return True
    return False


def assign_jobs_to_phases(manifest, state):
    """Ensure state.jobs contains all manifest jobs; idempotent."""
    known_phases = {p.get("name") for p in state["phases"]}
    for phase in manifest.get("phases", []):
        phase_name = phase.get("name")
        if phase_name not in known_phases:
            state["phases"].append({
                "name": phase_name,
                "depends_on": _normalize_depends_on(phase.get("depends_on")),
                "allow_failed_deps": _strict_bool(phase.get("allow_failed_deps"), f"phase {phase_name!r}"),
                "status": "pending",
            })
            known_phases.add(phase_name)
        for job in phase.get("jobs", []):
            existing = next((j for j in state["jobs"] if j["id"] == job["id"]), None)
            if not existing:
                state["jobs"].append({
                    "id": job["id"],
                    "phase": phase_name,
                    "cmd": job["cmd"],
                    "expected_output": job.get("expected_output"),
                    "status": "pending",
                    "gpu": None,
                    "screen_name": None,
                    "pid": None,
                    "attempts": 0,
                    "started": None,
                    "completed": None,
                    "error": None,
                })
            elif existing["status"] == "pending":
                existing["cmd"] = job["cmd"]
                existing["expected_output"] = job.get("expected_output")
            elif existing.get("cmd") not in (None, job["cmd"]):
                raise ValueError(
                    f"Job {job['id']!r} already has status {existing['status']!r} with a "
                    f"different cmd; use a separate --state file for a new batch."
                )


def launch_job(job, gpu, conda_env, cwd, log_dir, conda_hook, batch_id=None):
    """Launch job in a detached screen, return (screen_name, pid)."""
    screen_name = f"EQ_{batch_id}_{job['id']}" if batch_id is not None else f"EQ_{job['id']}"
    if screen_exists(screen_name):
        kill_screen(screen_name)
        time.sleep(2)
        if screen_exists(screen_name):
            raise ScreenError(f"Screen {screen_name!r} still exists after cleanup; launch refused")
    log_file = os.path.join(log_dir, f"{job['id']}.log")
    cmd = job["cmd"]
    # Substitute GPU placeholder if present
    cmd_with_gpu = cmd.replace("${GPU}", str(gpu))
    full = (
        f'cd {shlex.quote(cwd)} && '
        f'{conda_hook} && '
        f'conda activate {conda_env} && '
        f'CUDA_VISIBLE_DEVICES={gpu} {cmd_with_gpu} 2>&1 | tee {shlex.quote(log_file)}'
    )
    screen_cmd = f'screen -dmS {shlex.quote(screen_name)} bash -c {shlex.quote(full)}'
    _, rc = run(screen_cmd)
    if rc:
        raise ScreenError(f"Could not start screen {screen_name!r} (exit {rc})")
    time.sleep(2)
    # Get pid (find python process for this CUDA_VISIBLE_DEVICES)
    pid_out, _ = run(
        f"ps -ef | grep 'CUDA_VISIBLE_DEVICES={gpu} ' | grep -v grep | "
        f"grep python | awk '{{print $2}}' | head -1")
    pid = pid_out.strip()
    return screen_name, (int(pid) if pid.isdigit() else None)


def job_status_check(job, log_dir, cwd):
    """Return new status for a running job."""
    screen_name = job["screen_name"]
    log_file = os.path.join(log_dir, f"{job['id']}.log")

    # 1. Output exists → completed
    if job.get("expected_output") and output_exists(job["expected_output"], cwd):
        return "completed", None

    # 2. OOM detected → failed_oom
    if detect_oom_in_log(log_file):
        return "failed_oom", "CUDA OOM detected"

    # 3. Screen alive + python alive → still running
    if screen_name and screen_exists(screen_name):
        if job.get("pid"):
            _, rc = run(f"kill -0 {job['pid']} 2>/dev/null")
            if rc == 0:
                return "running", None
            # Python died but the screen lingers → stale; step() kills the screen.
            return "failed_other", "Process exited without expected output (stale screen)"
        else:
            # No pid known; trust screen for now
            return "running", None

    # 4. Screen gone (or never recorded), no output → failed_other
    return "failed_other", "Screen exited without expected output"


def pending_jobs_in_active_phases(state, manifest):
    active_phases = []
    for phase in manifest.get("phases", []):
        phase_name = phase.get("name")
        if phase_ready(phase_name, state) and not phase_complete(phase_name, state):
            active_phases.append(phase_name)
    return [
        j for j in state["jobs"]
        if j["status"] == "pending" and j["phase"] in active_phases
    ]


def step(manifest, state, state_file, log_dir):
    """Run one scheduler step: poll, launch, update state."""
    cwd = manifest.get("cwd", ".")
    conda_env = manifest.get("conda", "base")
    conda_hook = resolve_conda_hook(manifest.get("conda_hook"))
    allowed_gpus = manifest.get("gpus", list(range(8)))
    max_parallel = manifest.get("max_parallel", len(allowed_gpus))
    gpu_free_threshold = manifest.get("gpu_free_threshold_mib",
                                       DEFAULT_GPU_FREE_THRESHOLD_MIB)
    oom_delay = manifest.get("oom_retry", {}).get("delay", 120)
    max_oom_attempts = manifest.get("oom_retry", {}).get("max_attempts", 3)

    # 1. Check running jobs
    for job in state["jobs"]:
        if job["status"] != "running":
            continue
        new_status, err = job_status_check(job, log_dir, cwd)
        if new_status in ("completed", "failed_oom", "failed_other"):
            # Cleanup must succeed before recording completion or allowing a retry.
            try:
                if job["screen_name"]:
                    kill_screen(job["screen_name"])
            except ScreenError as exc:
                job["status"] = "stuck"
                job["error"] = str(exc)
                job["completed"] = now()
                continue
            job["status"] = new_status
            job["error"] = err
            job["completed"] = now()

    # 2. Park non-OOM failures as terminal, retry OOM jobs that have waited long enough
    current_time = time.time()
    for job in state["jobs"]:
        if job["status"] == "failed_other":
            job["status"] = "stuck"   # no retry path exists for non-OOM failures
            continue
        if job["status"] != "failed_oom":
            continue
        if job["attempts"] >= max_oom_attempts:
            job["status"] = "stuck"
            continue
        # Wait oom_delay after failure before retry
        if job["completed"]:
            last = datetime.fromisoformat(job["completed"].rstrip("Z"))
            elapsed = (datetime.utcnow() - last).total_seconds()
            if elapsed >= oom_delay:
                job["status"] = "pending"  # Requeue

    # 2.5. Propagate blocked terminal status to phases whose dependency failed
    # (unless allow_failed_deps=True), so downstream jobs do not poll forever.
    changed = True
    while changed:
        changed = False
        _refresh_phase_statuses(state)
        for phase in state.get("phases", []):
            if phase.get("allow_failed_deps"):
                continue
            failed_deps = [d for d in phase.get("depends_on", []) if phase_failed(d, state)]
            if not failed_deps:
                continue
            for job in state["jobs"]:
                if job.get("phase") == phase["name"] and job["status"] == "pending":
                    job["status"] = "blocked"
                    job["error"] = f"Blocked by failed dependency phase: {', '.join(failed_deps)}"
                    job["completed"] = now()
                    changed = True

    # 3. Launch new jobs up to max_parallel
    batch_id = manifest.get("batch_id")
    pending = pending_jobs_in_active_phases(state, manifest)
    free = free_gpus(allowed_gpus, gpu_free_threshold)
    reserved = [j for j in state["jobs"] if j["status"] == "running"]
    if pending and free:
        # A cleanup failure is terminal for dependencies, but its surviving
        # screen still owns a GPU and counts toward max_parallel on restart.
        reserved.extend(
            j for j in state["jobs"]
            if j["status"] == "stuck" and j.get("gpu") is not None
            and j.get("screen_name") and screen_exists(j["screen_name"])
        )
    taken = {j["gpu"] for j in reserved if j.get("gpu") is not None}
    free = [g for g in free if g not in taken]

    slots = min(max_parallel - len(reserved), len(free), len(pending))
    for i in range(slots):
        job = pending[i]
        gpu = free[i]
        try:
            if batch_id is not None:
                screen_name, pid = launch_job(job, gpu, conda_env, cwd, log_dir, conda_hook, batch_id=batch_id)
            else:
                screen_name, pid = launch_job(job, gpu, conda_env, cwd, log_dir, conda_hook)
        except ScreenError as exc:
            job["status"] = "stuck"
            job["error"] = str(exc)
            continue
        job["status"] = "running"
        job["gpu"] = gpu
        job["screen_name"] = screen_name
        job["pid"] = pid
        job["attempts"] += 1
        job["started"] = now()
        job["completed"] = None
        job["error"] = None
        # If the next launch is interrupted, a restart must poll this screen
        # instead of treating it as stale and starting the job a second time.
        save_state(state, state_file)

    # 4. Update phase status
    _refresh_phase_statuses(state)
    save_state(state, state_file)


def all_done(state):
    return all(j["status"] in ("completed", "stuck", "blocked") for j in state["jobs"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--log", default=None, help="Human-readable log file")
    ap.add_argument("--log-dir", default=None,
                    help="Per-job log directory (default: cwd)")
    ap.add_argument("--poll", type=int, default=POLL_INTERVAL_SEC)
    args = ap.parse_args()

    with open(args.manifest) as f:
        manifest = json.load(f)
    manifest["_path"] = args.manifest
    _validate_manifest_deps(manifest)

    log_dir = args.log_dir or manifest.get("cwd", ".")
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    state = load_state(args.state, manifest)
    assign_jobs_to_phases(manifest, state)
    save_state(state, args.state)

    print(f"[{now()}] Queue manager started with {len(state['jobs'])} jobs")
    sys.stdout.flush()

    while not all_done(state):
        try:
            step(manifest, state, args.state, log_dir)
        except Exception as e:
            print(f"[{now()}] Step error: {e}")
            sys.stdout.flush()
        time.sleep(args.poll)

    n_ok = sum(1 for j in state["jobs"] if j["status"] == "completed")
    n_stuck = sum(1 for j in state["jobs"] if j["status"] == "stuck")
    n_blk = sum(1 for j in state["jobs"] if j["status"] == "blocked")
    if n_stuck or n_blk:
        print(f"[{now()}] All jobs terminal (completed={n_ok}, stuck={n_stuck}, blocked={n_blk})")
        raise SystemExit(1)
    print(f"[{now()}] All jobs done (completed={n_ok})")


if __name__ == "__main__":
    main()
