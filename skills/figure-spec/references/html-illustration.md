# Offline HTML/CSS + SVG Vector Figure Guide (`illustration: html`)

Use `figure_renderer.py render-html` for structured architecture, pipeline, and multi-card workflow figures that benefit from CSS Grid/Flexbox, CJK/EN wrapping, and DOM-measured SVG connectors — with zero CDN dependencies.

## Command

```bash
python3 "$FIGURE_RENDERER" render-html figures/arch.html \
  --pdf figures/arch.pdf --png figures/arch.png \
  --width-px 960 --height-px 420
```

- External `http://`, `https://`, `ws://`, and `wss://` requests are blocked at render time.
- Uses `print` media emulation, waits for `document.fonts.ready`, optional local `MathJax.startup.promise`, loaded images, and 2 `requestAnimationFrame` ticks before printing.
- If Playwright or Chromium/Chrome is unavailable, `.html` is preserved untouched, stderr prints `{"pdf_verified": false, ...}`, and exit code is `2`. Never silently swap backends or claim PDF verification.

## Safe SVG Connector Anchoring (`getScreenCTM().inverse()`)

Convert DOM bounding boxes into the `<svg>` coordinate system via `getScreenCTM().inverse()` so `viewBox` scaling never shifts arrows:

```html
<script>
function connect(svg, fromEl, toEl, opts = {}) {
  const ctm = svg.getScreenCTM();
  if (!ctm) return;
  const inv = ctm.inverse();
  const pt = (x, y) => {
    const p = svg.createSVGPoint();
    p.x = x; p.y = y;
    return p.matrixTransform(inv);
  };
  const a = fromEl.getBoundingClientRect();
  const b = toEl.getBoundingClientRect();
  const p1 = pt(a.right, a.top + a.height / 2);
  const p2 = pt(b.left, b.top + b.height / 2);
  const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
  const mx = (p1.x + p2.x) / 2;
  line.setAttribute("d", `M ${p1.x} ${p1.y} C ${mx} ${p1.y}, ${mx} ${p2.y}, ${p2.x} ${p2.y}`);
  line.setAttribute("fill", "none");
  line.setAttribute("stroke", opts.stroke || "#334155");
  line.setAttribute("stroke-width", opts.width || "1.8");
  line.setAttribute("marker-end", "url(#arrow)");
  svg.appendChild(line);
}
window.addEventListener("load", () => {
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const svg = document.getElementById("links");
    connect(svg, document.getElementById("a"), document.getElementById("b"));
  }));
});
</script>
```

## Optional AI Draft → HTML/SVG Vector Re-implementation

Only when explicitly requested by the user, and **strictly for concept/architecture figures** (never for data plots): treat any AI raster draft as layout inspiration only; every label, equation, number, and arrow direction must come strictly from the paper and verified code.

## Verification

Inspect the real rendered PDF/PNG for arrow-text crossings, clipping, and font embedding (`pdffonts out.pdf` checking `emb` column and `Type 3`).
