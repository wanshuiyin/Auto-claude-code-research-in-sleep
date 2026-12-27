import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "tools/webrouter_search.py"
SKILLS = ROOT / "skills"
PAPER = "https://arxiv.org/pdf/1706.03762"


@pytest.fixture
def helper():
    spec = importlib.util.spec_from_file_location("webrouter_search", HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def sdk(monkeypatch):
    package = ModuleType("web_router")
    package.WebRouter = MagicMock()
    package.WebRouterError = type("WebRouterError", (Exception,), {})
    policy = ModuleType("web_router.routing.url_policy")
    policy.public_only = MagicMock(return_value=None)
    monkeypatch.setitem(sys.modules, "web_router", package)
    monkeypatch.setitem(sys.modules, "web_router.routing.url_policy", policy)
    return package, package.WebRouter.return_value.__enter__.return_value, policy.public_only


def test_search_ignores_environment_keys(helper, sdk, monkeypatch, capsys):
    package, router, _ = sdk
    monkeypatch.setenv("NIMBLE_API_KEY", "synthetic-test-key")
    router.search.return_value = SimpleNamespace(
        provider="keyless-test",
        results=[SimpleNamespace(title="Paper", url=PAPER, description="Abstract", published_date=None)],
    )
    assert helper.main(["search", "--max", "3", "--", "-some query"]) == 0
    package.WebRouter.assert_called_once_with(use_environment=False)
    router.search.assert_called_once_with("-some query", max_results=3, data_apis=False, timeout=30)
    assert json.loads(capsys.readouterr().out) == {
        "provider": "keyless-test",
        "results": [{"title": "Paper", "url": PAPER, "snippet": "Abstract", "published_date": None}],
    }


def test_fetch_requests_markdown_and_marks_truncated_text(helper, sdk, capsys):
    package, router, public_only = sdk
    router.extract.return_value = SimpleNamespace(
        provider="keyless-test",
        documents=[SimpleNamespace(url=PAPER, title="Paper", content="a" * 20_001)],
    )
    assert helper.main(["fetch", "--", PAPER]) == 0
    package.WebRouter.assert_called_once_with(use_environment=False)
    public_only.assert_called_once_with(PAPER)
    router.extract.assert_called_once_with([PAPER], format="markdown", data_apis=False, timeout=45)
    payload = json.loads(capsys.readouterr().out)
    assert payload["url"] == PAPER
    assert payload["truncated"] is True
    assert len(payload["content"]) == 20_000


def test_refused_url_is_never_passed_to_a_backend(helper, sdk, capsys):
    package, _, public_only = sdk
    public_only.return_value = "URL must be public"
    with pytest.raises(SystemExit) as error:
        helper.main(["fetch", "--", "http://localhost/"])
    assert error.value.code == 2
    assert "URL must be public" in capsys.readouterr().err
    package.WebRouter.assert_not_called()


def test_backend_error_is_reported(helper, sdk, capsys):
    package, router, _ = sdk
    router.search.side_effect = package.WebRouterError("upstream failed")
    assert helper.main(["search", "--", "query"]) == 1
    captured = capsys.readouterr()
    assert "WebRouter search failed" in captured.err
    assert not captured.out


@pytest.mark.parametrize("mirror", [False, True])
@pytest.mark.parametrize("layout", ["manifest", "pointer", "project_link", "repository"])
@pytest.mark.parametrize("name,filename,variable,heading", [
    ("webrouter-search", "webrouter_search.py", "WEBROUTER_FETCHER", "### Step 2: Locate Script"),
    ("contextdev-scholar", "contextdev_scholar.py", "SCHOLAR_FETCHER", "## Locate the helper"),
])
def test_skill_resolves_helper(tmp_path, mirror, layout, name, filename, variable, heading):
    skills_root = SKILLS / "skills-codex" if mirror else SKILLS
    skill = (skills_root / name / "SKILL.md").read_text()
    resolver = re.search(r"```bash\n(.*?)```", skill.split(heading, 1)[1], re.S)[1]

    project = tmp_path / "project"
    settings = project / ".aris"
    settings.mkdir(parents=True)
    fixture_home = tmp_path / "home"
    (fixture_home / ".aris").mkdir(parents=True)
    repository = project if layout == "repository" else tmp_path / "rep o"
    (repository / "tools").mkdir(parents=True)
    helper_path = repository / "tools" / filename
    helper_path.touch()

    if layout == "manifest":
        manifest = "installed-skills-codex.txt" if mirror else "installed-skills.txt"
        (settings / manifest).write_text(f"repo_root\t{repository}\n")
    elif layout == "pointer":
        (fixture_home / ".aris/repo").write_text(f"{repository}\n")
    elif layout == "project_link":
        (settings / "tools").symlink_to(repository / "tools")

    result = subprocess.run(
        ["bash", "-eu", "-c", resolver + f'\ntest "${variable}" -ef "$1"', "bash", str(helper_path)],
        cwd=project,
        env={"HOME": str(fixture_home), "PATH": "/usr/bin:/bin"},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
