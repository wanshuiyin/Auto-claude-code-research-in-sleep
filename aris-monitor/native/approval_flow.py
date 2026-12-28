"""Check the signed macOS app against a real, isolated Codex binary and a local fixture.
Only the controller can respond to approvals, and it always declines or interrupts.
Usage after ./build.sh: ./test.sh --approvals /absolute/path/to/codex
"""

import json
import os
import queue
import select
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import unix_connect

from permission_hook import install

here = Path(__file__).resolve().parent
watcher = here / "build" / "live-status-tests"


def expect(process, text):
    if process is None:
        return
    assert select.select([process.stdout], [], [], 4)[0], f"missing {text}"
    line = process.stdout.readline().decode().strip()
    assert line == text, (line, text)


class Model(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_error(404)

    def do_POST(self):
        assert self.path == "/v1/responses"
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.server.turn += 1
        num = self.server.turn
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def emit(event, **fields):
            self.wfile.write(
                (
                    "event: "
                    + event
                    + "\ndata: "
                    + json.dumps(dict(type=event, **fields))
                    + "\n\n"
                ).encode()
            )
            self.wfile.flush()

        rid = f"resp_{num}"
        emit(
            "response.created",
            response=dict(id=rid, object="response", status="in_progress", output=[]),
        )
        if num == 1:
            item = dict(
                type="function_call",
                id="fc_demo",
                name="exec_command",
                call_id="call_demo",
                arguments=json.dumps(
                    dict(
                        cmd="printf 'aris-test\\n'",
                        sandbox_permissions="require_escalated",
                        justification="Allow the test to print its test string?",
                    )
                ),
            )
            if self.server.prompt:
                item["name"] = "request_user_input"
                item["arguments"] = json.dumps(
                    {
                        "questions": [
                            {
                                "header": "Fixture",
                                "id": "choice",
                                "question": "Which color?",
                                "options": [
                                    {"label": "Blue", "description": "Blue."},
                                    {"label": "Green", "description": "Green."},
                                ],
                            }
                        ]
                    }
                )
        else:
            self.server.resumed.set()
            self.server.finish.wait(6)
            item = dict(
                type="message",
                id="msg_demo",
                role="assistant",
                content=[dict(type="output_text", text="Done.", annotations=[])],
            )
        emit("response.output_item.added", output_index=0, item=item)
        emit("response.output_item.done", output_index=0, item=item)
        emit(
            "response.completed",
            response=dict(
                id=rid,
                object="response",
                status="completed",
                output=[item],
                usage=dict(input_tokens=6, output_tokens=6, total_tokens=12),
            ),
        )


def eventually(check, seconds=6):
    stop = time.monotonic() + seconds
    while time.monotonic() < stop:
        if check():
            return
        time.sleep(0.055)
    raise AssertionError("timed out waiting for fixture state")


@contextmanager
def process(env, cwd, address=None):
    cmd = [codex, "app-server"] + (["--listen", "unix://"] if address else ["--stdio"])
    with subprocess.Popen(
        cmd,
        env=env,
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as p:
        sock = None
        try:
            if address:
                eventually(address.is_socket)
                sock = unix_connect(
                    path=str(address.resolve()),
                    uri="ws://localhost/",
                    compression=None,
                    open_timeout=3,
                    close_timeout=1,
                )
            msgs = queue.Queue()

            def reader():
                try:
                    for line in sock if sock else p.stdout:
                        msgs.put(json.loads(line))
                except ConnectionClosed:
                    pass
                finally:
                    msgs.put(None)

            threading.Thread(target=reader, daemon=True).start()

            def send(**msg):
                if sock:
                    sock.send(json.dumps(msg))
                else:
                    p.stdin.write(json.dumps(msg) + "\n")
                    p.stdin.flush()

            def wait(test):
                deadline = time.monotonic() + 12
                while True:
                    msg = msgs.get(timeout=max(0.01, deadline - time.monotonic()))
                    assert msg and "error" not in msg, (p.poll(), msg)
                    if test(msg):
                        return msg

            def rpc(name, i, **params):
                send(method=name, id=i, params=params)
                return wait(lambda msg: "result" in msg and msg.get("id") == i)[
                    "result"
                ]

            rpc(
                "initialize",
                1,
                clientInfo=dict(name="aris_fixture", version="1.0"),
                capabilities=dict(experimentalApi=True),
            )
            send(method="initialized", params={})
            yield rpc, send, wait
        finally:
            if sock:
                sock.close()
            p.stdin.close()
            if address and p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=3)


def run(shared, enable_hook, interrupt=False, prompt=False):
    with (
        tempfile.TemporaryDirectory(prefix="aris-flow-", dir="/tmp") as td,
        ThreadingHTTPServer(("127.0.0.1", 0), Model) as fixture,
    ):
        root = Path(td).resolve()
        cwd = root / "project"
        config = root / ".codex"
        for folder in [config, cwd, root / "tmp"]:
            folder.mkdir(mode=0o700)
        fixture.turn = 0
        fixture.prompt = prompt
        fixture.finish = threading.Event()
        fixture.resumed = threading.Event()
        threading.Thread(target=fixture.serve_forever, daemon=True).start()
        env = dict(
            HOME=str(root),
            CODEX_HOME=str(config),
            CLAUDE_FLOAT_HOME=str(root),
            TMPDIR=str(root / "tmp"),
            LANG="en_US.UTF-8",
            PATH="/usr/bin:/bin:/usr/sbin:/sbin",
            USER=os.environ.get("USER", ""),
        )
        cfg = config / "config.toml"
        cfg.write_text(f"""model_provider = "fixture"
model = "gpt-5.4"
approval_policy = "on-request"
approvals_reviewer = "user"
sandbox_mode = "read-only"
check_for_update_on_startup = false
[features]
hooks = true
[model_providers.fixture]
name = "Loopback"
base_url = "http://127.0.0.1:{fixture.server_port}/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
[analytics]
enabled = false
""")
        if enable_hook:
            cmd = shlex.quote(str(hook))
            original = cfg.read_bytes()
            install(cfg, hook)
            assert cfg.read_bytes().startswith(original)
            install(cfg, hook)
            # Only the single, known test binary in an empty, disposable home.
            with process(env, cwd) as (rpc, _, _):
                info = rpc("hooks/list", 2, cwds=[str(cwd)])["data"][0]
                assert not info["warnings"] and not info["errors"], info
                (record,) = info["hooks"]
                assert (
                    record["command"] == cmd
                    and record["eventName"] == "permissionRequest"
                )
                assert record["async"] and record["trustStatus"] == "untrusted"
                assert (
                    record["timeoutSec"] == 3
                    and record["statusMessage"] == "ARIS Monitor"
                )
                assert record["key"] == str(cfg) + ":permission_request:0:0"
            with cfg.open("a") as f:
                f.write(
                    f"\n[hooks.state.{json.dumps(record['key'])}]\ntrusted_hash = {json.dumps(record['currentHash'])}\n"
                )
        address = (
            config / "app-server-control" / "app-server-control.sock"
            if shared
            else None
        )
        label = (
            ("unix" if shared else "stdio")
            + ("+hook" if enable_hook else "")
            + ("+interrupt" if interrupt else "")
            + ("+input" if prompt else "")
        )

        def check(approval=0, request=0, reply=0, *, active=0, initial=False):
            raw = subprocess.check_output(
                [monitor, "--approval-check"], cwd=cwd, env=env, timeout=5, text=True
            ).strip()
            print(label, raw, flush=True)
            assert (
                raw
                == f"live={int(shared)} approvals={approval} requests={request} input={reply}"
            ), raw
            groups = subprocess.check_output(
                [monitor, "--projects"], cwd=cwd, env=env, timeout=5, text=True
            ).strip().splitlines()
            waiting = approval + request + reply
            # A fresh home may have no history store until the first turn starts.
            unavailable = int(initial and not list(config.glob("thread_history_*.sqlite")))
            assert groups[0] == (
                f"projects={active} active={active} working={active - waiting} "
                f"waiting={waiting} unavailable={unavailable}"
            ), groups
            assert len(groups) == 1 + active, groups
            if active:
                assert groups[1].startswith("project    Codex 1    Claude 0"), groups

        listener = None
        try:
            with process(env, cwd, address) as (rpc, send, wait):
                if enable_hook:
                    assert (
                        rpc("hooks/list", 15, cwds=[str(cwd)])["data"][0]["hooks"][0][
                            "trustStatus"
                        ]
                        == "trusted"
                    )
                check(initial=True)
                if shared:
                    listener = subprocess.Popen(
                        [watcher], cwd=cwd, env=env, stdout=subprocess.PIPE, bufsize=0
                    )
                    expect(listener, "connected")
                r = rpc(
                    "thread/start",
                    2,
                    modelProvider="fixture",
                    model="gpt-5.4",
                    approvalPolicy="on-request",
                    approvalsReviewer="user",
                    cwd=str(cwd),
                    sandbox="read-only",
                )
                assert r["thread"]["historyMode"] == "paginated"
                tid = r["thread"]["id"]
                turn = rpc(
                    "turn/start",
                    3,
                    threadId=tid,
                    input=[dict(type="text", text="Fixture.", text_elements=[])],
                    **(
                        dict(
                            collaborationMode=dict(
                                mode="plan", settings=dict(model="gpt-5.4")
                            )
                        )
                        if prompt
                        else {}
                    ),
                )["turn"]["id"]
                req = wait(
                    lambda msg: (
                        msg.get("method")
                        == (
                            "item/tool/requestUserInput"
                            if prompt
                            else "item/commandExecution/requestApproval"
                        )
                    )
                )
                assert (
                    req["params"]["threadId"] == tid and req["params"]["turnId"] == turn
                )
                expect(listener, "active")
                expect(listener, "input" if prompt else "waiting")
                status = rpc("thread/read", 4, threadId=tid, includeTurns=False)[
                    "thread"
                ]["status"]
                assert status == dict(
                    type="active",
                    activeFlags=[
                        "waitingOnUserInput" if prompt else "waitingOnApproval"
                    ],
                )
                if enable_hook and not prompt:
                    marker = config / "aris-monitor-signals" / tid
                    eventually(marker.is_file)
                    assert (
                        marker.read_text() == turn
                        and marker.stat().st_mode & 0o077 == 0
                    )
                if prompt:
                    check(reply=int(shared), active=1)
                    assert not (config / "aris-monitor-signals" / tid).exists()
                else:
                    check(int(shared), int(enable_hook and not shared), active=1)
                if interrupt:
                    send(
                        id=5,
                        method="turn/interrupt",
                        params=dict(threadId=tid, turnId=turn),
                    )
                else:
                    result = (
                        {"answers": {"choice": {"answers": ["Blue"]}}}
                        if prompt
                        else dict(decision="decline")
                    )
                    send(id=req["id"], result=result)
                    assert fixture.resumed.wait(5)
                    expect(listener, "active")
                    check(active=1)
                    fixture.finish.set()
                end = wait(lambda msg: msg.get("method") == "turn/completed")
                assert end["params"]["turn"]["status"] == (
                    "interrupted" if interrupt else "completed"
                )
                expect(listener, "idle")
                check()
                assert fixture.turn == (1 if interrupt else 2)
            if listener:
                expect(listener, "disconnected")
                assert listener.wait(timeout=3) == 0
            if enable_hook:
                install(cfg, hook, remove=True)
                assert (
                    cfg.read_bytes().startswith(original)
                    and b"ARISPermission" not in cfg.read_bytes()
                )
        finally:
            if listener and listener.poll() is None:
                listener.terminate()
                listener.wait(timeout=3)
            fixture.finish.set()
            fixture.shutdown()
        print("PASS", label)


if __name__ == "__main__":
    codex = Path(sys.argv[1]).resolve(strict=True)
    app = Path(sys.argv[2]).resolve(strict=True) / "Contents"
    monitor = app / "MacOS" / "ARISMonitor"
    hook = app / "Helpers" / "ARISPermission"
    assert monitor.is_file() and hook.is_file() and watcher.is_file()
    run(True, True, prompt=True)
    run(False, True)
    run(True, False)
    run(True, True)
    run(False, True, True)
    run(False, False)
