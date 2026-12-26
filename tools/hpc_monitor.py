#!/usr/bin/env python3
"""Read-only PBS Pro and Slurm batch scheduler monitoring."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


STATUSES = ("queued", "running", "completed", "failed", "cancelled", "unknown")
PBS_QUEUED = {"Q", "H", "W", "T"}
PBS_RUNNING = {"R", "E", "S"}
SLURM_QUEUED = {"PENDING", "CONFIGURING"}
SLURM_RUNNING = {"RUNNING", "COMPLETING"}
SLURM_FAILED = {"FAILED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL", "PREEMPTED"}
PBS_CANCEL_RE = re.compile(r"cancel|kill|signal|terminat|preempt", re.IGNORECASE)

def _value(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in record:
            return record[key]
        if "." in key:
            head, tail = key.split(".", 1)
            nested = record.get(head)
            if isinstance(nested, dict) and tail in nested:
                return nested[tail]
    return None

def _as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def _pbs_path(value: Any) -> str | None:
    if value is None or value == "":
        return None
    path = str(value)
    return path.split(":", 1)[1] if ":" in path else path

def _pbs_status(state: str, exit_code: int | None, comment: str) -> tuple[str, str | None]:
    if state in PBS_QUEUED:
        return "queued", None
    if state in PBS_RUNNING:
        return "running", None
    if state in {"F", "C"}:
        if exit_code is None:
            return "unknown", "exit_code_missing"
        if exit_code == 0:
            return "completed", None
        if exit_code >= 128 or PBS_CANCEL_RE.search(comment):
            return "cancelled", "cancelled_by_scheduler_or_signal"
        return "failed", "exit_code_nonzero"
    return "unknown", f"unrecognized_state:{state or '<missing>'}"


def _pbs_job(job_id: str, record: dict[str, Any]) -> dict[str, Any]:
    state_raw = str(_value(record, "job_state", "Job_State") or "").strip()
    state = state_raw.upper()
    exit_code = _as_int(_value(record, "Exit_status", "exit_status"))
    comment = str(_value(record, "comment", "Comment") or "")
    status, reason = _pbs_status(state, exit_code, comment)
    return {
        "job_id": job_id,
        "name": _value(record, "Job_Name", "job_name"),
        "state_raw": state_raw or None,
        "status": status,
        "exit_code": exit_code,
        "walltime_used": _value(record, "resources_used.walltime", "resources_used.walltime_seconds"),
        "walltime_limit": _value(record, "Resource_List.walltime", "resource_list.walltime"),
        "queue": _value(record, "queue", "Queue"),
        "account": _value(record, "Account_Name", "account", "Account"),
        "nodes": _value(record, "exec_host", "exec_vnode", "NodeList"),
        "stdout_path": _pbs_path(_value(record, "Output_Path", "output_path")),
        "stderr_path": _pbs_path(_value(record, "Error_Path", "error_path")),
        "reason": reason,
    }


def parse_pbs_json(text: str) -> dict[str, dict[str, Any]]:
    try:
        payload = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    jobs = payload.get("Jobs", payload.get("jobs", {}))
    if not isinstance(jobs, dict):
        return {}
    return {
        str(job_id): _pbs_job(str(job_id), record)
        for job_id, record in jobs.items()
        if isinstance(record, dict)
    }


def parse_pbs_text(text: str) -> dict[str, dict[str, Any]]:
    jobs: dict[str, dict[str, Any]] = {}
    current_id: str | None = None
    current: dict[str, Any] = {}
    last_key: str | None = None
    for line in text.splitlines():
        job_match = re.match(r"^\s*Job Id:\s*(\S+)\s*$", line)
        if job_match:
            if current_id is not None:
                jobs[current_id] = _pbs_job(current_id, current)
            current_id = job_match.group(1)
            current = {}
            last_key = None
            continue
        if current_id is not None and line.startswith("\t") and last_key is not None:
            current[last_key] = f"{current[last_key]}{line.lstrip()}"
            continue
        field_match = re.match(r"^\s*([^=\s]+)\s*=\s*(.*?)\s*$", line)
        if current_id is not None and field_match:
            last_key = field_match.group(1)
            current[last_key] = field_match.group(2)
    if current_id is not None:
        jobs[current_id] = _pbs_job(current_id, current)
    return jobs


def _parse_pbs(text: str) -> tuple[dict[str, dict[str, Any]], bool]:
    stripped = text.strip()
    if not stripped:
        return {}, False
    if stripped.startswith("{"):
        jobs = parse_pbs_json(text)
        return jobs, not jobs
    jobs = parse_pbs_text(text)
    return jobs, not jobs


def _slurm_status(state_raw: str) -> tuple[str, str | None]:
    state = state_raw.upper().strip()
    if state in SLURM_QUEUED:
        return "queued", None
    if state in SLURM_RUNNING:
        return "running", None
    if state.startswith("CANCELLED"):
        return "cancelled", None
    if state == "COMPLETED":
        return "completed", None
    if state in SLURM_FAILED:
        return "failed", None
    return "unknown", f"unrecognized_state:{state or '<missing>'}"


def _slurm_exit_code(raw: str) -> int | None:
    value = raw.strip().split(":", 1)[0]
    return _as_int(value)

def _slurm_job(
    job_id: str,
    name: str,
    state_raw: str,
    exit_code: int | None,
    walltime_used: str,
    walltime_limit: str,
    partition: str,
    account: str,
    nodes: str,
    stdout_path: str | None = None,
    stderr_path: str | None = None,
) -> dict[str, Any]:
    status, reason = _slurm_status(state_raw)
    return {
        "job_id": job_id,
        "name": name or None,
        "state_raw": state_raw or None,
        "status": status,
        "exit_code": exit_code,
        "walltime_used": walltime_used or None,
        "walltime_limit": walltime_limit or None,
        "queue": partition or None,
        "account": account or None,
        "nodes": nodes or None,
        "stdout_path": stdout_path or None,
        "stderr_path": stderr_path or None,
        "reason": reason,
    }


def _parse_slurm_squeue(text: str) -> tuple[dict[str, dict[str, Any]], bool]:
    jobs: dict[str, dict[str, Any]] = {}
    malformed = False
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split("|")
        if len(fields) != 10 or not fields[0].strip():
            malformed = True
            continue
        job_id, state, used, limit, partition, account, nodes, stdout, stderr, name = fields
        jobs[job_id] = _slurm_job(
            job_id,
            name,
            state,
            None,
            used,
            limit,
            partition,
            account,
            nodes,
            stdout,
            stderr,
        )
    return jobs, malformed


def parse_slurm_squeue(text: str) -> dict[str, dict[str, Any]]:
    return _parse_slurm_squeue(text)[0]


def _base_slurm_job_id(raw: str) -> str:
    return raw.split(".", 1)[0]


def _parse_slurm_sacct(text: str) -> tuple[dict[str, dict[str, Any]], bool]:
    jobs: dict[str, dict[str, Any]] = {}
    malformed = False
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split("|")
        if len(fields) != 9 or not fields[0].strip():
            malformed = True
            continue
        raw_id, name, state, exit_code, used, limit, partition, account, nodes = fields
        job_id = _base_slurm_job_id(raw_id)
        jobs[job_id] = _slurm_job(
            job_id,
            name,
            state,
            _slurm_exit_code(exit_code),
            used,
            limit,
            partition,
            account,
            nodes,
        )
    return jobs, malformed


def parse_slurm_sacct(text: str) -> dict[str, dict[str, Any]]:
    return _parse_slurm_sacct(text)[0]


def build_command(scheduler: str, job_ids: list[str], command: str) -> list[str]:
    if scheduler == "pbs" and command == "qstat":
        return ["qstat", "-xf", "-F", "json", *job_ids]
    joined = ",".join(job_ids)
    if scheduler == "slurm" and command == "squeue":
        return ["squeue", "-h", "-j", joined, "-o", "%i|%T|%M|%l|%P|%a|%N|%o|%e|%j"]
    if scheduler == "slurm" and command == "sacct":
        return [
            "sacct", "-n", "-P", "-X", "-j", joined,
            "--format=JobIDRaw,JobName,State,ExitCode,Elapsed,Timelimit,Partition,Account,NodeList",
        ]
    raise ValueError(f"unsupported scheduler command: {scheduler}/{command}")


def execute_command(command: list[str], ssh_host: str | None) -> subprocess.CompletedProcess[str]:
    full_command = ["ssh", ssh_host, shlex.join(command)] if ssh_host else command
    return subprocess.run(full_command, capture_output=True, text=True, check=False)


def _command_available(command: str, ssh_host: str | None) -> bool:
    if ssh_host:
        probe = ["ssh", ssh_host, "command", "-v", command]
    else:
        probe = ["sh", "-lc", f"command -v {command}"]
    result = subprocess.run(probe, capture_output=True, text=True, check=False)
    return result.returncode == 0


def detect_scheduler(fixture_paths: list[Path | None], ssh_host: str | None) -> str:
    if fixture_paths and fixture_paths[0] is not None:
        return "pbs"
    if len(fixture_paths) > 1 and any(path is not None for path in fixture_paths[1:]):
        return "slurm"
    if _command_available("qstat", ssh_host):
        return "pbs"
    if _command_available("squeue", ssh_host):
        return "slurm"
    raise RuntimeError("could not detect PBS Pro or Slurm scheduler")


def _read_fixture(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _unknown_job(job_id: str, reason: str) -> dict[str, Any]:
    return {
        "job_id": job_id,
        "name": None,
        "state_raw": None,
        "status": "unknown",
        "exit_code": None,
        "walltime_used": None,
        "walltime_limit": None,
        "queue": None,
        "account": None,
        "nodes": None,
        "stdout_path": None,
        "stderr_path": None,
        "reason": reason,
    }


def _lookup_job(job_id: str, parsed: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if job_id in parsed:
        return parsed[job_id]
    prefix = f"{job_id}."
    matches = [record for key, record in parsed.items() if key.startswith(prefix)]
    return matches[0] if len(matches) == 1 else None


def _ordered_jobs(
    job_ids: list[str], parsed: dict[str, dict[str, Any]], missing_reason: str
) -> list[dict[str, Any]]:
    return [_lookup_job(job_id, parsed) or _unknown_job(job_id, missing_reason) for job_id in job_ids]


def build_result(scheduler: str, jobs: list[dict[str, Any]]) -> dict[str, Any]:
    summary = {status: 0 for status in STATUSES}
    for job in jobs:
        status = job.get("status", "unknown")
        summary[status if status in summary else "unknown"] += 1
    return {"version": 1, "scheduler": scheduler, "jobs": jobs, "summary": summary}


def _monitor_pbs(
    job_ids: list[str],
    qstat_file: Path | None,
    ssh_host: str | None,
    qstat_text: str | None,
) -> dict[str, Any]:
    command_failed = False
    if qstat_text is None and qstat_file is not None:
        qstat_text = _read_fixture(qstat_file)
    if qstat_text is None:
        result = execute_command(build_command("pbs", job_ids, "qstat"), ssh_host)
        qstat_text = result.stdout
        command_failed = result.returncode != 0
        if command_failed:
            plain = execute_command(["qstat", "-xf", *job_ids], ssh_host)
            if plain.returncode == 0:
                qstat_text = plain.stdout
                command_failed = False
    parsed, malformed = _parse_pbs(qstat_text)
    if command_failed:
        reason = "scheduler_command_failed"
    elif malformed:
        reason = "malformed_output"
    else:
        reason = "job_not_found_or_history_unavailable"
    return build_result("pbs", _ordered_jobs(job_ids, parsed, reason))


def _monitor_slurm(
    job_ids: list[str],
    squeue_file: Path | None,
    sacct_file: Path | None,
    ssh_host: str | None,
    squeue_text: str | None,
    sacct_text: str | None,
) -> dict[str, Any]:
    queue_failed = False
    account_failed = False
    if squeue_text is None and squeue_file is not None:
        squeue_text = _read_fixture(squeue_file)
    if sacct_text is None and sacct_file is not None:
        sacct_text = _read_fixture(sacct_file)
    if squeue_text is None:
        result = execute_command(build_command("slurm", job_ids, "squeue"), ssh_host)
        squeue_text = result.stdout
        queue_failed = result.returncode != 0
    if sacct_text is None:
        result = execute_command(build_command("slurm", job_ids, "sacct"), ssh_host)
        sacct_text = result.stdout
        account_failed = result.returncode != 0
    active, active_malformed = _parse_slurm_squeue(squeue_text)
    historical, historical_malformed = _parse_slurm_sacct(sacct_text)
    parsed = {**historical, **active}
    malformed = active_malformed or historical_malformed
    reason = "malformed_output" if malformed else "job_not_found_or_history_unavailable"
    if queue_failed and account_failed:
        reason = "job_not_found_or_history_unavailable"
    return build_result("slurm", _ordered_jobs(job_ids, parsed, reason))


def monitor_jobs(
    scheduler: str,
    job_ids: list[str],
    qstat_file: Path | None,
    squeue_file: Path | None,
    sacct_file: Path | None,
    ssh_host: str | None,
    qstat_text: str | None = None,
    squeue_text: str | None = None,
    sacct_text: str | None = None,
) -> dict[str, Any]:
    if scheduler == "auto":
        if qstat_text is not None:
            scheduler = "pbs"
        elif squeue_text is not None or sacct_text is not None:
            scheduler = "slurm"
        else:
            scheduler = detect_scheduler([qstat_file, squeue_file, sacct_file], ssh_host)
    if scheduler == "pbs":
        return _monitor_pbs(job_ids, qstat_file, ssh_host, qstat_text)
    if scheduler == "slurm":
        return _monitor_slurm(job_ids, squeue_file, sacct_file, ssh_host, squeue_text, sacct_text)
    raise ValueError(f"unsupported scheduler: {scheduler}")


def _parse_job_ids(raw: str) -> list[str]:
    job_ids = [job_id.strip() for job_id in raw.split(",") if job_id.strip()]
    if not job_ids:
        raise ValueError("--jobs must contain at least one job ID")
    return job_ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scheduler", choices=("auto", "pbs", "slurm"), required=True)
    parser.add_argument("--jobs", required=True, help="Comma-separated scheduler job IDs")
    parser.add_argument("--ssh", dest="ssh_host")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--qstat-file", type=Path)
    parser.add_argument("--squeue-file", type=Path)
    parser.add_argument("--sacct-file", type=Path)
    args = parser.parse_args(argv)
    try:
        job_ids = _parse_job_ids(args.jobs)
        result = monitor_jobs(
            scheduler=args.scheduler,
            job_ids=job_ids,
            qstat_file=args.qstat_file,
            squeue_file=args.squeue_file,
            sacct_file=args.sacct_file,
            ssh_host=args.ssh_host,
        )
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
