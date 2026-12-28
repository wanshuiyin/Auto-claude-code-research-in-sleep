"""Run: python3 test_codex.py. Temporary databases; no real sessions modified."""
import os
import json
import sqlite3
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import focus
import scanner


def main():
    now = int(time.time())
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        state = sqlite3.connect(home / "state_5.sqlite")
        history = sqlite3.connect(home / "thread_history_1.sqlite")
        try:
            state.execute("PRAGMA journal_mode=WAL")
            history.execute("PRAGMA journal_mode=WAL")
            state.execute("CREATE TABLE threads (id, name, title, cwd, updated_at, source, archived)")
            history.execute("CREATE TABLE thread_turns (thread_id, turn_id, status, started_at, completed_at, rollout_ordinal)")
            history.execute("CREATE TABLE thread_items (thread_id, turn_id, created_at_ms, started_at_ms, completed_at_ms)")
            cases = [("running", "inProgress", now, 0), ("quiet", "inProgress", now - 400, 0),
                     ("done", "completed", now - 40, 0), ("failed", "failed", now - 30, 0),
                     ("stopped", "interrupted", now - 20, 0), ("stale", "inProgress", now - 4000, 0),
                     ("archived", "inProgress", now, 1), ("unknown", "unexpected", now, 0)]
            for tid, status, timestamp, archived in cases:
                state.execute("INSERT INTO threads VALUES (?,?,?,?,?,?,?)", (tid, tid, "title", "/project", now, "vscode", archived))
                history.execute("INSERT INTO thread_turns VALUES (?,?,?,?,?,?)",
                                (tid, "turn", status, timestamp, None if status == "inProgress" else timestamp, 1))
            history.execute("INSERT INTO thread_turns VALUES (?,?,?,?,?,?)", ("done", "old", "inProgress", now - 500, None, 0))
            state.execute("UPDATE threads SET updated_at=? WHERE id='stale'", (now - 90000,))
            state.execute("INSERT INTO threads VALUES ('sub','sub','','',?,'subagent',0)", (now,))
            history.execute("INSERT INTO thread_items VALUES (?,?,?,?,?)", ("quiet", "turn", now * 1000, None, None))
            state.commit()
            history.commit()
            sessions_dir = home / ".claude" / "sessions"
            sessions_dir.mkdir(parents=True)
            (sessions_dir / "123.json").write_text(json.dumps({"pid": 123, "status": "waiting", "updatedAt": 1, "name": "Claude waiting"}))
            with patch.dict(os.environ, {"CODEX_HOME": folder}), patch.object(scanner, "SESSIONS_DIR", sessions_dir):
                logs = {p: p.read_bytes() for p in home.glob("*-wal")}
                rows = {s.name: s for s in scanner.scan() if s.source == "Codex"}
                assert len(logs) == 2
                assert logs == {p: p.read_bytes() for p in home.glob("*-wal")}
                assert rows["running"].triage == scanner.WORKING  # includes live WAL
                assert rows["quiet"].triage == scanner.WORKING  # fresh activity in long turn
                assert "sub" not in rows
                with patch.object(scanner.time, "time", return_value=now + 300):
                    assert next(s for s in scanner.scan() if s.name == "running").triage == scanner.UNKNOWN
                with patch.object(scanner.time, "time", return_value=now + 86401):
                    assert "done" not in {s.name for s in scanner.scan()}
                history.execute("DELETE FROM thread_items")
                history.commit()
                rows = {s.name: s for s in scanner.scan() if s.source == "Codex"}
                assert rows["quiet"].triage == scanner.UNKNOWN
                assert rows["done"].triage == scanner.IDLE_DONE  # newest turn wins
                assert rows["failed"].triage == scanner.NEEDS_ATTENTION
                assert scanner.display_label(rows["stopped"]) == "stopped"
                assert rows["stale"].triage == scanner.STALE_HIDDEN
                assert rows["unknown"].triage == scanner.UNKNOWN
                assert "archived" not in rows
                assert all(s.triage != scanner.NEEDS_APPROVAL for s in rows.values())
                assert scanner.scan()[0].source == "Claude"
                state.execute("UPDATE threads SET archived=1 WHERE id='running'")
                state.commit()
                assert "running" not in {s.name for s in scanner.scan()}
                newer = home / "thread_history_2.sqlite"
                newer.write_bytes(b"temporarily unavailable")
                assert any(s.name == "Codex status unavailable" for s in scanner.scan())
                newer.unlink()
                assert any(s.name == "done" for s in scanner.scan())
                # After a clean shutdown SQLite can create coordination files even in mode=ro.
                for db in (state, history):
                    db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                    db.close()
                before = {p: p.read_bytes() for p in home.glob("*.sqlite")}
                scanner._codex_rows.cache_clear()
                assert any(s.name == "done" and s.triage == scanner.IDLE_DONE for s in scanner.scan())
                assert before == {p: p.read_bytes() for p in home.glob("*.sqlite")}
                assert all(p.stat().st_size == 0 for p in home.glob("*-wal"))
                history = sqlite3.connect(home / "thread_history_1.sqlite")
                history.execute("DROP TABLE thread_turns")
                history.commit()
                rows = scanner.scan()
                assert any(s.source == "Codex" and s.triage == scanner.UNKNOWN for s in rows)
                assert any(s.source == "Claude" and s.triage == scanner.NEEDS_APPROVAL for s in rows)
            missing = home / "missing"
            with patch.dict(os.environ, {"CODEX_HOME": str(missing)}):
                assert scanner._scan_codex() == []
                assert not missing.exists()
            (home / "state_10.sqlite").touch()
            assert scanner._codex_store(home, "state").name == "state_10.sqlite"
            tail = home / "demo.jsonl"
            tail.write_text('{"type":"assistant","message":{"stop_reason":"end_turn"}}\n')
            assert scanner._status_for({}, tail, now)[0] == scanner.STALE_HIDDEN
            active = {"updatedAt": now * 1000}
            assert scanner._status_for(active, tail, now)[0] == scanner.IDLE_DONE
            with tail.open("a") as f:
                f.write('{"type":"queue-operation"}\n{"type":')
            assert scanner._status_for(active, tail, now)[0] == scanner.WORKING
        finally:
            state.close()
            history.close()
    with patch.object(focus.subprocess, "run") as run:
        assert not focus.focus_codex("invalid;open something")["ok"]
        run.assert_not_called()
        run.return_value.returncode = 0
        run.return_value.stderr = ""
        tid = "00000000-0000-4000-8000-000000000001"
        assert focus.focus_codex(tid)["ok"]
        assert run.call_args.args[0] == ["open", "codex://threads/" + tid]
    print("PASS: states, live and checkpointed WAL, activity, latest turn, archived, Claude coexistence, failures, safe navigation")


if __name__ == "__main__":
    main()
