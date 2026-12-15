"""Draw source excerpts with Python syntax colors and page-aware wrapping."""

import keyword
import tokenize
from io import StringIO
from itertools import groupby
from pathlib import Path

from fpdf import FPDF
from matplotlib import get_data_path

from pm25.plot_style import AMBER, BLUE, INK, MUTED_INK, NAVY, PANEL, RULE


CODE_FONT = "DejaVu Sans Mono"
CODE_SIZE = 8.8
CODE_FACE = {"font_family": CODE_FONT, "font_style": "", "font_size_pt": CODE_SIZE}
STRING_COLOR = "#205F53"
TOKEN_COLORS = {
    tokenize.STRING: STRING_COLOR,
    tokenize.FSTRING_START: STRING_COLOR,
    tokenize.FSTRING_MIDDLE: STRING_COLOR,
    tokenize.FSTRING_END: STRING_COLOR,
    tokenize.NUMBER: AMBER,
    tokenize.COMMENT: MUTED_INK,
}


def register_code_font(pdf: FPDF) -> None:
    directory = Path(get_data_path()) / "fonts" / "ttf"
    for style, suffix in (("", ""), ("B", "-Bold"), ("I", "-Oblique"), ("BI", "-BoldOblique")):
        pdf.add_font(CODE_FONT, style=style, fname=directory / f"DejaVuSansMono{suffix}.ttf")


def code_rows(source: str, language: str, columns: int) -> list[tuple[str, list[str]]]:
    """Keep lexical colors attached to their characters when wrapping."""
    source = source.expandtabs(4).rstrip("\n")
    lines = source.split("\n")
    colors = [[INK] * len(line) for line in lines]
    try:
        tokens = list(tokenize.generate_tokens(StringIO(source).readline)) if language == "python" else []
    except (tokenize.TokenError, IndentationError):
        tokens = []
    for token in tokens:
        color = TOKEN_COLORS.get(token.type)
        if token.type == tokenize.NAME and keyword.iskeyword(token.string):
            color = BLUE
        if color is None:
            continue
        start_row, start_column = token.start
        end_row, end_column = token.end
        for row in range(start_row - 1, end_row):
            start = start_column if row == start_row - 1 else 0
            end = end_column if row == end_row - 1 else len(lines[row])
            colors[row][start:end] = [color] * (end - start)

    rows = []
    for line, line_colors in zip(lines, colors, strict=True):
        prefix = ""
        start = 0
        while len(prefix) + len(line) - start > columns:
            end = start + columns - len(prefix)
            midpoint = start + (end - start) // 2
            end = next(
                (index + 1 for index in range(end - 1, midpoint - 1, -1)
                 if line[index] == " " or (line[index] in "([{," and line_colors[index] != STRING_COLOR)),
                end,
            )
            segment = prefix + line[start:end]
            rows.append((segment, [INK] * len(prefix) + line_colors[start:end]))
            start = end
            prefix = " " * min(len(line) - len(line.lstrip()) + 4, columns // 3)
        rows.append((prefix + line[start:], [INK] * len(prefix) + line_colors[start:]))
    return rows


def render_code(pdf: FPDF, source: str, language: str, label: str) -> None:
    """Render a source panel with the module name repeated on continued pages."""
    inset, gap, padding, header = 3, 2.4, 1.7, 5.5
    line_height = 10.7 / pdf.k
    with pdf.local_context(**CODE_FACE):
        char_width = pdf.get_string_width("M")
    columns = int((pdf.epw - 2 * inset) / char_width)
    rows = code_rows(source, language, columns)
    while rows:
        before = gap if pdf.get_y() > pdf.t_margin else 0
        y = pdf.get_y() + before
        room = pdf.page_break_trigger - y - header - 2 * padding
        count = min(len(rows), int(room / line_height))
        if count < min(len(rows), 4):
            pdf.add_page()
            continue
        if 0 < len(rows) - count < 3:
            count = len(rows) - 3
        height = header + 2 * padding + count * line_height
        x = pdf.l_margin
        with pdf.local_context(**CODE_FACE, fill_color=PANEL):
            pdf.rect(x, y, pdf.epw, height, style="F")
            pdf.set_fill_color(RULE)
            pdf.rect(x, y, .4, height, style="F")
            pdf.set_text_color(NAVY)
            pdf.text(x + inset, y + 3.8, label)
            baseline = y + header + padding + CODE_SIZE / pdf.k
            for index, (line, colors) in enumerate(rows[:count]):
                column = 0
                for color, run in groupby(colors):
                    end = column + sum(1 for _ in run)
                    pdf.set_text_color(color)
                    pdf.text(x + inset + column * char_width, baseline + index * line_height, line[column:end])
                    column = end
        pdf.set_y(y + height + gap)
        rows = rows[count:]
        if rows:
            pdf.add_page()
