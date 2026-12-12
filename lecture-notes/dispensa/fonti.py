import math
import re
from pathlib import Path

import pymupdf as pdf

from .modello import IDENTIFIER, ROOT, Lesson, read_json, sha256, write_bytes, write_json
from .notebook import extract_notebook, verify_notebook_figures


SCHEMA = 3
MATH = re.compile(r"[=≠≤≥∑∏∫√∂∞≈∈∥→]|math|cmsy|cmmi", re.I)
CHECK_MATRIX = pdf.Matrix(4, 4)
PIXEL_TOLERANCE = 0.01


def crop_area(page, values):
    area = pdf.Rect(values)
    if not page.rect.contains(area) or area.is_empty:
        raise ValueError(f"Area {values} fuori dalla pagina PDF {page.number + 1}.")
    # Consentono un confronto a 288 dpi con la regione della pagina originale.
    snapped = pdf.Rect(
        math.floor(area.x0 * 4) / 4, math.floor(area.y0 * 4) / 4,
        math.ceil(area.x1 * 4) / 4, math.ceil(area.y1 * 4) / 4,
    )
    return snapped & page.rect


def pixel_difference(original, extracted):
    if (original.width, original.height) != (extracted.width, extracted.height):
        return 1.0
    before, after = original.samples, extracted.samples
    if before == after:
        return 0.0
    return sum(a != b for a, b in zip(before, after)) / len(before)


def make_figure(source, number, area, title):
    original = source[number].get_pixmap(matrix=CHECK_MATRIX, clip=area)
    with pdf.open() as page_copy:
        page_copy.insert_pdf(source, from_page=number, to_page=number, links=False)
        page_copy.bake()
        page_copy[0].remove_rotation()
        for trim in (True, False):
            working = page_copy if not trim else pdf.open(stream=page_copy.tobytes(), filetype="pdf")
            with pdf.open() as crop:
                try:
                    if trim:
                        working[0].clip_to_rect(area)
                    target = crop.new_page(width=area.width, height=area.height)
                    target.show_pdf_page(target.rect, working, 0, clip=area)
                    rendered = target.get_pixmap(matrix=CHECK_MATRIX)
                    if pixel_difference(original, rendered) <= PIXEL_TOLERANCE:
                        crop.set_metadata({"title": title})
                        return crop.tobytes(garbage=4, deflate=True, no_new_id=True)
                finally:
                    if trim:
                        working.close()
    # L'inclusione come Form può perdere il gruppo di trasparenza della pagina
    # (ad esempio DeviceCMYK). Mantieni in quel caso la pagina e il suo CropBox.
    source_bytes = source.tobytes()
    for trim in (True, False):
        with pdf.open(stream=source_bytes, filetype="pdf") as crop:
            crop.select([number])
            crop.bake()
            page = crop[0]
            page.remove_rotation()
            if trim:
                page.clip_to_rect(area)
            offset = page.cropbox_position
            page.set_cropbox(area + pdf.Rect(offset, offset))
            rendered = page.get_pixmap(matrix=CHECK_MATRIX)
            if pixel_difference(original, rendered) <= PIXEL_TOLERANCE:
                crop.set_metadata({"title": title})
                return crop.tobytes(garbage=4, deflate=True, no_new_id=True)
    raise ValueError(f"Impossibile preservare l'aspetto della regione: {title}")


def extract(lesson: Lesson, *, force=False):
    if lesson.notebook:
        return extract_notebook(lesson, force=force)
    index_path = lesson.sources / "indice.json"
    fingerprint = {
        "schema": SCHEMA, "pdf": lesson.pdf.relative_to(ROOT).as_posix(),
        "sha256": sha256(lesson.pdf), "pagine": lesson.pages, "aree": lesson.figures,
    }
    if not force and index_path.exists():
        current = read_json(index_path)
        if current["input"] == fingerprint and all(
            (lesson.sources / path).is_file() for path in current["file"]
        ):
            return current

    files = []
    with pdf.open(lesson.pdf) as document:
        if len(document) != lesson.pages:
            raise ValueError(f"{lesson.key}: PDF con {len(document)} pagine, attese {lesson.pages}.")
        for number in lesson.numbers:
            page = document[number - 1]
            layout = page.get_text("dict", flags=pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES)
            lines = [
                line for block in layout["blocks"] for line in block.get("lines", [])
            ]
            math_lines = [
                line for line in lines
                if any(MATH.search(span["text"] + " " + span["font"]) for span in line["spans"])
            ]
            slide_path = f"slide/{number:02}.json"
            image_path = f"slide/{number:02}.png"
            write_json(lesson.sources / slide_path, {
                "slide": number, "area": tuple(page.rect), "testo": page.get_text(),
                "righe": lines, "candidati_formula": math_lines,
                "immagini": [
                    {k: v for k, v in item.items() if k != "digest"}
                    for item in page.get_image_info(xrefs=True)
                ],
                "aree_vettoriali": [tuple(item["rect"]) for item in page.get_drawings()],
            })
            write_bytes(lesson.sources / image_path, page.get_pixmap(dpi=180).tobytes("png"))
            files.extend([slide_path, image_path])

        figures = {}
        for name, spec in lesson.figures.items():
            if not IDENTIFIER.fullmatch(name):
                raise ValueError(f"Identificatore di figura non valido: {name}")
            number = spec["pagina"]
            lesson.check_page(number)
            area = crop_area(document[number - 1], spec["area"])
            if area.is_empty:
                raise ValueError(f"Area vuota per {name}, slide {number}.")
            asset = f"figure/{name}.pdf"
            title = f"{lesson.key} | Slide {number} | {name}"
            write_bytes(lesson.sources / asset, make_figure(document, number - 1, area, title))
            figures[name] = {"slide": number, "area": list(area), "file": asset}
            files.append(asset)
    result = {"input": fingerprint, "figure": figures, "file": files}
    write_json(index_path, result)
    return result


def verify_figures(lesson: Lesson, index):
    if lesson.notebook:
        return verify_notebook_figures(lesson, index)
    result = {}
    with pdf.open(lesson.pdf) as source:
        for name, figure in index["figure"].items():
            page = source[figure["slide"] - 1]
            original = page.get_pixmap(matrix=CHECK_MATRIX, clip=pdf.Rect(figure["area"]))
            with pdf.open(lesson.sources / figure["file"]) as asset:
                extracted = asset[0].get_pixmap(matrix=CHECK_MATRIX)
            ratio = pixel_difference(original, extracted)
            if ratio > PIXEL_TOLERANCE:
                raise ValueError(f"Ritaglio {name}: {ratio:.2%} dei canali pixel difformi.")
            result[name] = {"slide": figure["slide"], "canali_pixel_differenti": ratio}
    return result
