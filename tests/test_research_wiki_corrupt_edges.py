"""Corrupt lines in graph/edges.jsonl must not crash the wiki readers.

edges.jsonl is append-only and may be hand-edited or left with a partial
write. The readers already skipped garbled (non-JSON) lines, but a line that
is valid JSON yet not an edge record -- a list, string, null, or an object
missing from/to/type -- crashed add_edge's dedup check (AttributeError on
.get) and rebuild_query_pack (TypeError/KeyError dereferencing the record).
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import research_wiki as rw  # noqa: E402

CORRUPT = (
    '{"from": "paper:x", "to": "paper:y", "type": "supports"}\n'
    "[1, 2]\n"
    '"hello"\n'
    "null\n"
    "42\n"
    '{"from": "paper:z"}\n'
    '{"from": "paper:a", "to": "paper:b", "type": 7}\n'
    "garbled{\n"
)


class TestCorruptEdges(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        rw.init_wiki(self.root)
        self.edges = Path(self.root) / "graph" / "edges.jsonl"
        self.edges.write_text(CORRUPT, encoding="utf-8")

    def test_add_edge_tolerates_corrupt_lines(self):
        # The corrupt {"from": "paper:a", ..., "type": 7} line is not a usable
        # record, so it must not count as a duplicate of the edge being added.
        rw.add_edge(self.root, "paper:a", "paper:b", "extends")
        lines = [l for l in self.edges.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertIn('"from": "paper:a"', lines[-1])
        self.assertIn('"type": "extends"', lines[-1])

    def test_add_edge_still_dedups_against_valid_records(self):
        rw.add_edge(self.root, "paper:x", "paper:y", "supports")
        lines = [l for l in self.edges.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), len(CORRUPT.strip().splitlines()))

    def test_rebuild_query_pack_tolerates_corrupt_lines(self):
        rw.rebuild_query_pack(self.root)
        pack = (Path(self.root) / "query_pack.md").read_text(encoding="utf-8")
        self.assertIn("paper:x --supports--> paper:y", pack)
        self.assertIn("(1 total)", pack)

    def test_get_stats_counts_only_usable_edges(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rw.get_stats(self.root)
        self.assertIn("Edges:       1", out.getvalue())


if __name__ == "__main__":
    unittest.main()
