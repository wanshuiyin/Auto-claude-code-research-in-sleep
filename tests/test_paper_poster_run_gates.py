"""Unit tests for skills/paper-poster-html/scripts/run_gates.py."""
from __future__ import annotations

import argparse
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "skills" / "paper-poster-html" / "scripts" / "run_gates.py"


def _load_run_gates():
    spec = importlib.util.spec_from_file_location("paper_poster_run_gates", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["paper_poster_run_gates"] = module
    spec.loader.exec_module(module)
    return module


run_gates = _load_run_gates()


def _make_opts(
    html_path: Path,
    *,
    strict_polish: bool = False,
    fail_fast: bool = False,
    manifest: str | None = "manifest.json",
    tokens: str | None = "tokens.json",
    report: str | None = None,
) -> argparse.Namespace:
    argv = [str(html_path)]
    if strict_polish:
        argv.append("--strict-polish")
    if fail_fast:
        argv.append("--fail-fast")
    if manifest is not None:
        argv += ["--manifest", manifest]
    if tokens is not None:
        argv += ["--tokens", tokens]
    if report is not None:
        argv += ["--report", report]
    return run_gates.build_parser().parse_args(argv)


class RunGatesTests(unittest.TestCase):
    def test_parse_json_gate_handles_nested_json_and_leading_logs(self) -> None:
        stdout = (
            "info: starting style check {not-json}\n"
            '{"gate": "style", "status": "PASS", "rules": [{"id": "S1", "ok": true}]}\n'
        )
        parsed = run_gates._parse_json_gate(stdout)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["gate"], "style")
        self.assertEqual(parsed["rules"], [{"id": "S1", "ok": True}])

        # When multiple top-level JSON objects appear on stdout, keep the last one.
        multi = (
            '{"log": "warmup"}\n'
            '{"gate": "asset", "status": "FAIL", "checks": [{"name": "dpi", "pass": false}]}\n'
        )
        parsed_multi = run_gates._parse_json_gate(multi)
        self.assertIsNotNone(parsed_multi)
        self.assertEqual(parsed_multi["gate"], "asset")
        self.assertEqual(parsed_multi["checks"][0]["name"], "dpi")

        self.assertIsNone(run_gates._parse_json_gate("plain text without json"))

    def test_strict_polish_exit_1_fails_overall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "poster.html"
            html_path.write_text("<html></html>", encoding="utf-8")
            opts = _make_opts(
                html_path,
                strict_polish=True,
                report=str(Path(tmp) / "GATE_REPORT.json"),
            )

            def fake_run_child(argv, cwd=None):
                if "polish" in argv:
                    return 1, "WARN: contrast slightly low\n", ""
                return 0, "ok\n", ""

            with mock.patch.object(run_gates, "_run_child", side_effect=fake_run_child):
                report = run_gates.run_all(html_path, opts)

            polish_entry = next(g for g in report["gates"] if g["name"] == "polish")
            self.assertEqual(polish_entry["severity"], "hard")
            self.assertEqual(polish_entry["status"], "FAIL")
            self.assertEqual(report["overall"], "FAIL")
            self.assertEqual(report["hard_failures"], 1)

    def test_hard_gate_exit_2_fails_closed_instead_of_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "poster.html"
            html_path.write_text("<html></html>", encoding="utf-8")
            opts = _make_opts(
                html_path,
                manifest=None,
                fail_fast=True,
                report=str(Path(tmp) / "GATE_REPORT.json"),
            )

            called_gates: list[str] = []

            def fake_run_child(argv, cwd=None):
                cmd_str = " ".join(argv)
                called_gates.append(cmd_str)
                if "asset_check.py" in cmd_str:
                    return 2, "", "error: the following arguments are required: --manifest\n"
                return 0, "ok\n", ""

            with mock.patch.object(run_gates, "_run_child", side_effect=fake_run_child):
                report = run_gates.run_all(html_path, opts)

            asset_entry = next(g for g in report["gates"] if g["name"] == "asset")
            self.assertEqual(asset_entry["severity"], "hard")
            self.assertEqual(asset_entry["status"], "SKIPPED")
            self.assertEqual(report["overall"], "FAIL")
            self.assertEqual(report["hard_failures"], 1)
            # With --fail-fast, gates after `asset` must not be executed.
            self.assertFalse(any("measure" in c or "polish" in c for c in called_gates))

    def test_soft_polish_exit_1_and_exit_2_do_not_fail_overall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "poster.html"
            html_path.write_text("<html></html>", encoding="utf-8")
            opts = _make_opts(
                html_path,
                strict_polish=False,
                report=str(Path(tmp) / "GATE_REPORT.json"),
            )
            for polish_rc, expected_status, expected_warnings in ((1, "WARN", 1), (2, "SKIPPED", 0)):
                with self.subTest(polish_rc=polish_rc):
                    def fake_run_child(argv, cwd=None, rc=polish_rc):
                        if "polish" in argv:
                            return rc, "polish output\n", ""
                        return 0, "ok\n", ""

                    with mock.patch.object(run_gates, "_run_child", side_effect=fake_run_child):
                        report = run_gates.run_all(html_path, opts)

                    polish_entry = next(g for g in report["gates"] if g["name"] == "polish")
                    self.assertEqual(polish_entry["severity"], "soft")
                    self.assertEqual(polish_entry["status"], expected_status)
                    self.assertEqual(report["overall"], "PASS")
                    self.assertEqual(report["hard_failures"], 0)
                    self.assertEqual(report["warnings"], expected_warnings)


if __name__ == "__main__":
    unittest.main()
