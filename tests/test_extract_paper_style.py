"""Tests for tools/extract_paper_style.py prose extraction."""

import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "extract_paper_style.py"


def load_module():
    spec = importlib.util.spec_from_file_location("extract_paper_style", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


eps = load_module()


def test_full_document_keeps_sentences():
    prose = eps._strip_tex(r"""
\documentclass{article}
\begin{document}
This is the first sentence. This is the second sentence.
\end{document}
""")

    assert eps._sentence_stats(prose)["count"] == 2


def test_figure_removes_caption_and_keeps_surrounding_prose():
    prose = eps._strip_tex(r"""
\begin{document}
This sentence precedes the figure.
\begin{figure}
\begin{center}Hidden figure content.\end{center}
\caption{This caption should disappear.}
Hidden text after the nested environment.
\end{figure}
This sentence follows the figure.
\end{document}
""")

    assert prose.strip() == "This sentence precedes the figure. This sentence follows the figure."
    assert eps._sentence_stats(prose)["count"] == 2


def test_nested_prose_environments_keep_text():
    prose = eps._strip_tex(r"""
\begin{document}
\begin{abstract}This abstract describes the paper.\end{abstract}
\begin{itemize}
\item This is the first item.
\begin{enumerate}
\item This is a nested item.
\end{enumerate}
\end{itemize}
\begin{theorem}This theorem preserves the claim.\end{theorem}
\end{document}
""")

    assert prose.strip() == (
        "This abstract describes the paper. This is the first item. "
        "This is a nested item. This theorem preserves the claim."
    )
    assert eps._sentence_stats(prose)["count"] == 4

@pytest.mark.parametrize(
    "env, body, leaked",
    [
        ("comment", "Draft note that was cut. Another cut sentence.", "Draft note"),
        ("minted", "print('hello world. this is code.')", "hello world"),
        ("Verbatim", "Some literal text. More literal.", "literal text"),
        ("filecontents", "Generated file content. Not prose.", "Generated file"),
        ("alignat", "a &= b + c", "a &="),
        ("displaymath", "E = mc^2", "mc^2"),
        ("tabular", "Alpha & Beta", "Alpha"),
    ],
)
def test_nonprose_environments_do_not_count_as_prose(env, body, leaked):
    prose = eps._strip_tex(
        "\\begin{document}\n"
        "Real sentence here.\n"
        f"\\begin{{{env}}}\n{body}\n\\end{{{env}}}\n"
        "Final real sentence.\n"
        "\\end{document}\n"
    )

    assert leaked not in prose
    assert eps._sentence_stats(prose)["count"] == 2


def test_bracket_and_paren_math_become_mathexpr():
    prose = eps._strip_tex(
        r"\begin{document}Real sentence here. \[ E = mc^2 + \alpha\beta \] "
        r"The value \(x + y\) grows. Final real sentence.\end{document}"
    )

    assert "mc^2" not in prose
    assert "x + y" not in prose
    assert prose.count("MATHEXPR") == 2
    assert eps._sentence_stats(prose)["count"] == 3


def test_linebreak_spacing_before_display_math_preserves_prose():
    prose = eps._strip_tex(
        r"First sentence.\\[1ex] This paragraph must survive. \[ x = y \] Final sentence."
    )
    assert "This paragraph must survive." in prose
    assert "x = y" not in prose
