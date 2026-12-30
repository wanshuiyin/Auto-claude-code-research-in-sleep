# Optional Open-Source Plotting Libraries (On-Demand Reference)

> **Explicit opt-in only:** Select an external package **per task** when needed. Never silently switch a project's plotting style just because an optional package happens to be installed on the machine.

## Zero-Dependency Defaults (Use First)

Built-in Matplotlib covers most venue figures cleanly with zero extra dependencies:
- Editable vector text: `pdf.fonttype = 42`, `ps.fonttype = 42`, `svg.fonttype = 'none'`.
- Colorblind-safe low-saturation palettes: Okabe-Ito (`#0072B2`, `#D55E00`, `#009E73`, `#CC79A7`, `#E69F00`, `#56B4E9`, `#000000`) or NPG-inspired tones instead of raw `tab10`.
- Multi-panel composition: native `plt.subplot_mosaic(...)` / `GridSpec`.

### Four Reusable `subplot_mosaic` Archetypes

1. **Main + residual + CI**: `[["main"], ["resid"]]` with `gridspec_kw={"height_ratios": [3, 1]}`, `sharex=True`.
2. **Scatter + marginals**: `[["top", "."], ["main", "right"]]` with `width_ratios=[4, 1], height_ratios=[1, 4]`.
3. **Shared-axis multi-dataset**: `[["a", "b", "c"]]` with `sharey=True` and a single figure legend (`fig.legend(..., ncol=..., loc="upper center")`).
4. **Heatmap + aligned summary bars**: `[["heat", "bar"]]` with `width_ratios=[4, 1]`, `sharey=True`.

## Permissive Optional Packages (User-Installed Only)

| Package | License | When to Opt In |
|---|---|---|
| `SciencePlots` | MIT | Venue-styled `.mplstyle` sheets (`science`, `nature`, `ieee`, `colorblind`, `cjk`) |
| `tueplots` | MIT | Exact single/double-column dimensions for NeurIPS / ICML / ICLR / CVPR / AISTATS / JMLR |
| `adjustText` | MIT | Automatic label collision avoidance on dense scatter or residual plots |
| `cnsplots` | BSD-3-Clause | CNS-style multi-panel helpers and editable-text rcParams |
| `marsilea` | MIT | Composable multi-track heatmaps and clustered matrix layouts |

## GPL-3.0 Notice (`patchworklib`)

`ponnhide/patchworklib` is licensed under **GPL-3.0**. Do **not** vendor or bundle it inside MIT-licensed ARIS. Mention it only as an optional external package installed directly by the user; default to native Matplotlib `subplot_mosaic` / `GridSpec`.
