"""Tests for site generation helpers."""

from pathlib import Path

from docgen.frontmatter import Document
from docgen.site import (
    _apply_callout_classes,
    _split_consecutive_blockquotes,
    add_pcb_tool_embed,
)


def test_split_consecutive_blockquotes_on_blank_line():
    src = "> A\n\n> B\n"
    assert _split_consecutive_blockquotes(src) == "> A\n<!-- -->\n> B"


def test_no_split_when_blockquote_lines_are_adjacent():
    src = "> A\n> B\n"
    assert _split_consecutive_blockquotes(src) == "> A\n> B"


def test_no_split_inside_code_fence():
    src = "```\n> A\n\n> B\n```\n"
    assert _split_consecutive_blockquotes(src) == "```\n> A\n\n> B\n```"


def test_apply_callout_classes_adds_note_class_and_icon():
    html = '<blockquote><p><strong>NOTE</strong><br />\nBody</p></blockquote>'
    out = _apply_callout_classes(html)
    assert 'class="callout-note"' in out
    assert '<span class="callout-icon" aria-hidden="true"></span>' in out
    assert '<strong>Note</strong>' in out


def test_apply_callout_classes_preserves_colon():
    html = '<blockquote><p><strong>WARNING:</strong> Body</p></blockquote>'
    out = _apply_callout_classes(html)
    assert 'class="callout-warning"' in out
    assert '<strong>Warning:</strong>' in out


def test_pcb_tool_embed_uses_part_number_and_precedes_document_sections():
    doc = Document(
        path=Path("Docs/Hardware/Control-Assembly/Assembly-Guide/IOBoard/Index.md"),
        frontmatter={"pcb_part_number": "HW-C2-PCB-IO-A"},
        body="",
        line_offset=0,
    )
    out = add_pcb_tool_embed("<h1>IO Board</h1><h2>Required materials</h2>", doc, "../../")

    assert '<section class="pcb-tool-embed">' in out
    assert 'src="../../Tools/PCB-Tool/pcb-tool.html#HW-C2-PCB-IO-A"' in out
    assert 'allowfullscreen' in out
    assert out.index("pcb-tool-embed") < out.index("Required materials")


def test_documents_without_pcb_part_number_are_unchanged():
    doc = Document(Path("Index.md"), {"doc_id": "OV-TEST"}, "", 0)
    assert add_pcb_tool_embed("<h1>Guide</h1>", doc, "./") == "<h1>Guide</h1>"
