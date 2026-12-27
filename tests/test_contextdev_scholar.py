import importlib.util
import json
from pathlib import Path
from unittest.mock import Mock

import pytest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("contextdev_scholar", ROOT / "tools/contextdev_scholar.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


@pytest.fixture
def connection(monkeypatch):
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "fixture-key")
    factory = Mock()
    monkeypatch.setattr(helper.http.client, "HTTPSConnection", factory)
    factory.return_value.getresponse.return_value.status = 200
    return factory


def test_scholar_uses_source_not_mentions(connection, capsys):
    paper = {"type": "paper", "relation": "self", "id": "arxiv:1706.03762", "title": "Attention Is All You Need",
             "url": "https://arxiv.org/abs/1706.03762", "published_at": "2017-06-12T00:00:00.000Z",
             "snippet": "We propose a new simple network architecture",
             "full_text_url": "https://arxiv.org/pdf/1706.03762"}
    data = {"results": [{"entities": [dict(paper, relation="mention", id="other"), paper]}],
            "key_metadata": {"credits_remaining": 100}}
    session = connection.return_value
    session.getresponse.return_value.read.return_value = json.dumps(data).encode()
    assert helper.main(["--since", "2017-01-01", "--", "attention"]) == 0
    connection.assert_called_once_with("api.context.dev", timeout=30)
    session.request.assert_called_once()
    args, kwargs = session.request.call_args
    assert args == ("POST", "/v1/search")
    assert kwargs["headers"]["Authorization"] == "Bearer fixture-key"
    assert json.loads(kwargs["body"]) == {
        "query": "attention", "index": {"id": "scholar", "date": {"from": "2017-01-01"}}, "limit": 5,
    }
    assert json.loads(capsys.readouterr().out) == [{k: v for k, v in paper.items() if k not in ("type", "relation")}]
    session.close.assert_called_once()


@pytest.mark.parametrize("argv", [["--help"], [" "], ["a" * 501], ["--since", "2026-02-31", "test"], ["test"]])
def test_local_checks_only(argv, connection, monkeypatch):
    monkeypatch.delenv("CONTEXT_DEV_API_KEY")
    with pytest.raises(SystemExit) as exc:
        helper.main(argv)
    assert exc.value.code == (0 if argv == ["--help"] else 2)
    connection.assert_not_called()


@pytest.mark.parametrize("status", [307, 401, 429, 500])
def test_no_retry_redirect_or_error_body(status, connection, capsys):
    session = connection.return_value
    response = session.getresponse.return_value
    response.status = status
    assert helper.main(["test"]) == 1
    response.read.assert_not_called()
    session.request.assert_called_once()
    session.close.assert_called_once()
    assert str(status) in capsys.readouterr().err


@pytest.mark.parametrize("body", [b"bad json", b"{}", b'{"results":[{"entities":null}]}', TimeoutError("fixture-key")])
def test_safe_failures(body, connection, capsys):
    session = connection.return_value
    session.getresponse.return_value.read.side_effect = [body]
    assert helper.main(["test"]) == 1
    captured = capsys.readouterr()
    assert not captured.out and "fixture-key" not in captured.err
    session.request.assert_called_once()
    session.close.assert_called_once()


def test_empty_page(connection, capsys):
    connection.return_value.getresponse.return_value.read.return_value = b'{"results":[]}'
    assert helper.main(["test"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_optional_paper_fields_and_mentions():
    paper = {"type": "paper", "relation": "self", "id": "paper:1", "title": "Source"}
    result = {"url": "https://example.org", "description": "Passage", "entities": [paper]}
    match, = helper.papers({"results": [result]})
    assert match["url"] == result["url"] and match["snippet"] == "Passage"
    paper["relation"] = "mention"
    assert list(helper.papers({"results": [result]})) == []
