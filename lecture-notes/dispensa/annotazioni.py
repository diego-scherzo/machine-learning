"""Riporta i segni sul testo quando LuaLaTeX ricompone il libro."""

from collections import defaultdict
from dataclasses import dataclass
import hashlib
from itertools import groupby
import re
import unicodedata
from pathlib import Path

import pymupdf as pdf

from .modello import write_bytes


MARKUP = {
    pdf.PDF_ANNOT_HIGHLIGHT: "add_highlight_annot",
    pdf.PDF_ANNOT_UNDERLINE: "add_underline_annot",
    pdf.PDF_ANNOT_STRIKE_OUT: "add_strikeout_annot",
    pdf.PDF_ANNOT_SQUIGGLY: "add_squiggly_annot",
}
TEXT_FLAGS = pdf.TEXTFLAGS_RAWDICT & ~pdf.TEXT_PRESERVE_IMAGES
CONTEXT = 96


@dataclass(frozen=True)
class Glyph:
    page: int
    line: int
    bbox: tuple[float, float, float, float]


class ReadingText:
    def __init__(self, document):
        chars = []
        self.glyphs = []
        self.ranges = {}
        for page in document:
            start = len(chars)
            lines = []
            for block in page.get_text("rawdict", flags=TEXT_FLAGS)["blocks"]:
                for line in block.get("lines", ()):
                    # Le testatine e il numero di pagina interromperebbero
                    # una frase distribuita su due pagine del libro.
                    if line["bbox"][1] < 53 or line["bbox"][1] > page.rect.height - 33:
                        continue
                    glyphs = [c for span in line["spans"] for c in span["chars"]]
                    if glyphs:
                        lines.append(glyphs)
            for number, line in enumerate(lines):
                join = (
                    number + 1 < len(lines) and len(line) > 1
                    and line[-1]["c"] in ("-", "\u2010") and line[-2]["c"].isalpha()
                    and lines[number + 1][0]["c"].isalpha()
                )
                for char in line[:-1] if join else line:
                    glyph = Glyph(page.number, number, char["bbox"])
                    for value in unicodedata.normalize("NFKC", char["c"]):
                        if value == "\u00ad":
                            continue
                        if value.isspace():
                            self._space(chars)
                        else:
                            chars.append(value)
                            self.glyphs.append(glyph)
                if not join:
                    self._space(chars)
            self.ranges[page.number] = range(start, len(chars))
        self.text = "".join(chars)

    def _space(self, chars):
        if chars and chars[-1] != " ":
            chars.append(" ")
            self.glyphs.append(None)

    def selection(self, page, vertices):
        if not vertices or len(vertices) % 4:
            return None
        quads = [
            pdf.Quad(vertices[index:index + 4]).rect
            for index in range(0, len(vertices), 4)
        ]
        selected = []
        for index in self.ranges[page]:
            glyph = self.glyphs[index]
            if glyph is None:
                continue
            x0, y0, x1, y1 = glyph.bbox
            if any(rect.contains(((x0 + x1) / 2, (y0 + y1) / 2)) for rect in quads):
                selected.append(index)
        if not selected:
            return None
        start, end = selected[0], selected[-1] + 1
        if len(selected) != sum(glyph is not None for glyph in self.glyphs[start:end]):
            return None
        return start, end

    def quads(self, start, length):
        result = defaultdict(list)
        glyphs = (glyph for glyph in self.glyphs[start:start + length] if glyph)
        for (page, _), line in groupby(glyphs, key=lambda g: (g.page, g.line)):
            rect = pdf.Rect()
            for glyph in line:
                rect |= pdf.Rect(glyph.bbox)
            result[page].append(rect.quad)
        return result


def shared_prefix(left, right):
    for index, (a, b) in enumerate(zip(left, right)):
        if a != b:
            return index
    return min(len(left), len(right))


def locate(previous, current, start, end):
    quote = previous[start:end]
    pattern = re.escape(quote)
    if quote[0].isalnum() and (start == 0 or not re.match(r"\w", previous[start - 1])):
        pattern = r"(?<!\w)" + pattern
    if quote[-1].isalnum() and (end == len(previous) or not re.match(r"\w", previous[end])):
        pattern += r"(?!\w)"
    occurrences = re.compile(f"(?={pattern})")
    matches = [match.start() for match in occurrences.finditer(current)]
    original_matches = occurrences.finditer(previous)
    if len(matches) == 1 and next(original_matches).start() == start and next(original_matches, None) is None:
        return matches[0]
    if not matches:
        return None

    left = previous[max(0, start - CONTEXT):start][::-1]
    right = previous[end:end + CONTEXT]

    def similarity(offset):
        before = current[max(0, offset - CONTEXT):offset][::-1]
        after = offset + len(quote)
        return shared_prefix(left, before) + shared_prefix(right, current[after:after + CONTEXT])

    ranked = sorted(((similarity(offset), offset) for offset in matches), reverse=True)
    score, offset = ranked[0]
    if score >= 12 and (len(ranked) == 1 or score > ranked[1][0]):
        return offset
    return None


def transfer(previous, current):
    """Ricrea le annotazioni testuali, bloccando la pubblicazione in caso di dubbio."""
    if not any(next(page.annots(), None) for page in previous):
        return 0
    old = ReadingText(previous)
    new = ReadingText(current)
    problems = []
    transferred = 0
    for page in previous:
        for annotation in page.annots():
            kind, name = annotation.type
            if kind not in MARKUP:
                problems.append(f"pag. {page.number + 1}, annotazione {name}")
                continue
            selection = old.selection(page.number, annotation.vertices)
            if selection is None:
                problems.append(f"pag. {page.number + 1}, testo del segno non identificato")
                continue
            start, end = selection
            match = locate(old.text, new.text, start, end)
            if match is None:
                problems.append(f"pag. {page.number + 1}, «{old.text[start:end][:100]}»")
                continue
            for number, quads in new.quads(match, end - start).items():
                target = current[number]
                restored = getattr(target, MARKUP[kind])(quads)
                restored.set_info(info=annotation.info)
                restored.set_flags(annotation.flags)
                if stroke := annotation.colors["stroke"]:
                    restored.set_colors(stroke=stroke)
                restored.update(opacity=annotation.opacity)
            transferred += 1
    if problems:
        shown = "\n".join(problems[:10])
        raise ValueError(
            f"Conservato il PDF annotato. {len(problems)} segni richiedono una verifica:\n{shown}"
        )
    return transferred


def publish_book(source: Path, destination: Path, backup: Path):
    if not destination.exists():
        write_bytes(destination, source.read_bytes())
        return

    previous_bytes = destination.read_bytes()
    fingerprint = hashlib.sha256(previous_bytes).hexdigest()
    with pdf.open(stream=previous_bytes, filetype="pdf") as previous, pdf.open(source) as current:
        count = transfer(previous, current)
        if count:
            write_bytes(backup, previous_bytes)
            content = current.tobytes()
        else:
            content = source.read_bytes()
    write_bytes(destination, content, expected_sha256=fingerprint)
