"""Regression tests for figure_renderer.py validation guards and offline render-html."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
RENDERER_PATH = REPO_ROOT / "skills" / "figure-spec" / "scripts" / "figure_renderer.py"
SPEC = importlib.util.spec_from_file_location("figure_renderer_under_test", RENDERER_PATH)
assert SPEC is not None and SPEC.loader is not None
fr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fr)


@pytest.mark.parametrize(
    "bad_spec",
    [
        {"edges": [None]},
        {"groups": [1]},
        {"nodes": [{"id": ["a"], "x": 10, "y": 10}]},
        {"nodes": [{"id": "a", "x": 10, "y": 10}], "edges": [{"from": ["a"], "to": "a"}]},
        {"nodes": [{"id": "a", "x": 10, "y": 10}], "groups": [{"node_ids": [["a"]]}]},
        {"labels": [None]},
        {"nodes": [{"id": "a", "x": None, "y": 0, "shape": []}, {"id": "b", "x": 0, "y": 0}], "groups": [{"node_ids": 1}], "edges": [{"from": "a", "to": "b", "style": []}], "labels": [{"anchor": {}}]},
        {"style": {"palette": None}, "nodes": [{"id": "a", "x": 0, "y": 0, "shape": "circle", "width": "120", "font_size": "12"}], "groups": [{"padding": "20", "node_ids": ["a"]}], "labels": [{"x": "5", "y": 0}]},
        {"nodes": [{"id": "a", "x": 0, "y": 0, "width": None}], "groups": [{"padding": None, "node_ids": ["a"]}]},
    ],
)
def test_validate_spec_handles_malformed_inputs_without_crashing(bad_spec: dict) -> None:
    issues = fr.validate_spec(bad_spec)
    assert isinstance(issues, list) and len(issues) > 0, issues


def test_render_svg_degrades_safely_on_non_string_style_fields() -> None:
    svg = fr.render_svg({
        "nodes": [{"id": "a", "x": 100, "y": 100, "shape": []}],
        "groups": [{"node_ids": 1}],
        "edges": [{"from": "a", "to": "a", "style": []}],
        "labels": [{"anchor": {}, "x": 10, "y": 10, "text": "ok"}],
    })
    assert "<svg" in svg


@pytest.mark.parametrize(
    ("spec", "expected_fragment"),
    [
        ({"canvas": {"width": None}, "nodes": []}, "canvas.width"),
        ({"canvas": {"height": None}, "nodes": []}, "canvas.height"),
        ({"style": {"font_size": None}, "nodes": []}, "style.font_size"),
        ({"nodes": [{"id": "a", "x": 0, "y": 0, "width": None}]}, "width"),
        ({"nodes": [{"id": "a", "x": 0, "y": 0, "height": None}]}, "height"),
        ({"nodes": [{"id": "a", "x": 0, "y": 0, "font_size": None}]}, "font_size"),
        ({"nodes": [{"id": "a", "x": 0, "y": 0}], "edges": [{"from": "a", "to": "a", "thickness": None}]}, "thickness"),
        ({"nodes": [{"id": "a", "x": 0, "y": 0}], "groups": [{"padding": None, "node_ids": ["a"]}]}, "padding"),
        ({"nodes": [], "labels": [{"x": None, "y": 0}]}, "label[0] x"),
        ({"nodes": [], "labels": [{"x": 0, "y": None}]}, "label[0] y"),
        ({"nodes": [], "labels": [{"x": 0, "y": 0, "font_size": None}]}, "label[0] font_size"),
    ],
)
def test_validate_spec_rejects_explicit_null_numeric_fields(spec: dict, expected_fragment: str) -> None:
    issues = fr.validate_spec(spec)
    critical = [i for i in issues if i.startswith("CRITICAL:")]
    assert any(expected_fragment in i for i in critical), issues


def test_render_html_honest_degradation_without_playwright(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    html = tmp_path / "arch.html"
    html.write_text("<html><body><div>Card A</div></body></html>", encoding="utf-8")
    pdf = tmp_path / "arch.pdf"

    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    res = fr.render_html_figure(str(html), pdf_path=str(pdf), width_px=480, height_px=240)
    assert res["ok"] is False
    assert res["pdf_verified"] is False
    assert html.is_file()
    assert not pdf.exists()


@pytest.mark.skipif(
    importlib.util.find_spec("playwright") is None,
    reason="playwright not installed in this interpreter",
)
def test_render_html_offline_svg_connector_to_vector_pdf(tmp_path: Path) -> None:
    html = tmp_path / "arch.html"
    html.write_text(
        """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="https://example.invalid/blocked.css">
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { width: 640px; height: 260px; font-family: sans-serif; background: #fff; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 80px; padding: 60px; }
    .card { border: 1.5px solid #334155; border-radius: 8px; padding: 18px; background: #f8fafc; }
    svg#links { position: absolute; inset: 0; width: 640px; height: 260px; pointer-events: none; }
  </style>
</head>
<body>
  <div class="grid">
    <div id="a" class="card">Input 模块 (x)</div>
    <div id="b" class="card">Verifier 输出</div>
  </div>
  <svg id="links" viewBox="0 0 640 260">
    <defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
      <path d="M0,0 L8,4 L0,8 Z" fill="#334155"/>
    </marker></defs>
  </svg>
  <script>
    window.addEventListener("load", () => {
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const svg = document.getElementById("links");
        const inv = svg.getScreenCTM().inverse();
        const pt = (x, y) => { const p = svg.createSVGPoint(); p.x = x; p.y = y; return p.matrixTransform(inv); };
        const a = document.getElementById("a").getBoundingClientRect();
        const b = document.getElementById("b").getBoundingClientRect();
        const p1 = pt(a.right, a.top + a.height / 2);
        const p2 = pt(b.left, b.top + b.height / 2);
        const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
        line.setAttribute("d", `M ${p1.x} ${p1.y} L ${p2.x} ${p2.y}`);
        line.setAttribute("stroke", "#334155");
        line.setAttribute("stroke-width", "2");
        line.setAttribute("marker-end", "url(#arrow)");
        svg.appendChild(line);
      }));
    });
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )
    pdf = tmp_path / "arch.pdf"
    png = tmp_path / "arch.png"
    res = fr.render_html_figure(str(html), pdf_path=str(pdf), png_path=str(png), width_px=640, height_px=260)
    assert res["ok"] is True, res
    assert res["pdf_verified"] is True
    assert pdf.is_file() and pdf.stat().st_size > 1000
    assert png.is_file() and png.stat().st_size > 1000
    assert "https://example.invalid/blocked.css" in res["blocked_external_requests"]
    if shutil.which("pdffonts"):
        out = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True, check=True).stdout
        assert "name" in out
