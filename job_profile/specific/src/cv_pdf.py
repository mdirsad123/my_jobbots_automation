"""CV PDF in two templates: single-column and two-column. The font is scaled until it fits 2 pages."""

from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Frame, HRFlowable, Paragraph

from cv_markdown import CV, Section, inline_runs

MAX_PAGES = 2
SCALES = [round(1.10 - 0.02 * step, 2) for step in range(17)]  # 1.10 ... 0.78

NAVY, BLUE, TEAL = HexColor("#1A365D"), HexColor("#2C5AA0"), HexColor("#0F766E")
DARK, BODY, MUTED = HexColor("#0F172A"), HexColor("#1E293B"), HexColor("#64748B")
SIDEBAR_FILL, BORDER = HexColor("#F8FAFC"), HexColor("#CBD5E1")

PAGE_W, PAGE_H = A4
MARGIN = 26
SIDEBAR_W, GAP = 172, 12


class CVTooLongError(ValueError):
    """The CV does not fit two pages even with the smallest allowed font."""


def _fonts() -> tuple[str, str]:
    """Arial covers more characters (arrows, rupee sign); Helvetica is the built-in fallback."""
    if "CV" in pdfmetrics.getRegisteredFontNames():
        return "CV", "CV-Bold"
    folder = Path(r"C:\Windows\Fonts")
    files = {"CV": "arial.ttf", "CV-Bold": "arialbd.ttf", "CV-Italic": "ariali.ttf", "CV-BoldItalic": "arialbi.ttf"}
    if not all((folder / name).is_file() for name in files.values()):
        return "Helvetica", "Helvetica-Bold"
    for font, name in files.items():
        pdfmetrics.registerFont(TTFont(font, str(folder / name)))
    pdfmetrics.registerFontFamily("CV", normal="CV", bold="CV-Bold", italic="CV-Italic", boldItalic="CV-BoldItalic")
    return "CV", "CV-Bold"


def _styles(scale: float, two_column: bool) -> dict[str, ParagraphStyle]:
    regular, bold = _fonts()

    def style(size: float, color=BODY, font: str = regular, before: float = 0, after: float = 1.2, **extra):
        return ParagraphStyle("cv", fontName=font, fontSize=size * scale, leading=size * scale * 1.22, textColor=color,
                              spaceBefore=before * scale, spaceAfter=after * scale, **extra)

    accent = TEAL if two_column else BLUE
    styles = {
        "name": style(18, NAVY, bold, after=2, alignment=1),
        "headline": style(10.5, accent, bold, after=2, alignment=1),
        "contact": style(8.8, MUTED, after=3, alignment=1),
        "section": style(11, NAVY, bold, before=5, after=0),
        "subheading": style(9.7, DARK, bold, before=3, after=1),
        "meta": style(8.6, MUTED, after=1.5),
        "label": style(9, accent, bold, before=1, after=1),
        "bullet": style(9, leftIndent=10 * scale, firstLineIndent=-8 * scale, after=1),
        "category": style(9, after=1.5),
        "body": style(9, after=1.5),
        "side_section": style(10.3, TEAL, bold, before=5, after=0),
        "side_text": style(8.5, after=2.5),
        "side_title": style(8.8, DARK, bold, before=2, after=0.5),
    }
    if not two_column:  # white on navy project/employer bars, as in the original single-column template
        styles["subheading"] = style(9.5, white, bold, before=4, after=2, backColor=NAVY, leftIndent=3,
                                     rightIndent=3, borderPadding=(1.5, 0, 2, 0))
    return styles


def _markup(text: str, link_color) -> str:
    parts = []
    for run in inline_runs(text):
        value = escape(run.text)
        if run.url:
            value = f'<a href={quoteattr(run.url)} color="{link_color.hexval().replace("0x", "#")}"><u>{value}</u></a>'
        elif run.bold:
            value = f"<b>{value}</b>"
        elif run.italic:
            value = f"<i>{value}</i>"
        parts.append(value)
    return "".join(parts)


def _rule(scale: float) -> HRFlowable:
    return HRFlowable(width="100%", thickness=0.7, color=BORDER, spaceBefore=1 * scale, spaceAfter=2.5 * scale)


def _section_items(section: Section, styles: dict, scale: float, accent) -> list:
    """(flowable, keep_with_next)"""
    items = [(Paragraph(escape(section.title.upper()), styles["section"]), True), (_rule(scale), True)]
    for block in section.blocks:
        prefix = "• " if block.kind == "bullet" else ""
        text = escape(block.text) if block.kind == "subheading" else _markup(block.text, accent)
        items.append((Paragraph(prefix + text, styles[block.kind]), block.kind in ("subheading", "label", "meta")))
    return items


def _sidebar_items(section: Section, styles: dict, scale: float) -> list:
    items = [(Paragraph(escape(section.title.upper()), styles["side_section"]), True), (_rule(scale), True)]
    for block in section.blocks:
        runs = inline_runs(block.text)
        if block.kind == "category" and runs[0].bold:
            title = runs[0].text.strip().rstrip(":")
            rest = "".join(run.text for run in runs[1:]).strip().lstrip("—–-: ")
            if title.casefold() != section.title.casefold():
                items.append((Paragraph(escape(title), styles["side_title"]), True))
            items.append((Paragraph(escape(rest.replace(" | ", ", ")), styles["side_text"]), False))
        else:
            items.append((Paragraph(_markup(block.text, TEAL), styles["side_text"]), False))
    return items


def _fill(frame: Frame, items: list, canvas: Canvas) -> None:
    """Move items into the frame until it is full. A heading never stays alone at the bottom."""
    width = frame._aW
    while items:
        group = 1
        while group < len(items) and items[group - 1][1]:
            group += 1
        needed = sum(flowable.wrapOn(canvas, width, 10_000)[1] + flowable.getSpaceBefore() + flowable.getSpaceAfter()
                     for flowable, _keep in items[:group])
        if needed > frame._y - frame._y1p and not frame._atTop:
            return
        for flowable, _keep in items[:group]:
            if not frame.add(flowable, canvas):
                raise CVTooLongError("One CV paragraph is longer than a page")
        del items[:group]


def _frame(x: float, y: float, width: float, height: float, padding: float = 0) -> Frame:
    return Frame(x, y, width, height, leftPadding=padding, rightPadding=padding, topPadding=0, bottomPadding=0)


def _render(cv: CV, template: str, scale: float, for_word: bool = False) -> tuple[bytes, int]:
    """for_word: Word keeps the left column on page 2 and sets text slightly taller, so plan for both."""
    two_column = template == "two-column"
    accent = TEAL if two_column else BLUE
    styles = _styles(scale, two_column)
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=A4)
    canvas.setTitle(f"{cv.name} - CV")
    canvas.setAuthor(cv.name)

    main, sidebar = [], []
    for section in cv.sections:
        if two_column and section.in_sidebar:
            sidebar += _sidebar_items(section, styles, scale)
        else:
            main += _section_items(section, styles, scale, accent)

    width = PAGE_W - 2 * MARGIN
    top = PAGE_H - MARGIN
    header = _frame(MARGIN, MARGIN, width, top - MARGIN)
    _fill(header, [(Paragraph(escape(cv.name), styles["name"]), False),
                   (Paragraph(escape(cv.headline), styles["headline"]), False),
                   (Paragraph(_markup(cv.contact, accent), styles["contact"]), False),
                   (_rule(scale), False)], canvas)
    top = header._y - 2

    pages = 0
    bottom = MARGIN + (50 if for_word else 0)
    while main or sidebar:
        pages += 1
        if pages > 6:
            break
        height = top - bottom
        if sidebar or (for_word and two_column):
            # Measured first because the background must be painted under the text; text order
            # in the file stays main column first, which is what ATS parsers should read first.
            canvas.setFillColor(SIDEBAR_FILL)
            canvas.setStrokeColor(BORDER)
            canvas.rect(MARGIN, bottom, SIDEBAR_W, height, stroke=1, fill=1)
            _fill(_frame(MARGIN + SIDEBAR_W + GAP, bottom, width - SIDEBAR_W - GAP, height), main, canvas)
            _fill(_frame(MARGIN, bottom + 3, SIDEBAR_W, height - 4, padding=7), sidebar, canvas)
        else:
            _fill(_frame(MARGIN, bottom, width, height), main, canvas)
        canvas.showPage()
        top = PAGE_H - MARGIN
    canvas.save()
    return buffer.getvalue(), pages


def _fit(cv: CV, template: str, for_word: bool) -> tuple[float, bytes]:
    for scale in SCALES:
        data, pages = _render(cv, template, scale, for_word)
        if pages <= MAX_PAGES:
            return scale, data
    raise CVTooLongError(f"CV needs {pages} pages at the smallest font; the limit is {MAX_PAGES}. Shorten it.")


def build_pdf(cv: CV, path: Path, template: str) -> float:
    """Write the PDF with the largest font that fits two pages; return the scale used."""
    scale, data = _fit(cv, template, for_word=False)
    path.write_bytes(data)
    return scale


def word_scale(cv: CV, template: str) -> float:
    """The font scale with which the Word file stays within two pages."""
    return _fit(cv, template, for_word=True)[0]
