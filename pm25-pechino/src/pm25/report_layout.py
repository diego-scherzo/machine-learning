"""Lay out the Markdown reports as PDFs."""

from dataclasses import replace
from html import escape
from itertools import takewhile
from os import getenv
from pathlib import Path
from re import match, search

from fpdf import FPDF, FontFace, TextStyle
from fpdf.html import HTML2FPDF
from fpdf.outline import OutlineSection
from markdown_it import MarkdownIt
from markdown_it.token import Token

from pm25.config import CoverConfig
from pm25.plot_style import INK, MUTED_INK, NAVY, PANEL, PAPER, RULE
from pm25.report_code import CODE_FONT, register_code_font, render_code


REPORT_FONT = "Times New Roman"
HEADER_BAND = "#E8EFF7"
CONTENTS_TITLE = "Indice"
BODY_SIZE = 12
FIRST_LINE_INDENT = 5
TABLE_SIZE = 10.5
TABLE_TEXT = FontFace(family=REPORT_FONT, emphasis="", color=INK, size_pt=TABLE_SIZE)
TABLE_HEADING = TABLE_TEXT.replace(emphasis="B", color=NAVY)
INLINE_CODE = FontFace(family=CODE_FONT, size_pt=9.6, color=NAVY)
CAPTION_TEXT = TextStyle(font_size_pt=10.5, color=MUTED_INK, t_margin=1.6, b_margin=1)
CAPTION_LINE_HEIGHT = 1.2
FIGURE_GAP = 2
MIN_FIGURE_SCALE = .92
HEADING_ROOM = {"h1": 72, "h2": 57, "h3": 52}


class ReportHTML(HTML2FPDF):
    TABLE_LINE_HEIGHT = 1.16
    keep_tables = False

    def _ln(self, h: float | None = None) -> None:
        # HTML2FPDF uses this hook for the spaces around tables.
        self.pdf.ln(h=1.6 if h is None else h)

    def handle_starttag(self, tag, attrs) -> None:
        attributes = dict(attrs)
        if tag == "report-code":
            self._end_paragraph()
            render_code(self.pdf, attributes["source"], attributes["language"], attributes["label"])
        if tag == "img" and (figure_room := attributes.get("data-figure-room")):
            self._end_paragraph()
            room = float(figure_room)
            height = float(attributes["height"].removesuffix("pt"))
            width = float(attributes["width"].removesuffix("pt"))
            available = (self.pdf.page_break_trigger - self.pdf.get_y()) * self.pdf.k
            scale = min(1, (available - room + height) / height)
            if scale < MIN_FIGURE_SCALE:
                self.pdf.add_page()
            elif scale < 1:
                # Use the remaining space when the figure needs only a small reduction.
                width, height = width * scale, height * scale
                attributes["width"] = f"{width:.2f}pt"
                attributes["height"] = f"{height:.2f}pt"
            if self.pdf.get_y() > self.pdf.t_margin:
                self.pdf.ln(FIGURE_GAP)
            self.pdf.set_x(self.pdf.l_margin + (self.pdf.epw - width / self.pdf.k) / 2)
            super().handle_starttag(tag, list(attributes.items()))
            self.pdf.set_x(self.pdf.l_margin)
            return
        if tag in HEADING_ROOM:
            self._end_paragraph()
            room = float(attributes.get("data-heading-room", HEADING_ROOM[tag]))
            if "data-page-start" in attributes or self.pdf.will_page_break(room / self.pdf.k):
                self.pdf.add_page()
        if tag == "p" and "data-caption" in attributes:
            paragraph_style = self.tag_styles["p"]
            self.tag_styles["p"] = CAPTION_TEXT
            super().handle_starttag(tag, attrs)
            self.tag_styles["p"] = paragraph_style
            return
        if tag == "p" and "data-prose" in attributes:
            super().handle_starttag(tag, [*attrs, ("align", "J")])
            self._paragraph.first_line_indent = FIRST_LINE_INDENT
            return
        if tag == "table":
            self.font_size_pt = TABLE_SIZE
        if tag == "tr":
            # FPDF captures the table's base font when adding its first row.
            with self.pdf.use_font_face(TABLE_TEXT):
                super().handle_starttag(tag, attrs)
            return
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "table":
            with self.pdf.use_font_face(TABLE_TEXT):
                if self.keep_tables:
                    self._start_table_on_one_page()
                super().handle_endtag(tag)
            self.font_size_pt = self.tag_styles["p"].size_pt or BODY_SIZE
            return
        super().handle_endtag(tag)

    def _start_table_on_one_page(self) -> None:
        """Move a table to the next page when a trial rendering shows that it would be split."""
        with self.pdf.offset_rendering() as trial:
            self.table.render()
        if trial.page_break_triggered:
            self.pdf.add_page()


class ReportPDF(FPDF):
    HTML2FPDF_CLASS = ReportHTML

    def footer(self) -> None:
        page_label = self.pages[self.page_no()].get_page_label()
        if page_label is None or page_label.get_style() is None:
            return
        self.set_y(-16)
        with self.local_context(fill_color=RULE):
            self.rect(self.l_margin, self.get_y(), self.epw, .18, style="F")
        self.set_font(REPORT_FONT, size=9.5)
        self.set_text_color(MUTED_INK)
        self.cell(w=0, h=8, text=str(page_label), align="R")


def contents_heading(pdf: FPDF, *, continued: bool = False) -> None:
    """Draw the title and page-column heading on each contents page."""
    pdf.set_x(pdf.l_margin)
    pdf.set_font(REPORT_FONT, style="B", size=24 if not continued else 17)
    pdf.set_text_color(NAVY)
    title = f"{CONTENTS_TITLE} (continua)" if continued else CONTENTS_TITLE
    pdf.cell(w=0, h=12, text=title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(RULE)
    pdf.line(pdf.l_margin, pdf.get_y() + 1.5, pdf.w - pdf.r_margin, pdf.get_y() + 1.5)
    pdf.ln(3)
    pdf.set_font(REPORT_FONT, size=10)
    pdf.set_text_color(MUTED_INK)
    pdf.cell(w=0, h=6, text="Pagina", align="R", new_x="LMARGIN", new_y="NEXT")


def render_contents(pdf: FPDF, outline: list[OutlineSection]) -> None:
    """Draw a linked, hierarchical index without shrinking it to a fixed page count."""
    items = [
        item for item in outline
        if item.level <= 1 or (item.level == 2 and match(r"^\d+\.\d+", item.name))
    ]
    right = pdf.w - pdf.r_margin
    contents_page = 1
    line_height = 5.5
    contents_heading(pdf)
    for index, item in enumerate(items):
        chapter = item.level == 0
        left = pdf.l_margin + 6 * item.level
        number, separator, title = item.name.partition(" ")
        if not separator or not match(r"^\d+(?:\.\d+)*\.?$", number):
            number, title = "", item.name
        title_left = left + (12 if number else 0)
        title_width = right - title_left - 13
        pdf.set_font(REPORT_FONT, "B" if chapter else "", size=12 if chapter else 11)
        lines = pdf.multi_cell(w=title_width, h=line_height, text=title, dry_run=True, output="LINES")
        gap = 2 if chapter and index else .7
        height = len(lines) * line_height
        children = takewhile(lambda following: following.level > item.level, items[index + 1:index + 3])
        opening_room = sum(line_height + .7 for _ in children)
        if pdf.will_page_break(gap + height + opening_room):
            contents_page += 1
            pdf.add_page(label_style="r", label_prefix="", label_start=contents_page)
            contents_heading(pdf, continued=True)
            pdf.set_font(REPORT_FONT, "B" if chapter else "", size=12 if chapter else 11)
            gap = .7
        y = pdf.get_y() + gap
        pdf.set_text_color(NAVY if chapter else INK)
        if number:
            pdf.set_xy(left, y)
            pdf.cell(w=12, h=line_height, text=number)
        for offset, line in enumerate(lines):
            pdf.set_xy(title_left, y + offset * line_height)
            pdf.cell(w=title_width, h=line_height, text=line)
        page = pdf.pages[item.page_number]
        top = item.dest.top
        destination_y = (page.dimensions()[1] - top) / pdf.k if top is not None else 0
        label = page.get_label()
        dots_start = title_left + pdf.c_margin + pdf.get_string_width(lines[-1]) + 2
        dots_end = right - pdf.c_margin - pdf.get_string_width(label) - 2
        last_y = y + height - line_height
        if dots_start < dots_end:
            with pdf.local_context(draw_color=MUTED_INK, line_width=.15, dash_pattern=(.22, .9, 0)):
                baseline = last_y + line_height * .72
                pdf.line(dots_start, baseline, dots_end, baseline)
        pdf.set_xy(right - 12, last_y)
        pdf.cell(w=12, h=line_height, text=label, align="R")
        link = pdf.add_link(page=item.page_number, y=destination_y)
        pdf.link(left, y, right - left, height, link)
        pdf.set_xy(pdf.l_margin, y + height)


def register_report_font(pdf: FPDF, font_dir: Path | None) -> None:
    """Use installed Times New Roman files without adding font binaries to the project."""
    if font_dir is None:
        font_dirs = [
            Path.home() / "Library" / "Fonts",
            Path("/System/Library/Fonts/Supplemental"),
            Path("/Library/Fonts/Microsoft"),
            Path("/Library/Fonts"),
            Path("/usr/share/fonts/truetype/msttcorefonts"),
        ]
        if windows_dir := getenv("WINDIR"):
            font_dirs.insert(0, Path(windows_dir) / "Fonts")
    else:
        font_dirs = [font_dir]

    filenames = {
        "": ("times.ttf", "Times New Roman.ttf", "Times_New_Roman.ttf"),
        "B": ("timesbd.ttf", "Times New Roman Bold.ttf", "Times_New_Roman_Bold.ttf"),
        "I": ("timesi.ttf", "Times New Roman Italic.ttf", "Times_New_Roman_Italic.ttf"),
        "BI": ("timesbi.ttf", "Times New Roman Bold Italic.ttf", "Times_New_Roman_Bold_Italic.ttf"),
    }
    for folder in font_dirs:
        matches = {}
        for style, names in filenames.items():
            match = next((folder / name for name in names if (folder / name).is_file()), None)
            if match is None:
                break
            matches[style] = match
        if len(matches) == len(filenames):
            for style, path in matches.items():
                pdf.add_font(REPORT_FONT, style=style, fname=path)
            return
    raise ValueError("Times New Roman font files were not found. Set report.font_dir in config.toml.")


def add_cover(pdf: ReportPDF, cover: CoverConfig) -> None:
    """Lay out the university mark, title, course, and academic year."""
    pdf.set_margins(left=25, top=25, right=25)
    pdf.add_page(label_prefix="Frontespizio")
    # The logo is not versioned: without the file the cover names the university in text.
    if cover.logo.is_file():
        pdf.image(cover.logo, x="C", y=30, w=108, alt_text=cover.university)
    else:
        pdf.set_y(40)
        pdf.set_text_color(NAVY)
        pdf.set_font(REPORT_FONT, style="B", size=16)
        pdf.multi_cell(w=0, h=8, text=cover.university, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(83)
    pdf.set_text_color(NAVY)
    pdf.set_font(REPORT_FONT, size=19)
    pdf.cell(w=0, h=9, text=cover.course, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(RULE)
    pdf.line(pdf.w / 2 - 24, 102, pdf.w / 2 + 24, 102)

    pdf.set_y(119)
    pdf.set_font(REPORT_FONT, size=13)
    pdf.cell(w=0, h=7, text=cover.document_type, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font(REPORT_FONT, style="B", size=32)
    pdf.multi_cell(w=0, h=13, text=cover.title, align="C", new_x="LMARGIN", new_y="NEXT")

    if cover.subtitle:
        pdf.ln(6)
        pdf.set_font(REPORT_FONT, size=14)
        pdf.set_text_color(INK)
        pdf.multi_cell(w=0, h=7, text=cover.subtitle, align="C", new_x="LMARGIN", new_y="NEXT")

    if cover.authors:
        pdf.ln(15)
        pdf.set_font(REPORT_FONT, size=13)
        pdf.multi_cell(w=0, h=6, text="\n".join(cover.authors), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(max(248, pdf.get_y() + 10))
    pdf.set_text_color(NAVY)
    pdf.set_font(REPORT_FONT, size=13)
    pdf.cell(w=0, h=7, text=cover.academic_year, align="C")


def add_contents(pdf: ReportPDF) -> None:
    """Reserve at least one Roman-numbered page before the main text."""
    pdf.add_page(label_style="r", label_prefix="", label_start=1)
    pdf.insert_toc_placeholder(render_contents, allow_extra_pages=True)
    pdf.set_page_label(label_style="D", label_prefix="", label_start=1)


def style_tables(tokens: list[Token], pdf: ReportPDF) -> None:
    """Align columns and size them to their content in the table font."""
    header_cells: list[Token] = []
    preferred: list[float] = []
    minimum: list[float] = []
    in_header = False
    with pdf.use_font_face(TABLE_TEXT):
        for index, token in enumerate(tokens):
            match token.type:
                case "table_open":
                    token.attrSet("cellpadding", "0.95")
                    token.attrSet("align", "left")
                    header_cells, preferred, minimum = [], [], []
                    row_number = 0
                case "thead_open":
                    in_header = True
                case "thead_close":
                    in_header = False
                case "tr_open":
                    column = 0
                    if in_header:
                        token.attrSet("bgcolor", HEADER_BAND)
                    else:
                        token.attrSet("bgcolor", PANEL if row_number % 2 else PAPER)
                    row_number += 1
                case "th_open" | "td_open":
                    alignment = token.attrGet("style") or "text-align:left"
                    token.attrSet("align", alignment.removeprefix("text-align:").strip())
                    inline = tokens[index + 1]
                    children = inline.children or []
                    code_cell = len(children) == 1 and children[0].type == "code_inline"
                    content = children[0].content if code_cell else inline.content
                    face = INLINE_CODE if code_cell else (TABLE_HEADING if in_header else TABLE_TEXT)
                    with pdf.use_font_face(face):
                        width = pdf.get_string_width(content) + 3.4
                        word_width = max(map(pdf.get_string_width, content.split()), default=0) + 3.4
                    if in_header:
                        header_cells.append(token)
                        preferred.append(min(32, width))
                        minimum.append(word_width)
                    else:
                        preferred[column] = max(preferred[column], min(pdf.epw * .68, width))
                        minimum[column] = max(minimum[column], word_width)
                    column += 1
                case "table_close":
                    widths = [max(target, floor) for target, floor in zip(preferred, minimum, strict=True)]
                    if sum(minimum) < pdf.epw < sum(widths):
                        fraction = (pdf.epw - sum(minimum)) / (sum(widths) - sum(minimum))
                        widths = [floor + fraction * (target - floor)
                                  for target, floor in zip(widths, minimum, strict=True)]
                    total = sum(widths)
                    for cell, width in zip(header_cells, widths, strict=True):
                        cell.attrSet("width", f"{width * 100 / total:.3f}%")


def keep_headings_with_tables(tokens: list[Token]) -> None:
    """Reserve room under a heading that opens directly on a table, so both start on the same page."""
    for index, token in enumerate(tokens):
        if token.type != "heading_open" or index + 3 >= len(tokens) or tokens[index + 3].type != "table_open":
            continue
        rows = 0
        for following in tokens[index + 3:]:
            if following.type == "table_close":
                break
            rows += following.type == "tr_open"
        token.attrSet("data-heading-room", str(40 + 20 * rows))


def style_figure(tokens: list[Token], index: int, pdf: ReportPDF) -> None:
    """Reserve room for the figure and the caption that follows it."""
    figure = tokens[index]
    match = search(r'data-chart-height="(\d+)"', figure.content)
    if match is None:
        return
    room = int(match[1]) + FIGURE_GAP * pdf.k
    caption = tokens[index + 2] if index + 2 < len(tokens) else None
    if caption and caption.type == "inline" and caption.content.startswith("**Figura "):
        text = "".join(child.content for child in caption.children or [])
        line_height = CAPTION_TEXT.size_pt * CAPTION_LINE_HEIGHT
        with pdf.use_font_face(CAPTION_TEXT):
            lines = pdf.multi_cell(w=pdf.epw, h=line_height / pdf.k, text=text, dry_run=True, output="LINES")
        room += line_height * len(lines) + 9
    figure.content = figure.content.replace("data-chart-height=", f'data-figure-room="{room:.2f}" data-chart-height=', 1)
    if index >= 3 and tokens[index - 3].type == "heading_open":
        tokens[index - 3].attrSet("data-heading-room", f"{room + 40:.2f}")


def upright_emphasis(children: list[Token]) -> None:
    """Keep italics only for symbols such as t or k, and set longer emphasized text upright."""
    opened: Token | None = None
    text = ""
    for child in children:
        if child.type == "em_open":
            opened, text = child, ""
        elif child.type == "em_close" and opened is not None:
            if len(text.strip()) > 2:
                opened.hidden = child.hidden = True
            opened = None
        elif opened is not None:
            text += child.content


def mark_chapter_breaks(tokens: list[Token], *, numbered_chapters: bool) -> None:
    """Open each chapter on a new page and let each part introduce its first chapter."""
    first_in_part = True
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        if token.tag == "h1":
            if index:
                token.attrSet("data-page-start", "")
            first_in_part = True
        elif numbered_chapters and token.tag == "h2" and match(r"^\d+\.\s", tokens[index + 1].content):
            if not first_in_part:
                token.attrSet("data-page-start", "")
            first_in_part = False


def write_report_pdf(
    markdown: str, destination: Path, *, cover: CoverConfig | None, font_dir: Path | None, extended: bool,
    numbered_chapters: bool = False, prose_size: float = BODY_SIZE, prose_line_height: float = 1.34,
    keep_tables: bool = False,
) -> None:
    """Render a report edition to the supplied staging path."""
    pdf = ReportPDF(format="A4")
    pdf.HTML2FPDF_CLASS = type("ConfiguredReportHTML", (ReportHTML,), {"keep_tables": keep_tables})
    register_report_font(pdf, font_dir)
    register_code_font(pdf)
    pdf.set_lang("it-IT")
    pdf.set_auto_page_break(auto=True, margin=22)
    if cover is not None:
        pdf.set_title(" ".join(cover.title.splitlines()))
        pdf.set_subject(cover.course)
        if cover.authors:
            pdf.set_author(", ".join(cover.authors))
        cover = replace(cover, document_type="Relazione estesa di progetto") if extended else cover
        add_cover(pdf, cover)
    pdf.set_margins(left=28, top=24, right=25)
    add_contents(pdf)
    pdf.set_font(REPORT_FONT, size=prose_size)
    pdf.set_text_color(INK)
    pdf.set_draw_color(RULE)
    pdf.set_line_width(0.18)

    parser = MarkdownIt("commonmark").enable("table")
    tokens = parser.parse(markdown)
    style_tables(tokens, pdf)
    if keep_tables:
        keep_headings_with_tables(tokens)
    mark_chapter_breaks(tokens, numbered_chapters=numbered_chapters)
    for token in tokens:
        if token.type == "inline":
            upright_emphasis(token.children or [])
    for index, token in enumerate(tokens):
        match token.type:
            case "paragraph_open":
                if tokens[index + 1].content.startswith("**Figura "):
                    token.attrSet("data-caption", "")
                    token.attrSet("line-height", str(CAPTION_LINE_HEIGHT))
                else:
                    token.attrSet("line-height", str(prose_line_height))
                    text = tokens[index + 1].content.strip()
                    if token.level == 0 and not (text.startswith("*") and text.endswith("*")):
                        token.attrSet("data-prose", "")
            case "html_block" if token.content.startswith("<img "):
                style_figure(tokens, index, pdf)
            case "fence":
                language, _, label = token.info.strip().partition(" ")
                token.type = "html_block"
                token.content = (
                    f'<report-code source="{escape(token.content)}" language="{escape(language)}" '
                    f'label="{escape(label.strip() or language or "Codice")}"></report-code>'
                )
    html = parser.renderer.render(tokens, parser.options, {})
    pdf.write_html(
        html,
        font_family=REPORT_FONT,
        tag_styles={
            "p": TextStyle(color=INK, font_size_pt=prose_size if prose_size != BODY_SIZE else None, t_margin=1.8),
            "h1": TextStyle(color=NAVY, font_style="B", font_size_pt=19, t_margin=6, b_margin=.2),
            "h2": TextStyle(color=NAVY, font_style="B", font_size_pt=14, t_margin=4.2, b_margin=.18),
            "h3": TextStyle(color=NAVY, font_style="B", font_size_pt=12.5, t_margin=3.4, b_margin=.12),
            "a": FontFace(color=NAVY, emphasis="U"),
            "code": INLINE_CODE,
            "pre": TextStyle(font_family=CODE_FONT, font_size_pt=8.8, color=INK, t_margin=2.8, b_margin=1.5),
        },
    )
    pdf.output(destination)
