"""Deterministic interleavings for the production Feishu reply store."""

import importlib.util
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def bridge():
    path = Path(__file__).resolve().parents[1] / "mcp-servers" / "feishu-bridge" / "server.py"
    spec = importlib.util.spec_from_file_location("feishu_reply_bridge", path)
    module = importlib.util.module_from_spec(spec)
    sdk = {"lark_oapi": MagicMock(), "lark_oapi.api.im.v1": MagicMock()}
    env = {"FEISHU_APP_ID": "test", "FEISHU_APP_SECRET": "test", "FEISHU_USER_ID": "test"}
    with patch.dict(sys.modules, sdk), patch.dict(os.environ, env):
        spec.loader.exec_module(module)
    response = module.client.im.v1.message.create.return_value
    response.success.return_value = True
    response.data.message_id = "m"
    module.send_card("test", "Question", "Ready?")
    return module


def test_reply_received_between_wait_timeout_and_cleanup_is_delivered(bridge):
    event = bridge.reply_events["m"]
    wait = event.wait

    def receive_after_timeout(timeout):
        signalled = wait(timeout)
        assert not signalled
        bridge.receive_reply("m", "yes")
        return signalled

    with patch.object(event, "wait", receive_after_timeout):
        assert bridge.poll_reply("m", timeout=0) == {"reply": "yes"}
    assert bridge.poll_reply("m", timeout=0) == {"error": "unknown message_id"}


@pytest.mark.parametrize("reply_before_short_poll", [False, True])
def test_overlapping_polls_consume_one_reply(bridge, reply_before_short_poll):
    event = bridge.reply_events["m"]
    wait = event.wait
    started, resume = Event(), Event()

    def hold_long_poll(timeout):
        if timeout:
            started.set()
            assert resume.wait(5)
        return wait(0)

    with patch.object(event, "wait", hold_long_poll), ThreadPoolExecutor(1) as pool:
        pending = pool.submit(bridge.poll_reply, "m", 30)
        try:
            assert started.wait(5)
            if reply_before_short_poll:
                bridge.receive_reply("m", "continue")
            short_result = bridge.poll_reply("m", timeout=0)
            if not reply_before_short_poll:
                bridge.receive_reply("m", "continue")
        finally:
            resume.set()
        long_result = pending.result(timeout=5)
    winner, other = (short_result, long_result) if reply_before_short_poll else (long_result, short_result)
    assert winner == {"reply": "continue"}
    assert other == {"timeout": True}
    assert not bridge.reply_events and not bridge.reply_store


def test_expired_message_cannot_be_revived(bridge):
    assert bridge.poll_reply("m", timeout=0) == {"timeout": True}
    bridge.receive_reply("m", "late")
    assert bridge.poll_reply("m", timeout=0) == {"error": "unknown message_id"}
    assert not bridge.reply_events and not bridge.reply_store


def test_interrupted_wait_does_not_leak_a_poller(bridge):
    interrupted = patch.object(bridge.reply_events["m"], "wait", side_effect=OverflowError)
    with interrupted, pytest.raises(OverflowError):
        bridge.poll_reply("m")
    assert bridge.poll_reply("m", timeout=0) == {"timeout": True}
    assert not bridge.reply_events and not bridge.reply_store
