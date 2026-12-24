#!/usr/bin/env python3
"""ARIS-Monitor: a tiny, native, always-on-top FLOATING macOS widget.

Pure Python stdlib Tkinter -- zero pip installs. It shows Claude Code and local
Codex turn status. Claude sessions can also show
"needs approval / pending permission" -- plus a simple working / done status.

No browser. No Chrome extension. No Electron.

READ-ONLY MONITORING: Claude rows raise their terminal; Codex rows open the
existing local chat via a validated UUID deep link. Only Claude focus
runs `ps` (to read the pid's tty) and the raise-only `focus-tty.sh`
(osascript activate/select), via the tightly-scoped focus.py module. It is
user-initiated, best-effort, and NEVER kills, signals, writes, or otherwise
modifies any session or process. Reading files via scanner.scan() and closing
this app's own window are the only other effects.

Run it yourself:
    python3 widget.py

Quit: click the × in the header, or press 'q' / Esc while it is focused.

Drag the borderless HUD by the dark header. Use --window for a title bar.
True fullscreen apps use separate macOS Spaces.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont

import focus
import scanner

# ---------------------------------------------------------------------------
# Tunables (top-of-file constants only -- no config UI by design).
# ---------------------------------------------------------------------------
REFRESH_MS = 2000
WIDTH = 520
MAX_VISIBLE = 5            # show at most this many rows; fold the rest behind "+N more"
                          # (needs-approval rows are NEVER folded -- the cap stretches)

# Appearance.
BG = "#11151c"             # panel background (dark)
HEADER_BG = "#0a0d12"
HEADER_RED = "#2a0f12"     # header background when something needs you
FG = "#c9d4e0"
DIM = "#5b6675"
RED = "#ff5c5c"
AMBER = "#f5c451"
GREEN = "#56d364"

# triage bucket -> (dot color, text color, glyph, short label)
STYLE = {
    scanner.NEEDS_APPROVAL:  (RED,   "#ffd7d7", "●", "NEEDS YOU"),   # ● filled
    scanner.NEEDS_ATTENTION: (AMBER, "#f1e3bf", "◐", "stalled"),     # ◐ half
    scanner.WORKING:         (AMBER, "#f1e3bf", "◐", "working"),     # ◐ half
    scanner.IDLE_DONE:       (GREEN, "#bfe6c4", "○", "done"),        # ○ hollow
    scanner.STALE_HIDDEN:    (DIM,   DIM,       "·", "stale"),       # · dim (expanded)
    scanner.UNKNOWN:        (AMBER, FG,        "?", "unknown"),
}


def _hud(app):
    """Use Tk 9's NSPanel API or Tk 8.6's floating/noActivates style."""
    aqua = app.tk.call("tk", "windowingsystem") == "aqua"
    panel = app
    if aqua and tk.TkVersion >= 9:
        # Aqua fixes the native class at creation time, before attributes()
        # can be called on an existing window.
        app.tk.call("wm", "attributes", ".hud", "-class", "nspanel")
        panel = tk.Toplevel(app, name="hud")
        panel.withdraw()
    panel.overrideredirect(True)
    if panel is not app:
        panel.attributes("-stylemask", "nonactivatingpanel")
    elif aqua:
        try:
            app.tk.call("::tk::unsupported::MacWindowStyle", "style",
                        app._w, "floating", "noActivates")
        except tk.TclError:
            pass  # Older builds without the optional style still get a HUD.
    return panel


class FloatWidget:
    def __init__(self, root=None, *, window=False):
        self.app = root if root is not None else tk.Tk()
        self.app.withdraw()
        self.root = self.app if window else _hud(self.app)
        self.root.title("ARIS-Monitor")
        self.root.configure(bg=BG)

        try:
            self.root.attributes("-alpha", 0.96)
        except tk.TclError:
            pass

        self._mono = tkfont.Font(family="Menlo", size=11)
        self._mono_b = tkfont.Font(family="Menlo", size=11, weight="bold")
        self._small = tkfont.Font(family="Menlo", size=9)

        self._scans = ThreadPoolExecutor(max_workers=1)
        self._timer = None
        self._show_more = False   # toggled by clicking the "+N more" overflow line
        self._last_sessions = []  # last scan, so the toggle re-renders w/o a re-scan

        self._build_header()
        self.body = tk.Frame(self.root, bg=BG)
        self.body.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        tk.Label(self.root, text="Claude + local Codex · Codex approvals not monitored",
                 bg=BG, fg=DIM, font=self._small).pack(padx=8, pady=(0, 6))

        # keyboard quit (only inert state change in the whole app)
        self.root.bind("<q>", lambda e: self._quit())
        self.root.bind("<Escape>", lambda e: self._quit())
        self.root.protocol("WM_DELETE_WINDOW", self._quit)

        self._rows = []
        self._layout = None
        self._ages = []
        x = max(0, self.root.winfo_screenwidth() - WIDTH - 24)
        self.root.geometry(f"+{x}+48")
        self._resize()
        self.root.deiconify()
        # Mapping an Aqua panel can reset its level. Set it once, after mapping.
        self.root.update_idletasks()
        self.root.attributes("-topmost", True)
        self._start_scan()

    def _resize(self):
        # Tk 9 NSPanel can stay one pixel high without an explicit size.
        self.root.update_idletasks()
        width = max(WIDTH, self.root.winfo_reqwidth())
        self.root.geometry(f"{width}x{self.root.winfo_reqheight()}")

    def _quit(self):
        if self._timer is not None:
            self.root.after_cancel(self._timer)
        self._scans.shutdown(wait=False)
        self.app.destroy()

    # ----- header (drag handle + title + count + close) ----------------------
    def _build_header(self):
        self.header = tk.Frame(self.root, bg=HEADER_BG)
        self.header.pack(fill="x")

        self.title_lbl = tk.Label(self.header, text="  ARIS-Monitor", bg=HEADER_BG,
                                  fg=FG, font=self._mono_b, anchor="w")
        self.title_lbl.pack(side="left", pady=4)

        close = tk.Label(self.header, text="× ", bg=HEADER_BG, fg=DIM,
                         font=self._mono_b, cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self._quit())

        self.count_lbl = tk.Label(self.header, text="", bg=HEADER_BG, fg=RED,
                                  font=self._mono_b)
        self.count_lbl.pack(side="right", padx=(0, 6))

        # The dark header is the HUD's drag handle.
        for w in (self.header, self.title_lbl):
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

    def _start_drag(self, e):
        self._dx, self._dy = e.x, e.y

    def _on_drag(self, e):
        x = self.root.winfo_pointerx() - self._dx
        y = self.root.winfo_pointery() - self._dy
        self.root.geometry(f"+{x}+{y}")

    # ----- render ------------------------------------------------------------
    def _start_scan(self):
        # Some macOS Tcl/Tk builds hang when even after() runs on a worker.
        self._pending = self._scans.submit(scanner.scan)
        self._timer = self.root.after(25, self._finish_scan)

    def _finish_scan(self):
        if not self._pending.done():
            self._timer = self.root.after(100, self._finish_scan)
            return
        try:
            sessions = self._pending.result()
        except Exception as exc:
            print(f"[ARIS-Monitor] scan failed: {exc}", file=sys.stderr)
        else:
            self._render(sessions)
        self._timer = self.root.after(REFRESH_MS, self._start_scan)

    def _toggle_more(self):
        """Show/hide visible sessions beyond the top MAX_VISIBLE. Pure display."""
        self._show_more = not self._show_more
        self._render(self._last_sessions)

    def _render(self, sessions):
        self._last_sessions = sessions
        counts = scanner.summary(sessions)
        need = counts["needs_approval"]
        cut = max(MAX_VISIBLE, need)
        shown = sessions if self._show_more else sessions[:cut]
        # Keep click targets and colors in the layout key, but not ages.
        layout = (self._show_more, len(sessions), counts,
                  [(s.source, s.thread_id, s.pid, s.name, s.triage, s.status, s.reason)
                   for s in shown])
        if self._layout == layout:
            for label, session in zip(self._ages, shown):
                text = self._meta(session)
                if label["text"] != text:
                    label.config(text=text)
            return

        self._layout = None
        for row in self._rows:
            row.destroy()
        self._rows.clear()
        self._ages.clear()
        issues = counts["needs_attention"] + counts["unknown"]

        # header: count + color
        if need:
            self.count_lbl.config(text=f"{need} ●")
            self.count_lbl.config(fg=RED)
            self.title_lbl.config(fg=RED, text="  ARIS-Monitor — ATTENTION")
            self.header.config(bg=HEADER_RED)
            self.title_lbl.config(bg=HEADER_RED)
            self.count_lbl.config(bg=HEADER_RED)
        else:
            text = f"{issues} attention" if issues else f"{counts['working']} working · {counts['idle_done']} done"
            self.count_lbl.config(text=text, fg=AMBER if issues else GREEN, bg=HEADER_BG)
            self.title_lbl.config(fg=FG, text="  ARIS-Monitor", bg=HEADER_BG)
            self.header.config(bg=HEADER_BG)

        # calm empty state -- stay visible, never flash red on zero sessions
        if not sessions:
            lbl = tk.Label(self.body, text="no recent Claude/Codex sessions",
                           bg=BG, fg=DIM, font=self._mono, anchor="w")
            lbl.pack(fill="x", pady=2)
            self._rows.append(lbl)
            self._resize()
            self._layout = layout
            return

        # ONE "top N, fold the rest" model. sessions is already sorted
        # (needs-approval first ... stale last), so the top MAX_VISIBLE are the
        # most relevant; everything beyond folds behind a clickable "+N more".
        # The cut stretches so a needs-approval row is NEVER folded.
        more = len(sessions) - cut
        for s in shown[:cut]:
            self._row(s)
        if more > 0:
            caret = "▾" if self._show_more else "▸"
            hint = "click to hide" if self._show_more else "click to show"
            toggle = tk.Label(self.body, text=f"{caret} {more} more ({hint})",
                              bg=BG, fg=DIM, font=self._small, anchor="w", cursor="hand2")
            toggle.pack(fill="x", pady=(4, 0))
            toggle.bind("<Button-1>", lambda e: self._toggle_more())
            self._rows.append(toggle)
            for s in shown[cut:]:
                self._row(s)
        self._resize()
        self._layout = layout

    @staticmethod
    def _meta(s):
        return f"{scanner.display_label(s)} · {scanner.fmt_age(s.idle_seconds)}"

    def _focus(self, session):
        """User-initiated terminal focus or navigation to an existing Codex chat.

        Runs on a daemon worker thread so the focus subprocess (10s worst-case
        timeout) never freezes the panel. Best-effort: a failure is reported to
        stderr and changes nothing -- it can only raise a window, never destroy.
        """
        def work():
            try:
                res = (focus.focus_codex(session.thread_id) if session.source == "Codex"
                       else focus.focus(session.pid))
            except Exception as e:   # never let a focus attempt crash the panel
                res = {"ok": False, "error": str(e)}
            if not res.get("ok"):
                print(f"[ARIS-Monitor] focus {session.source} failed: {res.get('error')}",
                      file=sys.stderr)
        threading.Thread(target=work, daemon=True).start()

    def _row(self, s):
        dot_c, txt_c, glyph, _ = STYLE.get(s.triage, (DIM, FG, "·", s.triage))
        row = tk.Frame(self.body, bg=BG, cursor="hand2")
        row.pack(fill="x", pady=1)

        dot = tk.Label(row, text=glyph, bg=BG, fg=dot_c, font=self._mono_b,
                       width=2, cursor="hand2")
        dot.pack(side="left")

        name = tk.Label(row, text=f"[{s.source}] {(s.name or '?')[:22]}", bg=BG, fg=txt_c,
                        font=self._mono, anchor="w", cursor="hand2")
        name.pack(side="left")

        widgets = [row, dot, name]

        # reason for needs_approval (and stalled) is the load-bearing detail
        if s.triage == scanner.NEEDS_APPROVAL and s.reason:
            reason = tk.Label(row, text=str(s.reason)[:26], bg=BG, fg="#ffb0b0",
                              font=self._small, anchor="w", cursor="hand2")
            reason.pack(side="left", padx=(6, 0))
            widgets.append(reason)

        m = tk.Label(row, text=self._meta(s), bg=BG, fg=DIM, font=self._small,
                     anchor="e", cursor="hand2")
        m.pack(side="right")
        widgets.append(m)

        # Click anywhere on the row -> raise that session's terminal (focus).
        for w in widgets:
            w.bind("<Button-1>", lambda e, session=s: self._focus(session))

        self._rows.append(row)
        self._ages.append(m)

    def run(self):
        self.root.mainloop()


def main():
    # Reuse the availability-check root: destroying a probe leaves pending
    # ThemeChanged events targeting a destroyed application on macOS Tk 8.5.
    try:
        root = tk.Tk()
    except tk.TclError as ex:
        print("[ARIS-Monitor] Tkinter unavailable (%s)." % ex)
        print("[ARIS-Monitor] Falling back to the read-only terminal ticker.")
        print("[ARIS-Monitor] Run:  python3 ticker.py")
        raise SystemExit(1)
    FloatWidget(root, window="--window" in sys.argv[1:]).run()


if __name__ == "__main__":
    main()
