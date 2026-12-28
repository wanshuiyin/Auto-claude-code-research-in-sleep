"""Regression tests for save_trace.sh's per-run call numbering."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

TRACE = Path(__file__).resolve().parents[1] / "tools" / "save_trace.sh"


def save(project, label, *, purpose="audit", mode="full"):
    result = subprocess.run(
        ["bash", str(TRACE), "--skill", "citation-audit", "--purpose", purpose,
         "--prompt", f"check {label}", "--response", f"answer {label}",
         "--thread-id", label, "--trace-mode", mode],
        cwd=project, check=False, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_incremental_trace_preserves_calls_after_gaps(tmp_path):
    save(tmp_path, "first")
    save(tmp_path, "second")
    run = next((tmp_path / ".aris/traces/citation-audit").iterdir())
    # A partial copy retained call 2 and only the response for call 1.
    (run / "001-audit.request.json").unlink()
    before = {p.name: p.read_bytes() for p in run.glob("00*-audit.*")}

    save(tmp_path, "third", mode="meta")
    assert all((run / name).read_bytes() == data for name, data in before.items())
    assert json.loads((run / "003-audit.meta.json").read_text())["thread_id"] == "third"
    assert not (run / "003-audit.response.md").exists()

    # A later call may leave only its response or metadata behind.
    (run / "004-audit.response.md").write_text("orphan")
    (run / "005-audit.meta.json").write_text("{}")
    save(tmp_path, "sixth")
    assert (run / "006-audit.response.md").read_text() == "answer sixth"


def test_parallel_traces_keep_complete_call_pairs(tmp_path):
    save(tmp_path, "initial")
    labels = [f"thread-{n}" for n in range(6)]
    start = Barrier(len(labels))

    def submit(label):
        start.wait(timeout=10)
        save(tmp_path, label)

    with ThreadPoolExecutor(max_workers=len(labels)) as pool:
        list(pool.map(submit, labels))

    run = next((tmp_path / ".aris/traces/citation-audit").iterdir())
    requests = sorted(run.glob("*.request.json"))
    assert len(requests) == len(labels) + 1
    seen = set()
    for number, request in enumerate(requests, 1):
        prefix = f"{number:03d}-audit"
        assert request.name == f"{prefix}.request.json"
        body = json.loads(request.read_text())
        meta = json.loads((run / f"{prefix}.meta.json").read_text())
        assert body["call_number"] == meta["call_number"] == number
        label = meta["thread_id"]
        assert body["prompt"].strip() == f"check {label}"
        assert (run / f"{prefix}.response.md").read_text() == f"answer {label}"
        seen.add(label)
    assert seen == {"initial", *labels}


def test_allocation_survives_crlf_stdout(tmp_path, monkeypatch):
    # Simulate native Windows Python writing to a Bash command substitution.
    (tmp_path / "sitecustomize.py").write_text(
        'import sys\nsys.stdout.reconfigure(newline="\\r\\n")\n', encoding="utf-8"
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    save(tmp_path, "crlf")
    run = next((tmp_path / ".aris/traces/citation-audit").iterdir())
    assert json.loads((run / "001-audit.meta.json").read_text())["thread_id"] == "crlf"
    assert (run / "001-audit.response.md").read_text() == "answer crlf"
