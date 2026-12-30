from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = REPO_ROOT / "tools" / "install_aris_codex.sh"
UPDATE_SCRIPT = REPO_ROOT / "tools" / "smart_update_codex.sh"


def run(
    cmd: list[str], *, cwd: Path | None = None, check: bool = True, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd or REPO_ROOT,
        text=True,
        capture_output=True,
        check=check,
        env=env,
    )


def make_skill(path: Path, body: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "SKILL.md").write_text(body)


def make_minimal_aris_repo(root: Path) -> Path:
    repo = root / "aris"
    make_skill(repo / "skills" / "skills-codex" / "alpha", "# alpha\n")
    make_skill(repo / "skills" / "skills-codex" / "beta", "# beta-base\n")
    (repo / "skills" / "skills-codex" / "shared-references").mkdir(parents=True, exist_ok=True)
    (repo / "skills" / "skills-codex" / "shared-references" / "reviewer-routing.md").write_text("base\n")
    make_skill(repo / "skills" / "skills-codex-claude-review" / "beta", "# beta-claude-overlay\n")
    make_skill(repo / "skills" / "skills-codex-gemini-review" / "beta", "# beta-gemini-overlay\n")
    return repo


def test_install_aris_codex_dry_run_has_no_project_writes(tmp_path: Path) -> None:
    repo = make_minimal_aris_repo(tmp_path)
    project = tmp_path / "project"
    project.mkdir()

    dry_run = run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(repo),
            "--dry-run",
        ]
    )

    assert "(dry-run) no changes made" in dry_run.stdout
    assert not (project / ".aris").exists()
    assert not (project / ".agents").exists()
    assert not (project / "AGENTS.md").exists()


def test_install_aris_codex_avoids_bash4_associative_arrays() -> None:
    text = INSTALL_SCRIPT.read_text()
    assert "declare -A" not in text


@pytest.mark.parametrize("quiet", [False, True])
def test_install_aris_codex_warns_on_windows_copy_fallback(tmp_path: Path, quiet: bool) -> None:
    repo = make_minimal_aris_repo(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "uname").write_text('#!/bin/sh\nprintf "MINGW64_NT-10.0\\n"\n')
    # Simulate Git Bash's copy fallback; this is not a native Windows test.
    (shim / "ln").write_text(
        f"#!{sys.executable}\n"
        "import shutil, sys\n"
        "assert len(sys.argv) == 4 and sys.argv[1] == '-s'\n"
        "shutil.copytree(sys.argv[2], sys.argv[3])\n"
    )
    for command in shim.iterdir():
        command.chmod(0o755)
    command = [
        "bash", str(INSTALL_SCRIPT), str(project), "--aris-repo", str(repo), "--all", "--no-doc"
    ]
    if quiet:
        command.append("--quiet")
    result = subprocess.run(
        command, input="y\n", text=True, capture_output=True, check=True,
        env={**os.environ, "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}"},
    )

    installed = project / ".agents" / "skills" / "alpha"
    assert installed.is_dir() and not installed.is_symlink()
    assert result.stderr.count("Windows bash copied") == 1
    assert "do not track upstream changes" in result.stderr
    assert "reconcile will report conflicts" in result.stderr
    assert "uninstall will leave them in place" in result.stderr
    assert "Codex install complete" not in result.stdout


def test_goal_pulse_managed_doc_preserves_user_text_and_no_doc(tmp_path: Path) -> None:
    repo = make_minimal_aris_repo(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    agents = project / "AGENTS.md"
    user_text = "# My project\nKeep my instructions.\n"
    agents.write_text(user_text)
    command = ["bash", str(INSTALL_SCRIPT), str(project), "--aris-repo", str(repo), "--quiet"]

    run(command + ["--no-doc"])
    assert agents.read_text() == user_text
    run(command + ["--reconcile"])
    generated = agents.read_text()
    assert generated.startswith(user_text)
    assert "by default, without another confirmation" in generated
    assert "HERO-Anti-OverDefense/tree/main/skills/goal-pulse" in generated
    assert "`${CODEX_HOME:-~/.codex}/skills/goal-pulse/SKILL.md`" in generated
    run(command + ["--reconcile", "--no-doc"])
    assert agents.read_text() == generated
    assert sorted(path.name for path in (project / ".agents" / "skills").iterdir()) == [
        "alpha", "beta", "shared-references"
    ]


def test_install_aris_codex_reconcile_and_uninstall(tmp_path: Path) -> None:
    repo = make_minimal_aris_repo(tmp_path)
    project = tmp_path / "project"
    project.mkdir()

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(repo),
            "--quiet",
        ]
    )

    manifest = project / ".aris" / "installed-skills-codex.txt"
    assert manifest.exists()
    assert (project / "AGENTS.md").exists()
    agents_text = (project / "AGENTS.md").read_text()
    assert "ARIS Codex Skill Scope" in agents_text
    assert f"ARIS repo root: `{repo}`" in agents_text
    assert "repo_root" in agents_text
    assert '$1=="repo_root"{print $2; exit}' in agents_text
    assert "$1==repo_root" not in agents_text
    assert (project / ".agents" / "skills" / "alpha").is_symlink()
    assert (project / ".agents" / "skills" / "beta").resolve() == (repo / "skills" / "skills-codex" / "beta")
    assert (project / ".agents" / "skills" / "shared-references").resolve() == (
        repo / "skills" / "skills-codex" / "shared-references"
    )

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(repo),
            "--reconcile",
            "--with-claude-review-overlay",
            "--quiet",
        ]
    )
    assert (project / ".agents" / "skills" / "beta").resolve() == (
        repo / "skills" / "skills-codex-claude-review" / "beta"
    )

    (repo / "skills" / "skills-codex" / "alpha").rename(repo / "skills" / "skills-codex" / "alpha-removed")
    make_skill(repo / "skills" / "skills-codex" / "gamma", "# gamma\n")
    # #366 selective install: a plain --quiet reconcile no longer silently adopts
    # new upstream skills (that would defeat the point of the new-skill
    # confirmation gate) -- it must be requested explicitly via --add-new.
    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(repo),
            "--reconcile",
            "--with-claude-review-overlay",
            "--add-new",
            "--quiet",
        ]
    )
    assert not (project / ".agents" / "skills" / "alpha").exists()
    assert (project / ".agents" / "skills" / "gamma").is_symlink()

    (project / ".agents" / "skills" / "local-only").mkdir(parents=True)
    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(repo),
            "--uninstall",
            "--quiet",
        ]
    )
    assert (project / ".agents" / "skills" / "local-only").exists()
    assert not (project / ".agents" / "skills" / "beta").exists()
    assert (project / ".aris" / "installed-skills-codex.txt.prev").exists()
    assert "ARIS Codex Skill Scope" not in (project / "AGENTS.md").read_text()


def test_install_aris_codex_uninstall_uses_manifest_repo_root(tmp_path: Path) -> None:
    original_repo = make_minimal_aris_repo(tmp_path / "original")
    other_repo = make_minimal_aris_repo(tmp_path / "other")
    project = tmp_path / "project"
    project.mkdir()

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(original_repo),
            "--quiet",
        ]
    )

    alpha_link = project / ".agents" / "skills" / "alpha"
    assert alpha_link.is_symlink()
    assert alpha_link.resolve() == original_repo / "skills" / "skills-codex" / "alpha"

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(other_repo),
            "--uninstall",
            "--quiet",
        ]
    )

    assert not alpha_link.exists()
    assert not (project / ".agents" / "skills" / "beta").exists()
    assert not (project / ".agents" / "skills" / "shared-references").exists()
    assert not (project / ".aris" / "installed-skills-codex.txt").exists()
    assert (project / ".aris" / "installed-skills-codex.txt.prev").exists()


def test_install_aris_codex_reconcile_removes_stale_links_from_manifest_repo(tmp_path: Path) -> None:
    original_repo = make_minimal_aris_repo(tmp_path / "original")
    new_repo = make_minimal_aris_repo(tmp_path / "new")
    (new_repo / "skills" / "skills-codex" / "alpha").rename(
        new_repo / "skills" / "skills-codex" / "alpha-removed"
    )
    make_skill(new_repo / "skills" / "skills-codex" / "gamma", "# gamma\n")
    project = tmp_path / "project"
    project.mkdir()

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(original_repo),
            "--quiet",
        ]
    )

    alpha_link = project / ".agents" / "skills" / "alpha"
    beta_link = project / ".agents" / "skills" / "beta"
    assert alpha_link.is_symlink()
    assert alpha_link.resolve() == original_repo / "skills" / "skills-codex" / "alpha"

    # #366 selective install: new upstream skills need --add-new (or an
    # interactive yes) on reconcile -- a plain --quiet reconcile only keeps
    # what was already installed and drops what upstream removed.
    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(new_repo),
            "--reconcile",
            "--add-new",
            "--quiet",
        ]
    )

    assert not alpha_link.exists()
    assert beta_link.resolve() == new_repo / "skills" / "skills-codex" / "beta"
    assert (project / ".agents" / "skills" / "gamma").resolve() == (
        new_repo / "skills" / "skills-codex" / "gamma"
    )
    manifest = (project / ".aris" / "installed-skills-codex.txt").read_text()
    assert "\talpha\t" not in manifest
    assert f"repo_root\t{new_repo}" in manifest


def test_install_aris_codex_reconcile_accepts_already_deleted_stale_link(tmp_path: Path) -> None:
    original_repo = make_minimal_aris_repo(tmp_path / "original")
    new_repo = make_minimal_aris_repo(tmp_path / "new")
    (new_repo / "skills" / "skills-codex" / "alpha").rename(
        new_repo / "skills" / "skills-codex" / "alpha-removed"
    )
    project = tmp_path / "project"
    project.mkdir()

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(original_repo),
            "--quiet",
        ]
    )

    alpha_link = project / ".agents" / "skills" / "alpha"
    assert alpha_link.is_symlink()
    alpha_link.unlink()

    run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            str(project),
            "--aris-repo",
            str(new_repo),
            "--reconcile",
            "--quiet",
        ]
    )

    manifest = (project / ".aris" / "installed-skills-codex.txt").read_text()
    assert "\talpha\t" not in manifest


def test_smart_update_codex_copy_install_and_symlink_refusal(tmp_path: Path) -> None:
    upstream = tmp_path / "upstream"
    make_skill(upstream / "alpha", "# alpha-v2\n")
    make_skill(upstream / "beta", "# beta\n")
    make_skill(upstream / "gamma", "../shared-references/integration-contract.md\n")
    (upstream / "shared-references").mkdir(parents=True, exist_ok=True)
    (upstream / "shared-references" / "reviewer-routing.md").write_text("new\n")
    (upstream / "shared-references" / "integration-contract.md").write_text("integration\n")

    local = tmp_path / "local"
    make_skill(local / "alpha", "# alpha-v1\n")
    (local / "shared-references").mkdir(parents=True, exist_ok=True)
    (local / "shared-references" / "reviewer-routing.md").write_text("old\n")
    make_skill(local / "local-only", "# keep-me\n")

    dry_run = run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--upstream",
            str(upstream),
            "--local",
            str(local),
        ]
    )
    assert "Safe update: 0" in dry_run.stdout
    assert "New: 2" in dry_run.stdout
    assert "Needs merge: 2" in dry_run.stdout
    assert "New shared references: 1" in dry_run.stdout
    assert "shared-references/integration-contract.md" in dry_run.stdout
    assert "Local only: 1" in dry_run.stdout
    assert not (local / "shared-references" / "integration-contract.md").exists()

    run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--upstream",
            str(upstream),
            "--local",
            str(local),
            "--apply",
            "--add-new",  # NEW skills now require confirmation/--add-new (#366-style policy)
        ]
    )
    assert "# alpha-v1" in (local / "alpha" / "SKILL.md").read_text()
    assert (local / "beta" / "SKILL.md").exists()
    assert (local / "gamma" / "SKILL.md").exists()
    assert (local / "shared-references" / "integration-contract.md").read_text() == "integration\n"
    assert (local / "shared-references" / "reviewer-routing.md").read_text() == "old\n"
    assert (local / "local-only" / "SKILL.md").exists()

    managed_project = tmp_path / "managed-project"
    (managed_project / ".agents" / "skills").mkdir(parents=True)
    (managed_project / ".agents" / "skills" / "auto-review-loop").symlink_to(
        REPO_ROOT / "skills" / "skills-codex" / "auto-review-loop"
    )
    refused = run(
        ["bash", str(UPDATE_SCRIPT), "--project", str(managed_project)],
        check=False,
    )
    assert refused.returncode != 0
    assert "install_aris_codex.sh" in refused.stderr


def test_smart_update_codex_local_uses_default_upstream(tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()

    dry_run = run(["bash", str(UPDATE_SCRIPT), "--local", str(local)])

    assert dry_run.returncode == 0
    assert f"Upstream: {REPO_ROOT / 'skills' / 'skills-codex'}" in dry_run.stdout
    assert f"Local:    {local}" in dry_run.stdout


def test_smart_update_codex_allows_unrelated_symlinked_skills(tmp_path: Path) -> None:
    local = tmp_path / "local"
    third_party = tmp_path / "third-party-skill"
    local.mkdir()
    make_skill(third_party, "# third-party\n")
    (local / "third-party").symlink_to(third_party)

    dry_run = run(["bash", str(UPDATE_SCRIPT), "--local", str(local)])

    assert dry_run.returncode == 0
    assert "third-party" in dry_run.stdout


def test_smart_update_codex_refuses_aris_symlinked_skills(tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()
    (local / "auto-review-loop").symlink_to(
        REPO_ROOT / "skills" / "skills-codex" / "auto-review-loop"
    )

    refused = run(["bash", str(UPDATE_SCRIPT), "--local", str(local)], check=False)

    assert refused.returncode != 0
    assert "symlink-managed ARIS entry 'auto-review-loop'" in refused.stderr


def test_smart_update_codex_ignores_local_only_shared_reference_failures(tmp_path: Path) -> None:
    upstream = tmp_path / "upstream"
    make_skill(upstream / "alpha", "# alpha\n")
    (upstream / "shared-references").mkdir(parents=True, exist_ok=True)

    local = tmp_path / "local"
    local.mkdir()
    make_skill(local / "local-only", "../shared-references/local-contract.md\n")

    result = run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--upstream",
            str(upstream),
            "--local",
            str(local),
            "--apply",
            "--add-new",  # NEW skills now require confirmation/--add-new (#366-style policy)
        ]
    )

    assert result.returncode == 0
    assert (local / "alpha" / "SKILL.md").exists()
    assert (local / "local-only" / "SKILL.md").exists()


def test_smart_update_codex_local_respects_overlay(tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()

    run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--local",
            str(local),
            "--overlay",
            "claude-review",
            "--apply",
            "--add-new",  # NEW skills now require confirmation/--add-new (#366-style policy)
        ]
    )

    installed = (local / "auto-review-loop" / "SKILL.md").read_text()
    overlay = (
        REPO_ROOT
        / "skills"
        / "skills-codex-claude-review"
        / "auto-review-loop"
        / "SKILL.md"
    ).read_text()
    base = (REPO_ROOT / "skills" / "skills-codex" / "auto-review-loop" / "SKILL.md").read_text()

    assert installed == overlay
    assert installed != base


def test_smart_update_codex_overlay_updates_existing_base_copy(tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()
    base_skill = REPO_ROOT / "skills" / "skills-codex" / "auto-review-loop"
    overlay_skill = (
        REPO_ROOT
        / "skills"
        / "skills-codex-claude-review"
        / "auto-review-loop"
    )

    run(["cp", "-a", str(base_skill), str(local / "auto-review-loop")])

    dry_run = run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--local",
            str(local),
            "--overlay",
            "claude-review",
        ]
    )
    assert "Safe update: 1" in dry_run.stdout
    assert "  auto-review-loop" in dry_run.stdout

    run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--local",
            str(local),
            "--overlay",
            "claude-review",
            "--apply",
        ]
    )

    assert (local / "auto-review-loop" / "SKILL.md").read_text() == (
        overlay_skill / "SKILL.md"
    ).read_text()


def test_smart_update_codex_overlay_preserves_custom_local_copy(tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()
    base_skill = REPO_ROOT / "skills" / "skills-codex" / "auto-review-loop"

    run(["cp", "-a", str(base_skill), str(local / "auto-review-loop")])
    custom_text = (local / "auto-review-loop" / "SKILL.md").read_text() + "\n<!-- local customization -->\n"
    (local / "auto-review-loop" / "SKILL.md").write_text(custom_text)

    result = run(
        [
            "bash",
            str(UPDATE_SCRIPT),
            "--local",
            str(local),
            "--overlay",
            "claude-review",
            "--apply",
        ]
    )

    assert "Needs merge: 1" in result.stdout
    assert (local / "auto-review-loop" / "SKILL.md").read_text() == custom_text


def test_codex_leaf_follows_selected_skills(tmp_path: Path) -> None:
    repo = make_minimal_aris_repo(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    source = repo / "agents/aris-fanout-leaf.toml"
    source.parent.mkdir()
    source.write_bytes((REPO_ROOT / "agents" / source.name).read_bytes())
    target = project / ".codex/agents" / source.name
    for name in ("research-lit", "proof-checker"):
        make_skill(repo / "skills/skills-codex" / name, "# fanout")
    cmd = ["bash", str(INSTALL_SCRIPT), str(project), "--aris-repo", str(repo), "--quiet"]
    run(cmd + ["--skills", "alpha"])
    assert not target.exists()
    run(cmd + ["--skills", "research-lit,proof-checker", "--dry-run"])
    assert not target.exists()
    run(cmd + ["--skills", "research-lit,proof-checker"])
    assert not target.is_symlink() and target.read_bytes() == source.read_bytes()
    source.write_text(source.read_text() + "\n# revised\n")
    run(cmd + ["--reconcile", "--exclude", "proof-checker"])
    assert target.read_bytes() == source.read_bytes()
    run(cmd + ["--reconcile", "--exclude", "research-lit"])
    assert not target.exists()
    run(cmd + ["--skills", "research-lit"])
    assert target.is_file()
    run(cmd + ["--uninstall"])
    assert not target.exists()
    run(cmd + ["--all"])
    target.write_text("local role")
    run(cmd + ["--reconcile"])
    run(cmd + ["--uninstall"])
    assert target.read_text() == "local role"


def test_copy_update_adds_role_without_replacing_customizations(tmp_path: Path) -> None:
    project = tmp_path / "project"
    local = project / ".agents/skills"
    local.mkdir(parents=True)
    make_skill(local / "idea-creator", 'agent_type: "aris-fanout-leaf"\n')
    target = project / ".codex/agents/aris-fanout-leaf.toml"
    cmd = ["bash", str(UPDATE_SCRIPT), "--project", str(project), "--skip-new"]
    run(cmd)
    assert not target.exists()
    run(cmd + ["--apply"])
    assert target.read_bytes() == (REPO_ROOT / "agents" / target.name).read_bytes()
    target.write_text("edited")
    run(cmd + ["--apply"])
    assert target.read_text() == "edited"


def test_copy_update_readme_global_path_installs_leaf(tmp_path: Path) -> None:
    env = {**os.environ, "HOME": str(tmp_path)}
    local = tmp_path / ".codex/skills"
    make_skill(local / "research-lit", 'agent_type: "aris-fanout-leaf"\n')
    target = tmp_path / ".codex/agents/aris-fanout-leaf.toml"
    cmd = ["bash", str(UPDATE_SCRIPT), "--local", str(local)]
    run(cmd, env=env)
    assert not target.exists()
    run(cmd + ["--apply"], env=env)
    assert target.read_bytes() == (REPO_ROOT / "agents" / target.name).read_bytes()
    target.write_text("my role")
    run(cmd + ["--apply"], env=env)
    assert target.read_text() == "my role"


def test_custom_copy_paths_do_not_install_global_leaf(tmp_path: Path) -> None:
    env = {**os.environ, "HOME": str(tmp_path)}
    custom = tmp_path / "custom/skills"
    local = tmp_path / ".codex/skills"
    for path in (custom, local):
        make_skill(path / "research-lit", 'agent_type: "aris-fanout-leaf"\n')
    cmd = ["bash", str(UPDATE_SCRIPT), "--apply", "--skip-new"]
    run(cmd + ["--local", str(custom)], env=env)
    run(cmd + ["--upstream", str(custom), "--local", str(local)], env=env)
    assert not (tmp_path / ".codex/agents").exists()
    assert not (custom.parent / "agents").exists()


def test_failed_skill_link_leaves_no_unmanaged_role(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "ln").write_text("#!/bin/sh\nexit 42\n")
    (shim / "ln").chmod(0o755)
    cmd = ["bash", str(INSTALL_SCRIPT), str(project), "--quiet", "--skills", "research-lit"]
    failed = run(cmd, env={**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"}, check=False)
    assert failed.returncode == 42
    role = project / ".codex/agents/aris-fanout-leaf.toml"
    assert not role.exists()
    run(cmd)
    assert role.is_file()
    run(["bash", str(INSTALL_SCRIPT), str(project), "--quiet", "--uninstall"])
    assert not role.exists()


def test_copy_update_preserves_non_directory_codex_path(tmp_path: Path) -> None:
    project = tmp_path / "project"
    make_skill(project / ".agents/skills/research-lit", 'agent_type: "aris-fanout-leaf"\n')
    (project / ".codex").write_text("local file")
    run(["bash", str(UPDATE_SCRIPT), "--project", str(project), "--skip-new", "--apply"])
    assert (project / ".codex").read_text() == "local file"


def test_role_copy_failure_keeps_skill_manifest_and_allows_retry(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "cp").write_text('#!/bin/sh\ncase "$1" in */aris-fanout-leaf.toml) exit 45;; esac\nexec /bin/cp "$@"\n')
    (shim / "cp").chmod(0o755)
    cmd = ["bash", str(INSTALL_SCRIPT), str(project), "--quiet"]
    run(cmd + ["--skills", "research-lit"], env={**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"})
    assert (project / ".aris/installed-skills-codex.txt").exists()
    assert not list((project / ".codex/agents").iterdir())
    run(cmd + ["--reconcile", "--skip-new"])
    assert (project / ".codex/agents/aris-fanout-leaf.toml").is_file()


def test_smart_update_codex_archive_retired_and_declined_hint(tmp_path: Path) -> None:
    import shutil

    home = tmp_path / "home"
    home.mkdir()
    # Self-contained temp git repo so the test passes in shallow CI clones.
    fake_repo = tmp_path / "fake_repo"
    (fake_repo / "tools").mkdir(parents=True)
    shutil.copy2(UPDATE_SCRIPT, fake_repo / "tools" / "smart_update_codex.sh")
    shutil.copy2(REPO_ROOT / "tools" / "retired-skills.tsv", fake_repo / "tools" / "retired-skills.tsv")
    (fake_repo / "tools" / "skill-groups.tsv").write_text("group\tg1\tG1\td\nskill\tpaper-plan\tg1\t-\n")
    pristine_poster = "---\nname: paper-poster\ndescription: retired\n---\ncodex poster\n"
    (fake_repo / "skills" / "skills-codex" / "paper-poster").mkdir(parents=True)
    (fake_repo / "skills" / "skills-codex" / "paper-poster" / "SKILL.md").write_text(pristine_poster)
    (fake_repo / "skills" / "skills-codex" / "paper-plan").mkdir(parents=True)
    (fake_repo / "skills" / "skills-codex" / "paper-plan" / "SKILL.md").write_text("---\nname: paper-plan\ndescription: d\n---\n")
    git_env = {
        **os.environ,
        "HOME": str(home),
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
    }
    run(["git", "init", str(fake_repo)], env=git_env)
    run(["git", "-C", str(fake_repo), "add", "-A"], env=git_env)
    run(["git", "-C", str(fake_repo), "commit", "-m", "init"], env=git_env)
    run(["git", "-C", str(fake_repo), "rm", "-r", "skills/skills-codex/paper-poster"], env=git_env)
    run(["git", "-C", str(fake_repo), "commit", "-m", "retire"], env=git_env)

    local = tmp_path / "local"
    local.mkdir()
    (local / "paper-poster").mkdir()
    (local / "paper-poster" / "SKILL.md").write_text(pristine_poster)
    # Retired dir containing a custom symlink must be preserved untouched.
    (local / "gemini-search").mkdir()
    (local / "gemini-search" / "SKILL.md").write_text("custom local gemini\n")
    extra_target = tmp_path / "extra"
    extra_target.write_text("linked\n")
    (local / "gemini-search" / "extra-link").symlink_to(extra_target)
    other = tmp_path / "other"
    other.mkdir()
    (local / "auto-review-loop-minimax").symlink_to(other)
    declined = local / ".aris-declined.txt"
    declined.write_text("paper-plan\n")

    res = run(
        ["bash", str(fake_repo / "tools" / "smart_update_codex.sh"), "--local", str(local), "--apply", "--archive-retired", "--skip-new"],
        env={**os.environ, "HOME": str(home)},
    )
    assert f"edit {declined} to reconsider" in res.stdout
    assert not (local / "paper-poster").exists()
    assert list((home / ".aris/retired/codex").glob("*/paper-poster/SKILL.md"))
    assert (local / "gemini-search/SKILL.md").read_text() == "custom local gemini\n"
    assert (local / "gemini-search/extra-link").is_symlink()
    assert (local / "auto-review-loop-minimax").is_symlink()
    assert (local / "auto-review-loop-minimax").resolve() == other.resolve()
