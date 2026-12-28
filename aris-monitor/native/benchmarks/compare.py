"""Compare the two production scanners on identical temporary Claude sessions."""
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time

native = Path(__file__).resolve().parents[1]
warmup, iterations = 10, 200


def fixture(home, busy=False):
    sessions = home / ".claude/sessions"
    project = home / ".claude/projects/-demo"
    for folder in (sessions, project):
        folder.mkdir(parents=True, exist_ok=True)
    message = {"type": "assistant", "message": {"stop_reason": "end_turn", "content": ["x" * 6000]}}
    transcript = (json.dumps(message) + "\n") * 45 + '{"type":"queue-operation"}\n'
    logs = []
    for i in range(5):
        status = "waiting" if i == 0 else "busy" if busy else "idle"
        info = dict(name=f"Example {i}", sessionId=f"s{i}", cwd="/demo",
                    status=status, updatedAt=int(time.time() * 1000))
        (sessions / f"{800000 + i}.json").write_text(json.dumps(info))
        if i:
            logs.append(project / f"s{i}.jsonl")
            logs[-1].write_text(transcript)
    return logs


def compare(home, binary):
    os.environ["CLAUDE_FLOAT_HOME"] = str(home)
    os.environ["CODEX_HOME"] = str(home / ".codex")
    sys.path.insert(0, str(native.parent))
    import scanner

    def python_scan():
        start = time.perf_counter_ns()
        sessions = scanner.scan()
        elapsed = time.perf_counter_ns() - start
        counts = scanner.summary(sessions)
        return elapsed, len(sessions), counts["working"], counts["needs_approval"]

    for name, changed in [("busy", 0), ("unchanged", 0), ("one touched", 1), ("all touched", 4)]:
        logs = fixture(home, busy=name == "busy")
        samples = {"Python": [], "Swift": []}
        with subprocess.Popen([binary, home], cwd=native, text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as proc:
            def swift_scan():
                proc.stdin.write("\n")
                proc.stdin.flush()
                return tuple(map(int, proc.stdout.readline().split()))

            try:
                order = [("Python", python_scan), ("Swift", swift_scan)]
                for i in range(warmup + iterations):
                    for log in logs[:changed]:
                        os.utime(log, None)
                    order.reverse()
                    for label, scan in order:
                        elapsed, total, working, approvals = scan()
                        if (total, working, approvals) != (5, 4, 1):
                            raise RuntimeError((name, label, total, working, approvals))
                        if i >= warmup:
                            samples[label].append(elapsed / 1_000)
            finally:
                proc.stdin.close()
                proc.wait(timeout=10)
            if proc.returncode:
                raise RuntimeError(f"Swift exited with {proc.returncode}")
        for label, values in samples.items():
            p95 = sorted(values)[len(values) * 95 // 100 - 1]
            print(f"{name:12} {label:7} {len(values):4} {median(values):10.1f} {p95:10.1f}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aris-scans-") as directory:
        home = Path(directory)
        binary = home / "scan"
        subprocess.run(["xcrun", "swiftc", "-O", "-swift-version", "6", "-whole-module-optimization",
                        "Permission.swift", "Projects.swift", "Scanner.swift", "Summary.swift",
                        "benchmarks/Scan.swift", "-o", binary], cwd=native, check=True)
        print("case         scanner    n  median_us     p95_us")
        compare(home, binary)
