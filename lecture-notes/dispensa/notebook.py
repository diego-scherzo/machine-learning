import base64

import pymupdf as pdf

from .modello import IDENTIFIER, ROOT, Lesson, read_json, sha256, write_bytes, write_json


def image_output(cells, cell, output):
    return base64.b64decode(cells[cell - 1]["outputs"][output - 1]["data"]["image/png"])


def render_plot_on_white(image):
    pixmap = pdf.Pixmap(image)
    with pdf.open() as document:
        page = document.new_page(width=pixmap.width, height=pixmap.height)
        page.insert_image(page.rect, stream=image)
        return page.get_pixmap(colorspace=pdf.csRGB, alpha=False)


def extract_notebook(lesson: Lesson, *, force=False):
    index_path = lesson.sources / "indice.json"
    fingerprint = {
        "schema_notebook": 3,
        "notebook": lesson.notebook.relative_to(ROOT).as_posix(),
        "sha256": sha256(lesson.notebook),
        "gruppi_celle": [list(group) for group in lesson.cell_groups],
        "figure": lesson.figures,
    }
    if not force and index_path.exists():
        current = read_json(index_path)
        if current["input"] == fingerprint and all(
            (lesson.sources / path).is_file() for path in current["file"]
        ):
            return current

    cells = read_json(lesson.notebook)["cells"]
    if [cell for group in lesson.cell_groups for cell in group] != list(range(1, len(cells) + 1)):
        raise ValueError("I gruppi del notebook devono coprire tutte le celle in ordine, una volta ciascuna.")
    files = []
    code = {}
    for number, group in enumerate(lesson.cell_groups, 1):
        blocks = []
        for cell in group:
            original = cells[cell - 1]
            source = "".join(original["source"])
            blocks.extend([f"Cella {cell} ({original['cell_type']})", source])
            if original["cell_type"] == "code":
                path = f"codice/{cell}.py"
                write_bytes(lesson.sources / path, source.encode("utf-8"))
                code[str(cell)] = path
                files.append(path)
            for output in original.get("outputs", []):
                value = output.get("text", output.get("data", {}).get("text/plain", ""))
                if value:
                    blocks.append("".join(value))
        path = f"slide/{number:02}.json"
        write_json(lesson.sources / path, {"celle": list(group), "testo": "\n\n".join(blocks)})
        files.append(path)

    figures = {}
    positions = set()
    for name, spec in lesson.figures.items():
        number, cell, output = spec["pagina"], spec["cella"], spec["output"]
        lesson.check_page(number)
        if not IDENTIFIER.fullmatch(name) or cell not in lesson.cell_groups[number - 1] or output < 1:
            raise ValueError(f"Posizione o identificatore non valido per {name}.")
        duplicates = spec.get("duplicati", [])
        original = render_plot_on_white(image_output(cells, cell, output))
        for location in [output, *duplicates]:
            if type(location) is not int or location < 1 or (cell, location) in positions:
                raise ValueError(f"Output grafico non valido o ripetuto: cella {cell}, output {location}.")
            positions.add((cell, location))
        for duplicate in duplicates:
            copy = render_plot_on_white(image_output(cells, cell, duplicate))
            if (original.width, original.height, original.samples) != (copy.width, copy.height, copy.samples):
                raise ValueError(f"Cella {cell}: l'output {duplicate} è diverso dall'output {output}.")
        path = f"figure/{name}.png"
        write_bytes(lesson.sources / path, original.tobytes("png"))
        figures[name] = {"slide": number, "cella": cell, "output": output, "file": path}
        files.append(path)
    expected = {
        (cell, output)
        for cell, item in enumerate(cells, 1)
        for output, value in enumerate(item.get("outputs", []), 1)
        if "image/png" in value.get("data", {})
    }
    if positions != expected:
        raise ValueError("Il manifest deve coprire tutti gli output PNG salvati nel notebook.")
    result = {"input": fingerprint, "codice": code, "figure": figures, "file": files}
    write_json(index_path, result)
    return result


def verify_notebook_figures(lesson: Lesson, index):
    cells = read_json(lesson.notebook)["cells"]
    result = {}
    for name, figure in index["figure"].items():
        original = render_plot_on_white(image_output(cells, figure["cella"], figure["output"]))
        embedded = pdf.Pixmap((lesson.sources / figure["file"]).read_bytes())
        if embedded.alpha or embedded.n != 3 or (
            original.width, original.height, original.samples
        ) != (embedded.width, embedded.height, embedded.samples):
            raise ValueError(f"{name}: attesa un'immagine RGB opaca con le dimensioni e i colori originali.")
        result[name] = {"slide": figure["slide"], "cella": figure["cella"], "canali_pixel_differenti": 0.0}
    return result
