"""The generated wiki index links to entity files without rewriting the notes."""

from tools import research_wiki as rw


def test_index_links_each_kind_to_its_file(tmp_path):
    rw.init_wiki(str(tmp_path))
    entries = [
        ("papers", "paper:p", "title: A [paper]\nyear: 2025", "A [paper] (2025)"),
        ("ideas", "idea:i", "title: A new idea", "A new idea"),
        ("experiments", "exp:e", "title: A pilot", "A pilot"),
        ("claims", "claim:c", "name: A claim\nstatus: drafted", "A claim [drafted]"),
    ]
    for folder, node_id, fields, _ in entries:
        page = tmp_path / folder / "entry.md"
        page.write_text(f"---\nnode_id: {node_id}\n{fields}\n---\n", encoding="utf-8")

    rw.rebuild_index(str(tmp_path))
    index = (tmp_path / "index.md").read_text(encoding="utf-8")
    for folder, node_id, _, label in entries:
        assert f"- [`{node_id}`]({folder}/entry.md) — {label}" in index


def test_rebuild_encodes_filenames_and_leaves_notes_alone(tmp_path):
    rw.init_wiki(str(tmp_path))
    page = tmp_path / "papers" / "研究 #1 (50%).md"
    page.write_text("Handwritten summary", encoding="utf-8")
    notes = tmp_path / "reading-notes.md"
    notes.write_text("My observations", encoding="utf-8")
    original = (page.read_bytes(), notes.read_bytes())

    rw.rebuild_index(str(tmp_path))
    index = (tmp_path / "index.md").read_text(encoding="utf-8")
    assert "[`研究 #1 (50%)`](papers/%E7%A0%94%E7%A9%B6%20%231%20%2850%25%29.md)" in index
    rw.rebuild_index(str(tmp_path))
    assert (tmp_path / "index.md").read_text(encoding="utf-8") == index
    assert (page.read_bytes(), notes.read_bytes()) == original
