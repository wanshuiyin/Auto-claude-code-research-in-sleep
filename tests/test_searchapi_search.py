import importlib.util
import io
import json
import re
import subprocess
import urllib.error
import urllib.parse
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "tools/searchapi_search.py"
SKILLS = ROOT / "skills"
KEY = "synthetic-test-key"
GOTO = "https://www.google.com/goto?url=CAES"


@pytest.fixture
def helper():
    spec = importlib.util.spec_from_file_location("searchapi_search", HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def api(helper, monkeypatch):
    """Replace urlopen with queued answers and record every request."""
    monkeypatch.setenv("SEARCHAPI_API_KEY", KEY)
    calls, answers = [], []

    def urlopen(request, timeout):
        calls.append(request)
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Response(json.dumps(answer).encode())

    monkeypatch.setattr(helper.urllib.request, "urlopen", urlopen)
    return calls, answers


def params(request):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(request.full_url).query))


def row(n, *, redirect=False, domain=None):
    result = {"title": f"Result {n}", "snippet": f"Snippet {n}", "link": f"https://site{n}.org/page"}
    if redirect:
        result.update(link=f"{GOTO}{n}", link_token=f"token-{n}")
    if domain:
        result["domain"] = domain
    return result


def test_search_sends_bearer_key_and_maps_results(helper, api, capsys):
    calls, answers = api
    answers.append({"search_metadata": {"status": "Success"}, "organic_results": [row(1), row(2), row(3)]})
    assert helper.main(["search", "--max", "2", "--no-resolve", "--", "-some query"]) == 0
    request = calls[0]
    assert request.get_header("Authorization") == f"Bearer {KEY}"
    assert KEY not in request.full_url
    assert params(request) == {"engine": "google", "q": "-some query"}
    assert json.loads(capsys.readouterr().out) == {
        "engine": "google",
        "query": "-some query",
        "page": 1,
        "results": [
            {"title": "Result 1", "url": "https://site1.org/page", "domain": "site1.org", "snippet": "Snippet 1"},
            {"title": "Result 2", "url": "https://site2.org/page", "domain": "site2.org", "snippet": "Snippet 2"},
        ],
    }


def test_page_and_time_window_are_passed(helper, api):
    calls, answers = api
    answers.append({"organic_results": []})
    assert helper.main(["search", "--page", "2", "--time", "week", "--", "query"]) == 0
    assert params(calls[0]) == {"engine": "google", "q": "query", "page": "2", "time_period": "last_week"}
    assert "num" not in params(calls[0])


def test_redirects_are_resolved_in_one_batch(helper, api, capsys):
    calls, answers = api
    answers.append({"organic_results": [row(1), row(2, redirect=True, domain="lab.org"), row(3, redirect=True)]})
    answers.append({"results": [
        {"id": "1", "link": "https://lab.org/blog/post"},
        {"id": "2", "link_token": "token-3", "error": "no destination"},
    ]})
    assert helper.main(["search", "--", "query"]) == 0
    assert len(calls) == 2
    assert params(calls[1]) == {"engine": "google_resolve"}
    assert json.loads(calls[1].data) == {"results": [
        {"link_token": "token-2", "id": "1"},
        {"link_token": "token-3", "id": "2"},
    ]}
    results = json.loads(capsys.readouterr().out)["results"]
    assert results[1] == {"title": "Result 2", "url": "https://lab.org/blog/post", "domain": "lab.org", "snippet": "Snippet 2"}
    assert results[2]["url"] == f"{GOTO}3"
    assert results[2]["url_is_redirect"] is True
    assert "link_token" not in results[2]


def test_links_that_are_not_ready_are_sent_again(helper, api, monkeypatch, capsys):
    calls, answers = api
    waits = []
    monkeypatch.setattr(helper.clock, "sleep", waits.append)
    answers.append({"organic_results": [row(1, redirect=True), row(2, redirect=True)]})
    answers.append({"retry_after": 7, "results": [
        {"id": "0", "link": "https://lab.org/one"},
        {"id": "1", "link_token": "token-2"},
    ]})
    answers.append({"results": [{"id": "1", "link": "https://lab.org/two"}]})
    assert helper.main(["search", "--", "query"]) == 0
    assert json.loads(calls[2].data) == {"results": [{"link_token": "token-2", "id": "1"}]}
    assert waits == [7]
    results = json.loads(capsys.readouterr().out)["results"]
    assert [r["url"] for r in results] == ["https://lab.org/one", "https://lab.org/two"]


@pytest.mark.parametrize("retry_after, resolve_calls", [(0, 2), (600, 1)])
def test_resending_stops_without_progress_or_past_the_budget(helper, api, monkeypatch, capsys, retry_after, resolve_calls):
    calls, answers = api
    monkeypatch.setattr(helper.clock, "sleep", lambda _: None)
    answers.append({"organic_results": [row(1, redirect=True)]})
    answers.extend({"retry_after": retry_after, "results": [{"id": "0", "link_token": "token-1"}]} for _ in range(3))
    assert helper.main(["search", "--", "query"]) == 0
    assert len(calls) == 1 + resolve_calls
    assert json.loads(capsys.readouterr().out)["results"][0]["url_is_redirect"] is True


def test_resolution_failure_keeps_the_redirects(helper, api, capsys):
    _, answers = api
    answers.append({"organic_results": [row(1, redirect=True, domain="lab.org")]})
    answers.append(urllib.error.HTTPError("u", 500, "error", {}, io.BytesIO(b"{}")))
    assert helper.main(["search", "--", "query"]) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)["results"][0]
    assert result["url"] == f"{GOTO}1"
    assert result["domain"] == "lab.org"
    assert result["url_is_redirect"] is True
    assert "Link resolution skipped" in captured.err


def test_site_filter_uses_domain_and_drops_redirects_without_one(helper, api, capsys):
    calls, answers = api
    answers.append({"organic_results": [
        row(1, redirect=True, domain="arxiv.org"),
        row(2, redirect=True),
        {"title": "Other", "snippet": "", "link": "https://example.com/x"},
        {"title": "Subdomain", "snippet": "", "link": "https://export.arxiv.org/abs/1"},
    ]})
    assert helper.main(["search", "--site", "https://www.arxiv.org/", "--no-resolve", "--", "query"]) == 0
    assert params(calls[0])["q"] == "site:arxiv.org query"
    results = json.loads(capsys.readouterr().out)["results"]
    assert [r["domain"] for r in results] == ["arxiv.org", "export.arxiv.org"]


@pytest.mark.parametrize("body", [
    {"error": "Google didn't return any results."},
    {"search_metadata": {"status": "Success"}},
])
def test_zero_results_is_an_empty_list(helper, api, capsys, body):
    _, answers = api
    answers.append(body)
    assert helper.main(["search", "--", "query"]) == 0
    assert json.loads(capsys.readouterr().out)["results"] == []


def test_other_error_on_200_is_a_failure(helper, api, capsys):
    _, answers = api
    answers.append({"error": "Unsupported parameter value."})
    assert helper.main(["search", "--", "query"]) == 1
    captured = capsys.readouterr()
    assert "Unsupported parameter value." in captured.err
    assert not captured.out


def test_invalid_key_is_reported_without_echoing_it(helper, api, capsys):
    _, answers = api
    answers.append(urllib.error.HTTPError("u", 401, "Unauthorized", {}, io.BytesIO(b'{"error":"Invalid API key."}')))
    assert helper.main(["search", "--", "query"]) == 1
    captured = capsys.readouterr()
    assert "Invalid SEARCHAPI_API_KEY" in captured.err
    assert KEY not in captured.err + captured.out


def test_missing_key_never_calls_the_api(helper, api, monkeypatch, capsys):
    calls, _ = api
    monkeypatch.delenv("SEARCHAPI_API_KEY")
    assert helper.main(["search", "--", "query"]) == 1
    assert "Set SEARCHAPI_API_KEY" in capsys.readouterr().err
    assert not calls


@pytest.mark.parametrize("argv", [["--max", "11"], ["--page", "0"], ["--site", "not a domain"]])
def test_invalid_arguments_are_rejected(helper, api, argv):
    calls, _ = api
    with pytest.raises(SystemExit) as error:
        helper.main(["search", *argv, "--", "query"])
    assert error.value.code == 2
    assert not calls


@pytest.mark.parametrize("mirror", [False, True])
@pytest.mark.parametrize("layout", ["manifest", "pointer", "project_link", "repository"])
def test_skill_resolves_helper(tmp_path, mirror, layout):
    skills_root = SKILLS / "skills-codex" if mirror else SKILLS
    skill = (skills_root / "searchapi-search/SKILL.md").read_text()
    resolver = re.search(r"```bash\n(.*?)```", skill.split("### Step 2: Locate Script", 1)[1], re.S)[1]

    project = tmp_path / "project"
    settings = project / ".aris"
    settings.mkdir(parents=True)
    fixture_home = tmp_path / "home"
    (fixture_home / ".aris").mkdir(parents=True)
    repository = project if layout == "repository" else tmp_path / "rep o"
    (repository / "tools").mkdir(parents=True)
    helper_path = repository / "tools/searchapi_search.py"
    helper_path.touch()

    if layout == "manifest":
        manifest = "installed-skills-codex.txt" if mirror else "installed-skills.txt"
        (settings / manifest).write_text(f"repo_root\t{repository}\n")
    elif layout == "pointer":
        (fixture_home / ".aris/repo").write_text(f"{repository}\n")
    elif layout == "project_link":
        (settings / "tools").symlink_to(repository / "tools")

    result = subprocess.run(
        ["bash", "-eu", "-c", resolver + '\ntest "$SEARCHAPI_FETCHER" -ef "$1"', "bash", str(helper_path)],
        cwd=project,
        env={"HOME": str(fixture_home), "PATH": "/usr/bin:/bin"},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
