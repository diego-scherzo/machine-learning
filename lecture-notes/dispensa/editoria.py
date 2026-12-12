import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf as pdf

from .annotazioni import publish_book
from .fonti import extract, verify_figures
from .modello import BUILD, OUTPUT, ROOT, Lesson, write_bytes, write_json
from .trascrizioni import map_transcript


TEX_TOKENS = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "`": r"\textasciigrave{}",
}
FIGURE = re.compile(r"\\Figura\{([^{}]+)\}|\\(?:Coppia|Marchi)\{([^{}]+)\}\{([^{}]+)\}")
CODE_CELL = re.compile(r"\\CodiceCella\{([1-9]\d*)\}")
SLIDE = re.compile(
    r"^\s*\\TitoloSlide\{(?P<title>[^\n]+)\}\s*"
    r"\\begin\{traduzione\}(?:\[lunga\])?(?P<source>.+?)\\end\{traduzione\}(?P<discussion>.*)",
    re.S,
)
BOOK_UNIT = re.compile(r"^\\UnitaLibro(\*?)\{([1-9]\d*)\}[ \t]*$", re.M)
BOOK_SECTION = re.compile(r"^\\section\{([^{}\n]+)\}", re.M)
SOURCE_LABELS = re.compile(
    r"(?:Traduzione della slide|Riquadro del notebook)\s+\d+|"
    r"(?m:^Trascrizione(?: \(continua\))?\s*$|^Spiegazione redazionale\s*$)"
)
OVERFULL = re.compile(r"Overfull \\[hv]box \(([0-9.]+)pt too (?:wide|high)\)")


def tex(text):
    return "".join(TEX_TOKENS.get(character, character) for character in text)


def transcript_text(text):
    # Mantiene parole, punteggiatura e simboli della fonte in modalità testo.
    return "".join(
        rf"\CarattereTrascritto{{{character}}}" if ord(character) > 255 else tex(character)
        for character in text if character != "\u200b"
    )


def transcript_paragraphs(text):
    """Aggiunge stacchi fra periodi, anche nei blocchi estratti da PDF."""
    paragraphs = []
    start = 0
    for match in re.finditer(r"[.!?]\s+(?=[A-ZÀÈÉÌÒÙ«“])", text):
        if match.start() - start >= 450 and len(text) - match.end() >= 100:
            paragraphs.append(text[start:match.start() + 1])
            start = match.end()
    paragraphs.append(text[start:])
    return paragraphs


def format_transcript(passages, quotations, layout):
    headings = layout.get("titoli", {})
    formulas = set(layout.get("formule", []))
    terms = sorted(layout.get("concetti", []), key=len, reverse=True)
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, terms)) + r")(?!\w)", re.I) if terms else None
    marked = set()
    rendered = []
    for block in passages:
        text = quotations[block]
        if str(block) in headings:
            text = " ".join(text.split())
            title = headings[str(block)] or text
            if text != title and not text.startswith(title + " "):
                raise ValueError(f"Il titolo del blocco {block} non coincide con la trascrizione.")
            rendered.append(rf"\TitoloTrascritto{{{transcript_text(title)}}}")
            text = text[len(title):].lstrip()
        if not text:
            continue
        if block in formulas:
            rendered.append(rf"\FormulaTrascritta{{{transcript_text(text)}}}")
            continue
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if all(line.startswith(("•", "●")) for line in lines):
            rendered.extend(rf"\VoceTrascrizione{{{transcript_text(line)}}}" for line in lines)
            continue
        for paragraph in transcript_paragraphs(text):
            paragraph = " ".join(paragraph.split())
            parts = []
            end = 0
            if pattern and len(marked) < 3:
                for match in pattern.finditer(paragraph):
                    word = match.group()
                    key = word.casefold()
                    if key in marked:
                        continue
                    parts.append(transcript_text(paragraph[end:match.start()]))
                    parts.append(rf"\textbf{{{transcript_text(word)}}}")
                    marked.add(key)
                    end = match.end()
                    if len(marked) == 3:
                        break
            parts.append(transcript_text(paragraph[end:]))
            rendered.append("".join(parts))
    return "\n\n".join(rendered)


def read_content(lesson: Lesson, number: int):
    path = lesson.tex_file(number)
    body = path.read_text(encoding="utf-8-sig")
    match = SLIDE.fullmatch(body)
    if not match or any(
        body.count(token) != 1
        for token in (r"\TitoloSlide{", r"\begin{traduzione}", r"\end{traduzione}")
    ) or not match["source"].strip():
        raise ValueError(f"{path.name}: attesi titolo e un unico box di traduzione con testo.")
    if number not in lesson.without_discussion and not match["discussion"].strip():
        raise ValueError(f"{path.name}: manca la trattazione.")
    return match


def figure_references(lesson: Lesson, body: str, context: str):
    references = {
        name for groups in FIGURE.findall(body) for name in groups if name
    }
    invalid = references - lesson.figures.keys()
    if invalid:
        raise ValueError(f"{context}: figure senza fonte: {', '.join(sorted(invalid))}")
    return references


def read_manuscript(lesson: Lesson):
    if not lesson.manuscript.is_file():
        raise ValueError(f"{lesson.key}: manca il manoscritto capitolo.tex.")
    body = lesson.manuscript.read_text(encoding="utf-8-sig")
    units = [int(number) for _, number in BOOK_UNIT.findall(body)]
    sections = BOOK_SECTION.findall(body)
    if units != list(lesson.selected_slides()):
        raise ValueError(f"{lesson.key}: unità disciplinari mancanti, ripetute o fuori ordine nel capitolo.")
    if not sections:
        raise ValueError(f"{lesson.key}: il capitolo deve avere almeno una sezione tematica.")
    return body, sections


def chapter(lesson: Lesson, stage: Path, only: int | None, *, with_index=False, continuous=False):
    slides = lesson.selected_slides(only)
    index = extract(lesson)
    source_box = "Riquadro del notebook" if lesson.notebook else "Traduzione della slide"
    source_caption = "Notebook" if lesson.notebook else "Slide"
    blocks = [
        rf"\setcounter{{chapter}}{{{lesson.number - 1}}}",
        rf"\setcounter{{totaleslide}}{{{lesson.pages}}}",
        rf"\chapter{{{tex(lesson.title)}}}",
        rf"\graphicspath{{{{{lesson.key}/figure/}}}}",
        rf"\renewcommand{{\TitoloBoxFonte}}{{{source_box}}}",
        rf"\renewcommand{{\UnitaFonte}}{{{source_caption}}}",
    ]
    if not lesson.compact_opening and not continuous:
        blocks.append(
            rf"\DatiLezione{{{tex(lesson.subtitle)}}}{{{tex(lesson.course)}}}"
            rf"{{{tex(lesson.lecturer)}}}{{{tex(lesson.year)}}}"
        )
    if with_index:
        blocks.extend([r"\IndiceDispensa", rf"\chaptermark{{{tex(lesson.title)}}}"])
    if lesson.notebook:
        blocks.append(rf"\renewcommand{{\PercorsoCodice}}{{{lesson.key}/codice}}")
    transcript = map_transcript(lesson) if lesson.transcript_first else None
    if transcript and transcript["stato"] != "verificata":
        raise ValueError(f"{lesson.key}: completa la verifica di copertura della trascrizione.")
    quotations = {block["id"]: block["testo"] for block in transcript["blocchi"]} if transcript else {}
    if transcript and not continuous:
        for number, exclusion in transcript["passaggi_esclusi"].items():
            quote = quotations[int(number)]
            quotations[int(number)] = quote.replace(exclusion["testo"], "").strip()
    used = set()
    unit_titles = {}
    for number in slides:
        unit = read_content(lesson, number)
        body = unit["discussion"].strip() if continuous else unit.group(0)
        if continuous:
            unit_titles[number] = unit["title"]
        names = figure_references(lesson, body, f"{lesson.key}, unità {number}")
        if lesson.notebook:
            expected_cells = [
                str(cell) for cell in lesson.cell_groups[number - 1]
                if str(cell) in index["codice"]
            ]
            if CODE_CELL.findall(body) != expected_cells:
                raise ValueError(f"{lesson.key}, sezione {number}: celle di codice mancanti, ripetute o fuori ordine.")
            for cell in expected_cells:
                asset = index["codice"][cell]
                write_bytes(stage / lesson.key / asset, (lesson.sources / asset).read_bytes())
        used.update(names)
        if not continuous:
            opening, discussion = body.split(r"\end{traduzione}", 1)
            passages = transcript["slide"][str(number)]["verificati"] if transcript else []
            parts = [opening + r"\end{traduzione}"]
            if passages:
                parts.extend([
                    r"\Needspace{8\baselineskip}",
                    r"\begin{testotrascritto}",
                    format_transcript(passages, quotations, transcript["impaginazione"]),
                    r"\end{testotrascritto}",
                ])
            if discussion.strip():
                parts.extend([r"\SpiegazioneRedazionale", discussion.lstrip()])
            body = "\n".join(parts)
        relative = f"{lesson.key}/slide/{number:02}.tex"
        write_bytes(stage / relative, body.encode("utf-8"))
        if not continuous:
            blocks.append(rf"\setcounter{{section}}{{{number - 1}}}")
            blocks.append(rf"\input{{{relative}}}")
    if continuous:
        manuscript, _ = read_manuscript(lesson)
        used.update(figure_references(lesson, manuscript, f"{lesson.key}, capitolo"))

        def render_unit(match):
            number = int(match[2])
            heading = "" if match[1] else rf"\Argomento{{{unit_titles[number]}}}" + "\n"
            return heading + rf"\input{{{lesson.key}/slide/{number:02}.tex}}" + "\n"

        blocks.append(BOOK_UNIT.sub(render_unit, manuscript))
    required = {name for name, figure in index["figure"].items() if figure["slide"] not in lesson.omitted}
    uncovered = required - used
    if only is None and uncovered:
        raise ValueError(f"{lesson.key}: figure dichiarate e non inserite: {', '.join(sorted(uncovered))}")
    for name in sorted(used):
        relative = index["figure"][name]["file"]
        destination = stage / lesson.key / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(lesson.sources / relative, destination)
    return "\n".join(blocks)


def compile_tex(stage: Path, engine: str, log_path: Path):
    previous = None
    for _ in range(4):
        process = subprocess.run(
            [engine, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
             "-no-shell-escape", "main.tex"],
            cwd=stage, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        log = stage / "main.log"
        raw = log.read_bytes() if log.exists() else process.stdout
        write_bytes(log_path, raw)
        if process.returncode:
            output = process.stdout.decode("utf-8", errors="replace").splitlines()
            raise RuntimeError(f"LaTeX ha interrotto la compilazione ({log_path}).\n" +
                               "\n".join(output[-22:]))
        diagnostics = raw.decode("utf-8", errors="replace")
        files = (stage / name for name in ("main.aux", "main.toc", "main.out"))
        current = tuple(path.read_bytes() if path.exists() else None for path in files)
        if current == previous and not re.search(r"Rerun (?:to|LaTeX)|rerunfilecheck Warning", diagnostics):
            break
        previous = current
    else:
        raise RuntimeError(f"Indice o riferimenti non stabilizzati ({log_path}).")
    issues = [
        match.group() for match in OVERFULL.finditer(diagnostics) if float(match[1]) > 1
    ]
    if re.search(r"(?:references|citations) undefined|undefined (?:references|citations)",
                 diagnostics, re.I):
        issues.append("Riferimenti LaTeX irrisolti")
    if "Missing character:" in diagnostics:
        issues.append("Glifi mancanti")
    if issues:
        raise RuntimeError(f"{log_path}: " + ", ".join(issues))


def build(lessons: list[Lesson], *, engine: str, only: int | None = None, book=False):
    if len({lesson.number for lesson in lessons}) != len(lessons):
        raise ValueError("Il numero di capitolo deve essere univoco.")
    name = "Machine_Learning" if book else (
        f"{lessons[0].key}_slide_{only:02}" if only is not None else f"Dispensa_{lessons[0].key}"
    )
    destination = (OUTPUT if book else BUILD / "anteprime") / f"{name}.pdf"
    log = BUILD / "log" / f"{name}.log"
    BUILD.mkdir(exist_ok=True)
    continuous = book or (only is None and lessons[0].manuscript.is_file())
    compact = not book and only is None and (continuous or lessons[0].compact_opening)
    with TemporaryDirectory(prefix="latex-", dir=BUILD) as directory:
        stage = Path(directory)
        shutil.copyfile(ROOT / "template" / "dispensa.sty", stage / "dispensa.sty")
        chapters = [
            chapter(lesson, stage, only, with_index=compact, continuous=continuous)
            for lesson in sorted(lessons, key=lambda x: x.number)
        ]
        if book:
            title = "Machine Learning"
        else:
            title = tex(lessons[0].title)
            subtitle = f"Lezione {lessons[0].number} • " + (
                f"Anteprima della slide {only}" if only is not None else tex(lessons[0].course)
            )
        front = ""
        if book:
            front = r"\TitoloVolume{Machine Learning}\SottotitoloVolume{Dai dati ai modelli predittivi}\IndiceDispensa\clearpage"
        elif only is None and not compact:
            front = rf"\Frontespizio{{{title}}}{{{subtitle}}}" + "\n" + r"\IndiceDispensa\clearpage"
        source = "\n".join([
            r"\documentclass[11pt,a4paper,oneside,openany]{book}",
            r"\usepackage{dispensa}",
            rf"\hypersetup{{pdftitle={{{title}}}}}",
            r"\begin{document}", r"\StileLibro" if continuous else "", front,
            *chapters, r"\end{document}", "",
        ])
        write_bytes(stage / "main.tex", source.encode("utf-8"))
        compile_tex(stage, engine, log)
        with pdf.open(stage / "main.pdf") as rendered:
            if not rendered.page_count:
                raise RuntimeError("LaTeX ha prodotto un PDF vuoto.")
        if book:
            publish_book(stage / "main.pdf", destination, BUILD / "annotazioni" / "Machine_Learning-precedente.pdf")
        else:
            write_bytes(destination, (stage / "main.pdf").read_bytes())
    return destination


def inspect(lessons: list[Lesson], path: Path, *, dpi: int):
    ordered = sorted(lessons, key=lambda item: item.number)
    extracted = {lesson.key: extract(lesson) for lesson in ordered}
    transcripts = {}
    for lesson in ordered:
        if lesson.transcript_first:
            review = map_transcript(lesson)
            if review["stato"] != "verificata":
                raise ValueError(f"{lesson.key}: completa la verifica di copertura della trascrizione.")
            transcripts[lesson.key] = {
                "blocchi": len(review["blocchi"]),
                "esclusi": review["blocchi_esclusi"],
                "passaggi_esclusi": review["passaggi_esclusi"],
            }
    folder = BUILD / "verifica" / (ordered[0].key if len(ordered) == 1 else path.stem)
    pages = []
    boxes = []
    code_cells = []
    continuous = path.stem == "Machine_Learning" or len(ordered) > 1 or ordered[0].manuscript.is_file()
    if continuous:
        expected = [
            f"{lesson.number}.{number} {title}"
            for lesson in ordered for number, title in enumerate(read_manuscript(lesson)[1], 1)
        ]
    else:
        expected = [
            f"{lesson.number}.{number} " for lesson in ordered for number in lesson.selected_slides()
        ]
    expected_boxes = [] if continuous else [
        ("Riquadro del notebook" if lesson.notebook else "Traduzione della slide",
         str(number), str(lesson.pages)) for lesson in ordered
        for number in lesson.selected_slides()
    ]
    transcript_boxes = 0
    expected_code = [
        str(cell) for lesson in ordered if lesson.notebook
        for number in lesson.selected_slides() for cell in lesson.cell_groups[number - 1]
        if str(cell) in extracted[lesson.key]["codice"]
    ]
    with pdf.open(path) as document:
        outline = document.get_toc()
        bookmarks = [title for level, title, _ in outline if level == 2]
        valid = bookmarks == expected if continuous else (
            len(bookmarks) == len(expected) and
            all(title.startswith(prefix) for title, prefix in zip(bookmarks, expected))
        )
        if not valid:
            raise ValueError("Il PDF non contiene tutte le sezioni previste, nel loro ordine.")
        if continuous and len([item for item in outline if item[0] == 1]) != len(ordered):
            raise ValueError("Il PDF non contiene tutti i capitoli previsti.")
        for page in document:
            number = page.number + 1
            body = page.get_text()
            if continuous and SOURCE_LABELS.search(body):
                raise ValueError(f"Pagina {number}: trovato un riquadro o un titolo della vista per fonte.")
            transcript_boxes += len(re.findall(r"(?m)^Trascrizione(?: \(continua\))?$", body))
            boxes.extend(re.findall(
                r"(Traduzione della slide|Riquadro del notebook)\s+(\d+)\s*/\s*(\d+)",
                body,
            ))
            code_cells.extend(re.findall(r"Cella (\d+)\. Codice originale", body))
            words = page.get_text("words")
            if not words or any(not page.rect.contains(pdf.Rect(w[:4])) for w in words):
                raise ValueError(f"Pagina {number} vuota o con testo oltre il limite della pagina.")
            png = folder / f"pagina-{number:02}.png"
            write_bytes(png, page.get_pixmap(dpi=dpi).tobytes("png"))
            pages.append({"pagina": number, "parole": len(words), "immagine": png.name})
    if boxes != expected_boxes:
        raise ValueError("I riquadri delle fonti non coincidono con quelli previsti.")
    if code_cells != expected_code:
        raise ValueError("Le celle di codice nel PDF non coincidono con quelle previste.")
    figures = {lesson.key: verify_figures(lesson, extracted[lesson.key]) for lesson in ordered}
    result = {
        "pdf": path.name, "lezioni": [lesson.key for lesson in ordered],
        "slide_omesse": {lesson.key: lesson.omitted for lesson in ordered if lesson.omitted},
        "copertura_trascrizioni": transcripts,
        ("sezioni_nel_pdf" if continuous else "slide_nel_pdf"): bookmarks,
        "box_traduzione": sum(title == "Traduzione della slide" for title, _, _ in boxes),
        "riquadri_notebook": sum(title == "Riquadro del notebook" for title, _, _ in boxes),
        "riquadri_trascrizione": transcript_boxes,
        "celle_di_codice": {
            lesson.key: [int(cell) for cell in extracted[lesson.key]["codice"]]
            for lesson in ordered if lesson.notebook
        },
        "figure": figures, "pagine": pages,
    }
    report = folder / "rapporto.json"
    write_json(report, result)
    for stale in folder.glob("pagina-*.png"):
        match = re.fullmatch(r"pagina-(\d+)\.png", stale.name)
        if match and int(match[1]) > len(pages):
            stale.unlink()
    return report
