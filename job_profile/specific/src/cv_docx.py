"""CV Word file in the same two templates as cv_pdf.py."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor

from cv_markdown import CV, Run, Section, inline_runs

NAVY, BLUE, TEAL, DARK, BODY, MUTED, WHITE = (
    "1A365D", "2C5AA0", "0F766E", "0F172A", "1E293B", "64748B", "FFFFFF")
FONT = "Arial"


def _run(parent, text: str, size: float, color: str, bold: bool = False, italic: bool = False) -> None:
    run = parent.add_run(text)
    run.font.name, run.font.size, run.bold, run.italic = FONT, Pt(size), bold, italic
    run.font.color.rgb = RGBColor.from_string(color)


def _link(paragraph, run: Run, size: float, color: str) -> None:
    relation = paragraph.part.relate_to(run.url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), relation)
    _run(paragraph, run.text, size, color)
    element = paragraph.runs[-1]._r
    paragraph.runs[-1].underline = True
    link.append(element)
    paragraph._p.append(link)


class Writer:
    def __init__(self, scale: float, accent: str, in_table: bool) -> None:
        self.scale, self.accent = scale, accent
        # Inside a table Word applies "keep with next" to the whole row and moves it to page 2.
        self.keep = not in_table

    def paragraph(self, container, text: str | list[Run], size: float, color: str = BODY, *, bold: bool = False,
                  before: float = 0, after: float = 1.2, center: bool = False, style: str | None = None):
        paragraph = container.add_paragraph(style=style)
        size = round(size * self.scale * 2) / 2  # Word sizes are in half points
        layout = paragraph.paragraph_format
        layout.space_before, layout.space_after = Pt(before * self.scale), Pt(after * self.scale)
        layout.line_spacing = Pt(size * 1.2)
        if center:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in [Run(text)] if isinstance(text, str) else text:
            if run.url:
                _link(paragraph, run, size, self.accent)
            else:
                _run(paragraph, run.text, size, color, bold or run.bold, run.italic)
        return paragraph

    def heading(self, container, text: str, size: float, color: str) -> None:
        paragraph = self.paragraph(container, text.upper(), size, color, bold=True, before=5, after=2)
        paragraph.paragraph_format.keep_with_next = self.keep
        paragraph._p.get_or_add_pPr().append(parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="CBD5E1"/></w:pBdr>'))

    def section(self, container, section: Section, banner: bool) -> None:
        self.heading(container, section.title, 11, NAVY)
        for block in section.blocks:
            if block.kind == "subheading":
                paragraph = self.paragraph(container, block.text, 9.5, WHITE if banner else DARK, bold=True,
                                           before=3, after=1.5)
                paragraph.paragraph_format.keep_with_next = self.keep
                if banner:
                    paragraph._p.get_or_add_pPr().append(
                        parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{NAVY}"/>'))
            elif block.kind == "meta":
                self.paragraph(container, inline_runs(block.text), 8.6, MUTED, after=1.5)
            elif block.kind == "label":
                self.paragraph(container, block.text, 9, self.accent, bold=True, before=1)
            elif block.kind == "bullet":
                paragraph = self.paragraph(container, inline_runs(block.text), 9, after=1, style="List Bullet")
                paragraph.paragraph_format.left_indent = Pt(12)
                paragraph.paragraph_format.first_line_indent = Pt(-9)
            else:
                self.paragraph(container, inline_runs(block.text), 9, after=1.5)

    def sidebar(self, container, section: Section) -> None:
        self.heading(container, section.title, 10.3, TEAL)
        for block in section.blocks:
            runs = inline_runs(block.text)
            if block.kind == "category" and runs[0].bold:
                title = runs[0].text.strip().rstrip(":")
                rest = "".join(run.text for run in runs[1:]).strip().lstrip("—–-: ")
                if title.casefold() != section.title.casefold():
                    self.paragraph(container, title, 8.8, DARK, bold=True, before=2, after=0.5)
                self.paragraph(container, rest.replace(" | ", ", "), 8.5, after=2.5)
            else:
                self.paragraph(container, runs, 8.5, after=2.5)


def build_docx(cv: CV, path: Path, template: str, scale: float) -> None:
    two_column = template == "two-column"
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.left_margin = page.right_margin = Pt(26)
    page.top_margin = page.bottom_margin = Pt(24)
    document.core_properties.author = cv.name
    document.core_properties.title = f"{cv.name} - CV"

    writer = Writer(scale, TEAL if two_column else BLUE, in_table=two_column)
    writer.paragraph(document, cv.name, 18, NAVY, bold=True, after=2, center=True)
    writer.paragraph(document, cv.headline, 10.5, writer.accent, bold=True, after=2, center=True)
    writer.paragraph(document, inline_runs(cv.contact), 8.8, MUTED, after=3, center=True)

    if not two_column:
        for section in cv.sections:
            writer.section(document, section, banner=True)
        document.save(path)
        return

    table = document.add_table(rows=1, cols=2)
    table.alignment, table.autofit = WD_TABLE_ALIGNMENT.CENTER, False
    left, right = table.rows[0].cells
    for cell, width in ((left, 176), (right, 367)):
        cell.width = Pt(width)
    left._tc.get_or_add_tcPr().append(
        parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F8FAFC"/>'))
    for section in cv.sections:
        if section.in_sidebar:
            writer.sidebar(left, section)
        else:
            writer.section(right, section, banner=False)
    for cell in (left, right):  # a new cell starts with one empty paragraph
        first = cell.paragraphs[0]
        if not first.text and len(cell.paragraphs) > 1:
            first._p.getparent().remove(first._p)
    # Word always needs a paragraph after a table; make it too small to start a new page.
    writer.paragraph(document, "", 1, after=0)
    document.save(path)
