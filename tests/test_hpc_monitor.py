from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from tools import hpc_monitor


PBS_JSON = json.dumps(
    {
        "Jobs": {
            "101.server": {
                "Job_Name": "queued-job",
                "job_state": "Q",
                "queue": "short",
                "Account_Name": "science",
            },
            "102.server": {
                "Job_Name": "running-job",
                "job_state": "R",
                "resources_used.walltime": "00:12:34",
                "Resource_List.walltime": "01:00:00",
                "queue": "gpu",
                "Account_Name": "science",
                "exec_host": "node01/0+node02/0",
                "Output_Path": "head:/work/run.out",
                "Error_Path": "head:/work/run.err",
            },
            "103.server": {
                "Job_Name": "completed-job",
                "job_state": "F",
                "Exit_status": 0,
                "resources_used.walltime": "00:02:03",
                "Resource_List.walltime": "00:10:00",
            },
            "104.server": {
                "Job_Name": "failed-job",
                "job_state": "F",
                "Exit_status": 2,
            },
            "105.server": {
                "Job_Name": "cancelled-job",
                "job_state": "C",
                "Exit_status": 143,
                "comment": "Job was killed by user request",
            },
            "106.server": {
                "Job_Name": "unknown-job",
                "job_state": "X",
            },
        }
    }
)


PBS_TEXT = """\
Job Id: 201.server
    Job_Name = held-job
    job_state = H
    queue = batch
    Account_Name = astronomy

Job Id: 202.server
    Job_Name = exiting-job
    job_state = E
    resources_used.walltime = 00:00:09
    Resource_List.walltime = 00:01:00
    exec_host = cn001/0+cn002/0
    Output_Path = cn001:/tmp/exiting.out
    Error_Path = cn001:/tmp/exiting.err
"""


SLURM_SQUEUE = """\
301|PENDING|00:00|01:00:00|gpu|proj|node[01-02]|/tmp/301.out|/tmp/301.err|queued-job
302|RUNNING|00:11|02:00:00|debug|proj|node03|/tmp/302.out|/tmp/302.err|running-job
"""


SLURM_SACCT = """\
303|completed-job|COMPLETED|0:0|00:03:04|00:10:00|gpu|proj|node04
304|failed-job|FAILED|2:0|00:01:00|00:10:00|gpu|proj|node05
305|cancelled-job|CANCELLED by 1000|0:15|00:00:30|00:10:00|gpu|proj|node06
"""


def job_map(result: dict) -> dict[str, dict]:
    return {job["job_id"]: job for job in result["jobs"]}


def assert_summary(result: dict, **expected: int) -> None:
    for status, count in expected.items():
        assert result["summary"][status] == count


def test_parse_pbs_json_extracts_fields_and_maps_all_statuses() -> None:
    jobs = hpc_monitor.parse_pbs_json(PBS_JSON)

    assert [jobs[f"{job_id}.server"]["status"] for job_id in range(101, 107)] == [
        "queued",
        "running",
        "completed",
        "failed",
        "cancelled",
        "unknown",
    ]
    assert jobs["102.server"]["name"] == "running-job"
    assert jobs["102.server"]["walltime_used"] == "00:12:34"
    assert jobs["102.server"]["walltime_limit"] == "01:00:00"
    assert jobs["102.server"]["queue"] == "gpu"
    assert jobs["102.server"]["account"] == "science"
    assert jobs["102.server"]["nodes"] == "node01/0+node02/0"
    assert jobs["102.server"]["stdout_path"] == "/work/run.out"
    assert jobs["102.server"]["stderr_path"] == "/work/run.err"
    assert jobs["103.server"]["exit_code"] == 0
    assert jobs["104.server"]["exit_code"] == 2
    assert jobs["105.server"]["reason"] == "cancelled_by_scheduler_or_signal"
    assert "unrecognized" in jobs["106.server"]["reason"]


def test_parse_pbs_json_accepts_single_job_payload() -> None:
    payload = json.dumps({"Jobs": {"107.server": {"job_state": "W"}}})

    jobs = hpc_monitor.parse_pbs_json(payload)

    assert jobs["107.server"]["status"] == "queued"
    assert jobs["107.server"]["state_raw"] == "W"


def test_parse_pbs_plain_qstat_xf_extracts_blocks_and_maps_running_states() -> None:
    jobs = hpc_monitor.parse_pbs_text(PBS_TEXT)

    assert jobs["201.server"]["status"] == "queued"
    assert jobs["201.server"]["queue"] == "batch"
    assert jobs["201.server"]["account"] == "astronomy"
    assert jobs["202.server"]["status"] == "running"
    assert jobs["202.server"]["walltime_used"] == "00:00:09"
    assert jobs["202.server"]["walltime_limit"] == "00:01:00"
    assert jobs["202.server"]["stdout_path"] == "/tmp/exiting.out"
    assert jobs["202.server"]["stderr_path"] == "/tmp/exiting.err"


@pytest.mark.parametrize("raw_state", ["Q", "H", "W", "T"])
def test_pbs_queued_state_mapping(raw_state: str) -> None:
    payload = json.dumps({"Jobs": {"job.server": {"job_state": raw_state}}})

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "queued"


@pytest.mark.parametrize("raw_state", ["R", "E", "S"])
def test_pbs_running_state_mapping(raw_state: str) -> None:
    payload = json.dumps({"Jobs": {"job.server": {"job_state": raw_state}}})

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "running"


def test_pbs_terminal_state_with_zero_exit_is_completed() -> None:
    payload = json.dumps({"Jobs": {"job.server": {"job_state": "C", "Exit_status": 0}}})

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "completed"
    assert job["reason"] is None


def test_pbs_terminal_state_with_nonzero_exit_is_failed() -> None:
    payload = json.dumps({"Jobs": {"job.server": {"job_state": "F", "Exit_status": 1}}})

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "failed"
    assert job["reason"] == "exit_code_nonzero"


def test_pbs_cancelled_comment_wins_over_generic_failure() -> None:
    payload = json.dumps(
        {"Jobs": {"job.server": {"job_state": "F", "Exit_status": 9, "comment": "cancelled"}}}
    )

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "cancelled"


def test_pbs_missing_exit_code_is_unknown_with_reason() -> None:
    payload = json.dumps({"Jobs": {"job.server": {"job_state": "F"}}})

    job = hpc_monitor.parse_pbs_json(payload)["job.server"]

    assert job["status"] == "unknown"
    assert job["reason"] == "exit_code_missing"


def test_malformed_pbs_json_returns_no_jobs() -> None:
    assert hpc_monitor.parse_pbs_json("{bad json") == {}


def test_non_mapping_pbs_json_returns_no_jobs() -> None:
    assert hpc_monitor.parse_pbs_json("[]") == {}


def test_malformed_pbs_text_returns_no_jobs() -> None:
    assert hpc_monitor.parse_pbs_text("not qstat output") == {}


def test_parse_slurm_squeue_extracts_active_job_fields() -> None:
    jobs = hpc_monitor.parse_slurm_squeue(SLURM_SQUEUE)

    assert jobs["301"]["status"] == "queued"
    assert jobs["301"]["state_raw"] == "PENDING"
    assert jobs["301"]["walltime_used"] == "00:00"
    assert jobs["301"]["walltime_limit"] == "01:00:00"
    assert jobs["301"]["queue"] == "gpu"
    assert jobs["301"]["account"] == "proj"
    assert jobs["301"]["nodes"] == "node[01-02]"
    assert jobs["301"]["stdout_path"] == "/tmp/301.out"
    assert jobs["301"]["stderr_path"] == "/tmp/301.err"
    assert jobs["301"]["name"] == "queued-job"
    assert jobs["302"]["status"] == "running"


@pytest.mark.parametrize("raw_state", ["PENDING", "CONFIGURING"])
def test_slurm_queued_state_mapping(raw_state: str) -> None:
    line = f"401|{raw_state}|00:00|01:00|p|a|n|||job"

    job = hpc_monitor.parse_slurm_squeue(line)["401"]

    assert job["status"] == "queued"


@pytest.mark.parametrize("raw_state", ["RUNNING", "COMPLETING"])
def test_slurm_running_state_mapping(raw_state: str) -> None:
    line = f"402|{raw_state}|00:00|01:00|p|a|n|||job"

    job = hpc_monitor.parse_slurm_squeue(line)["402"]

    assert job["status"] == "running"


def test_parse_slurm_sacct_maps_finished_statuses_and_exit_code() -> None:
    jobs = hpc_monitor.parse_slurm_sacct(SLURM_SACCT)

    assert jobs["303"]["status"] == "completed"
    assert jobs["303"]["exit_code"] == 0
    assert jobs["303"]["walltime_used"] == "00:03:04"
    assert jobs["303"]["walltime_limit"] == "00:10:00"
    assert jobs["303"]["queue"] == "gpu"
    assert jobs["303"]["account"] == "proj"
    assert jobs["303"]["nodes"] == "node04"
    assert jobs["304"]["status"] == "failed"
    assert jobs["304"]["exit_code"] == 2
    assert jobs["305"]["status"] == "cancelled"


@pytest.mark.parametrize(
    "raw_state, expected",
    [
        ("COMPLETED", "completed"),
        ("CANCELLED by 42", "cancelled"),
        ("CANCELLED+", "cancelled"),
        ("FAILED", "failed"),
        ("TIMEOUT", "failed"),
        ("OUT_OF_MEMORY", "failed"),
        ("NODE_FAIL", "failed"),
        ("PREEMPTED", "failed"),
    ],
)
def test_slurm_accounting_state_mapping(raw_state: str, expected: str) -> None:
    line = f"403|job|{raw_state}|1:0|00:01|00:02|p|a|n"

    job = hpc_monitor.parse_slurm_sacct(line)["403"]

    assert job["status"] == expected


def test_slurm_unrecognized_state_is_unknown_with_reason() -> None:
    line = "404|job|SUSPENDED|0:0|00:01|00:02|p|a|n"

    job = hpc_monitor.parse_slurm_sacct(line)["404"]

    assert job["status"] == "unknown"
    assert job["reason"] == "unrecognized_state:SUSPENDED"


def test_slurm_job_step_ids_are_normalized_to_requested_job_id() -> None:
    line = "405.batch|job|COMPLETED|0:0|00:01|00:02|p|a|n"

    jobs = hpc_monitor.parse_slurm_sacct(line)

    assert "405" in jobs
    assert jobs["405"]["job_id"] == "405"


def test_malformed_slurm_lines_are_reported_as_parse_errors() -> None:
    jobs, malformed = hpc_monitor._parse_slurm_squeue("missing|fields")

    assert jobs == {}
    assert malformed is True


def test_monitor_pbs_adds_requested_missing_job_as_unknown() -> None:
    result = hpc_monitor.monitor_jobs(
        scheduler="pbs",
        job_ids=["101.server", "999.server"],
        qstat_file=None,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
        qstat_text=PBS_JSON,
    )

    jobs = job_map(result)
    assert jobs["101.server"]["status"] == "queued"
    assert jobs["999.server"]["status"] == "unknown"
    assert jobs["999.server"]["reason"] == "job_not_found_or_history_unavailable"
    assert_summary(result, queued=1, unknown=1)


def test_monitor_pbs_plain_fixture_supports_a_multi_job_batch(tmp_path: Path) -> None:
    fixture = tmp_path / "qstat.txt"
    fixture.write_text(PBS_TEXT, encoding="utf-8")

    result = hpc_monitor.monitor_jobs(
        scheduler="pbs",
        job_ids=["201.server", "202.server"],
        qstat_file=fixture,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
    )

    assert [job["job_id"] for job in result["jobs"]] == ["201.server", "202.server"]
    assert_summary(result, queued=1, running=1)


def test_monitor_pbs_malformed_fixture_marks_requested_jobs_unknown(tmp_path: Path) -> None:
    fixture = tmp_path / "qstat.txt"
    fixture.write_text("garbled scheduler response", encoding="utf-8")

    result = hpc_monitor.monitor_jobs(
        scheduler="pbs",
        job_ids=["501.server"],
        qstat_file=fixture,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
    )

    job = result["jobs"][0]
    assert job["status"] == "unknown"
    assert job["reason"] == "malformed_output"


def test_monitor_slurm_prefers_active_record_over_accounting_record() -> None:
    result = hpc_monitor.monitor_jobs(
        scheduler="slurm",
        job_ids=["301", "303"],
        qstat_file=None,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
        squeue_text=SLURM_SQUEUE,
        sacct_text="301|old|FAILED|1:0|00:01|01:00|p|a|n\n" + SLURM_SACCT,
    )

    jobs = job_map(result)
    assert jobs["301"]["status"] == "queued"
    assert jobs["301"]["name"] == "queued-job"
    assert jobs["303"]["status"] == "completed"


def test_monitor_slurm_missing_history_is_unknown_not_failed() -> None:
    result = hpc_monitor.monitor_jobs(
        scheduler="slurm",
        job_ids=["999"],
        qstat_file=None,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
        squeue_text="",
        sacct_text="",
    )

    job = result["jobs"][0]
    assert job["status"] == "unknown"
    assert job["reason"] == "job_not_found_or_history_unavailable"
    assert_summary(result, unknown=1)


def test_monitor_slurm_malformed_output_is_unknown(tmp_path: Path) -> None:
    squeue = tmp_path / "squeue.txt"
    sacct = tmp_path / "sacct.txt"
    squeue.write_text("not|a|valid|row", encoding="utf-8")
    sacct.write_text("also|not|a|valid|row", encoding="utf-8")

    result = hpc_monitor.monitor_jobs(
        scheduler="slurm",
        job_ids=["600"],
        qstat_file=None,
        squeue_file=squeue,
        sacct_file=sacct,
        ssh_host=None,
    )

    assert result["jobs"][0]["status"] == "unknown"
    assert result["jobs"][0]["reason"] == "malformed_output"


def test_auto_scheduler_infers_pbs_from_qstat_fixture(tmp_path: Path) -> None:
    fixture = tmp_path / "qstat.json"
    fixture.write_text(PBS_JSON, encoding="utf-8")

    result = hpc_monitor.monitor_jobs(
        scheduler="auto",
        job_ids=["101.server"],
        qstat_file=fixture,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
    )

    assert result["scheduler"] == "pbs"


def test_auto_scheduler_infers_slurm_from_slurm_fixtures(tmp_path: Path) -> None:
    squeue = tmp_path / "squeue.txt"
    sacct = tmp_path / "sacct.txt"
    squeue.write_text(SLURM_SQUEUE, encoding="utf-8")
    sacct.write_text(SLURM_SACCT, encoding="utf-8")

    result = hpc_monitor.monitor_jobs(
        scheduler="auto",
        job_ids=["301"],
        qstat_file=None,
        squeue_file=squeue,
        sacct_file=sacct,
        ssh_host=None,
    )

    assert result["scheduler"] == "slurm"


def test_build_scheduler_commands_use_requested_job_ids() -> None:
    assert hpc_monitor.build_command("pbs", ["1", "2"], "qstat") == [
        "qstat",
        "-xf",
        "-F",
        "json",
        "1",
        "2",
    ]
    assert hpc_monitor.build_command("slurm", ["1", "2"], "squeue") == [
        "squeue",
        "-h",
        "-j",
        "1,2",
        "-o",
        "%i|%T|%M|%l|%P|%a|%N|%o|%e|%j",
    ]
    assert hpc_monitor.build_command("slurm", ["1", "2"], "sacct") == [
        "sacct",
        "-n",
        "-P",
        "-X",
        "-j",
        "1,2",
        "--format=JobIDRaw,JobName,State,ExitCode,Elapsed,Timelimit,Partition,Account,NodeList",
    ]


def test_execute_command_quotes_remote_ssh_command_safely() -> None:
    completed = subprocess.CompletedProcess(["ssh"], 0, "output", "")
    cmd = hpc_monitor.build_command("slurm", ["101"], "squeue")
    with patch.object(hpc_monitor.subprocess, "run", return_value=completed) as run:
        result = hpc_monitor.execute_command(cmd, "login.example")

    assert result.stdout == "output"
    argv = run.call_args.args[0]
    assert argv[:2] == ["ssh", "login.example"]
    assert "'%i|%T|%M|%l|%P|%a|%N|%o|%e|%j'" in argv[2]
    assert run.call_args.kwargs["capture_output"] is True
    assert run.call_args.kwargs["text"] is True
    assert run.call_args.kwargs["check"] is False


def test_parse_pbs_json_supports_nested_resources_and_short_job_id_lookup() -> None:
    nested_pbs = json.dumps({
        "Jobs": {
            "888.pbs-server": {
                "Job_Name": "nested-run",
                "job_state": "R",
                "resources_used": {"walltime": "01:23:45"},
                "Resource_List": {"walltime": "04:00:00"},
                "queue": "gpu",
                "Account_Name": "phy",
            }
        }
    })
    result = hpc_monitor.monitor_jobs(
        scheduler="pbs",
        job_ids=["888"],
        qstat_file=None,
        squeue_file=None,
        sacct_file=None,
        ssh_host=None,
        qstat_text=nested_pbs,
    )
    job = result["jobs"][0]
    assert job["job_id"] == "888.pbs-server"
    assert job["status"] == "running"
    assert job["walltime_used"] == "01:23:45"
    assert job["walltime_limit"] == "04:00:00"


def test_parse_pbs_text_joins_tab_continued_lines() -> None:
    wrapped = (
        "Job Id: 205.server\n"
        "    Job_Name = wrapped-job\n"
        "    job_state = R\n"
        "    Output_Path = cn01:/very/long/path/\n"
        "\tsubdir/output.log\n"
    )
    jobs = hpc_monitor.parse_pbs_text(wrapped)
    assert jobs["205.server"]["stdout_path"] == "/very/long/path/subdir/output.log"


def test_auto_scheduler_checks_remote_qstat_then_squeue() -> None:
    responses = [
        subprocess.CompletedProcess([], 0, "/usr/bin/qstat\n", ""),
    ]
    with patch.object(hpc_monitor.subprocess, "run", side_effect=responses) as run:
        scheduler = hpc_monitor.detect_scheduler([], "remote.example")

    assert scheduler == "pbs"
    assert run.call_args.args[0] == ["ssh", "remote.example", "command", "-v", "qstat"]


def test_auto_scheduler_uses_slurm_when_qstat_unavailable() -> None:
    responses = [
        subprocess.CompletedProcess([], 1, "", ""),
        subprocess.CompletedProcess([], 0, "/usr/bin/squeue\n", ""),
    ]
    with patch.object(hpc_monitor.subprocess, "run", side_effect=responses):
        assert hpc_monitor.detect_scheduler([], "remote.example") == "slurm"


def test_cli_writes_json_output_file(tmp_path: Path) -> None:
    fixture = tmp_path / "qstat.json"
    output = tmp_path / "result.json"
    fixture.write_text(PBS_JSON, encoding="utf-8")

    exit_code = hpc_monitor.main(
        [
            "--scheduler",
            "pbs",
            "--jobs",
            "101.server,103.server",
            "--qstat-file",
            str(fixture),
            "--output",
            str(output),
        ]
    )

    assert exit_code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert payload["scheduler"] == "pbs"
    assert_summary(payload, queued=1, completed=1)


def test_cli_prints_json_when_output_is_omitted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    fixture = tmp_path / "squeue.txt"
    history = tmp_path / "sacct.txt"
    fixture.write_text(SLURM_SQUEUE, encoding="utf-8")
    history.write_text("", encoding="utf-8")

    exit_code = hpc_monitor.main(
        [
            "--scheduler",
            "slurm",
            "--jobs",
            "301",
            "--squeue-file",
            str(fixture),
            "--sacct-file",
            str(history),
        ]
    )

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["jobs"][0]["status"] == "queued"


def test_cli_rejects_empty_job_list() -> None:
    with pytest.raises(SystemExit):
        hpc_monitor.main(["--scheduler", "pbs", "--jobs", ","])


def test_summary_contains_all_normalized_statuses() -> None:
    result = hpc_monitor.build_result("pbs", [{"status": "queued"}])

    assert list(result["summary"]) == [
        "queued",
        "running",
        "completed",
        "failed",
        "cancelled",
        "unknown",
    ]
    assert result["summary"]["queued"] == 1
    assert result["summary"]["unknown"] == 0
