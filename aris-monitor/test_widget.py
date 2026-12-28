"""Run: python3 test_widget.py (requires a GUI session and Tk >= 8.6)."""
import subprocess
import sys
from pathlib import Path


def check():
    from dataclasses import replace
    from unittest.mock import patch
    import threading
    import widget

    assert widget.tk.TkVersion >= 8.6
    window = "--window" in sys.argv
    s = widget.scanner.Session(1, "Demo", "", "waiting", "needs_approval", "Test", 1, 0)
    checks = []

    original_after = widget.tk.Misc.after

    def main_thread_after(self, *args, **kwargs):
        assert threading.current_thread() is threading.main_thread()
        return original_after(self, *args, **kwargs)

    def scan_fixture():
        assert threading.current_thread() is not threading.main_thread()
        return [s]

    def run_briefly(self):
        def verify():
            try:
                root = self.root
                assert root.winfo_viewable() and root.winfo_height() > 40
                assert bool(root.overrideredirect()) != window
                assert root.attributes("-topmost")
                if not window and sys.platform == "darwin" and widget.tk.TkVersion >= 9:
                    assert root.attributes("-class") == "nspanel"
                    assert "nonactivatingpanel" in root.attributes("-stylemask")
                assert scan.call_count >= 2 and self._rows
                first = self._rows[0]
                self._render([replace(s, idle_seconds=10)])
                assert self._rows[0] is first and "10s" in self._ages[0]["text"]
                self._render([replace(s, pid=i) for i in range(7)])
                assert len(self._ages) == 7  # never fold an approval
                self._render([replace(s, pid=i, triage="idle_done") for i in range(7)])
                assert len(self._ages) == widget.MAX_VISIBLE
                self._rows[widget.MAX_VISIBLE].event_generate("<Button-1>")
                assert len(self._ages) == 7
                self._rows[widget.MAX_VISIBLE].event_generate("<Button-1>")
                assert len(self._ages) == widget.MAX_VISIBLE
                self._render([])
                assert self.header["bg"] == widget.HEADER_BG
                checks.append(True)
            finally:
                self._quit()

        self.root.after(800, verify)
        self.root.mainloop()

    with patch.object(widget.tk, "Tk", wraps=widget.tk.Tk) as create_root, \
         patch.object(widget.tk.Misc, "after", main_thread_after), \
         patch.object(widget.tk.Misc, "lift") as lift, \
         patch.object(widget.scanner, "scan", side_effect=scan_fixture) as scan, \
         patch.object(widget, "REFRESH_MS", 100), \
         patch.object(widget.FloatWidget, "run", run_briefly):
        widget.main()
        assert checks == [True] and create_root.call_count == 1
        lift.assert_not_called()


if __name__ == "__main__":
    if "--child" in sys.argv:
        check()
    else:
        for args in ([], ["--window"]):
            result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child", *args],
                                    capture_output=True, text=True, timeout=15)
            assert result.returncode == 0 and not result.stderr.strip(), result.stdout + result.stderr
        print("PASS: HUD, optional title bar, refresh, row reuse, approvals, folding and shutdown")
