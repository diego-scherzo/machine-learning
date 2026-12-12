import argparse
from pathlib import Path
import subprocess
import sys

from .editoria import build, inspect
from .fonti import extract
from .modello import BUILD, OUTPUT, ROOT, RULES, Lesson, read_json, write_json, write_text
from .trascrizioni import map_transcript


def prepare(lesson, only):
    slides = lesson.selected_slides(only)
    source = extract(lesson)
    associations = map_transcript(lesson)
    work = BUILD / "redazione" / lesson.key
    write_json(work / "associazioni.proposte.json", associations)
    rules = RULES.read_text(encoding="utf-8")
    texts = {item["id"]: item for item in associations["blocchi"]}
    for number in slides:
        image = lesson.sources / f"slide/{number:02}.png"
        content = read_json(image.with_suffix(".json"))
        figures = [
            f"- {key}: {(lesson.sources / item['file']).relative_to(ROOT).as_posix()}"
            for key, item in source["figure"].items() if item["slide"] == number
        ]
        if lesson.notebook:
            cells = ", ".join(str(cell) for cell in content["celle"])
            context = [
                f"# Scheda di redazione · {lesson.key} · Sezione {number}/{lesson.pages}",
                f"Fonte: {source['input']['notebook']}, celle {cells}.",
                f"SHA-256 della fonte: {source['input']['sha256']}.",
                f"Destinazione: {lesson.tex_file(number).relative_to(ROOT).as_posix()}.",
                rules,
                "## Celle e risultati salvati\n\n" + "\n".join(
                    f"    {line}" for line in content["testo"].splitlines()
                ),
                "## Figure originali\n\n" + ("\n".join(figures) or "Nessuna figura."),
            ]
            write_text(work / f"slide-{number:02}.md", "\n\n".join(context) + "\n")
            continue
        match = associations["slide"][str(number)]
        selected = match["verificati"]
        candidates = [item["id"] for item in match["candidati"]]
        items = [
            f"[{i} · {texts[i]['posizione']}]\n{texts[i]['testo']}"
            for i in (candidates if selected is None else selected)
        ]
        mode = "Conserva la traduzione per l'anteprima della fonte e integra il contenuto nella trattazione del libro."
        if number in lesson.without_discussion:
            mode = "Unità priva di trattazione autonoma. Integra il contenuto pertinente nella trattazione circostante."
        elif lesson.transcript_first:
            mode = "Integra i blocchi verificati della trascrizione e i contenuti della slide in una spiegazione continua."
        context = [
            f"# Scheda di redazione · {lesson.key} · Slide {number}/{lesson.pages}",
            f"Destinazione: {lesson.tex_file(number).relative_to(ROOT).as_posix()}.",
            f"Apri la slide originale: {image.relative_to(ROOT).as_posix()}.",
            "Leggi la pagina visivamente: l'estrazione testuale può alterare l'ordine e i simboli.",
            f"SHA-256 della fonte: {source['input']['sha256']}.",
            mode,
            rules,
            "## Testo estratto dalla slide\n\n" +
            "\n".join(f"    {line}" for line in content["testo"].splitlines()),
            "## Ritagli configurati\n\n" + ("\n".join(figures) or "Da confrontare con la pagina originale."),
            "## Trascrizione\n\n" + (
                "Assente per questa lezione." if lesson.transcript is None else (
                    "Candidati lessicali da verificare rispetto al contesto." if selected is None
                    else "Blocchi selezionati in revisione."
                )
            ),
            "\n\n".join(items) or ("Nessun blocco associato." if lesson.transcript else ""),
            "Scrivi o correggi esclusivamente il file LaTeX indicato. Mantieni le altre slide.",
        ]
        write_text(work / f"slide-{number:02}.md", "\n\n".join(context).rstrip() + "\n")
    return work


def parser():
    command = argparse.ArgumentParser(description="Compone il libro LaTeX a partire dalle fonti del corso.")
    actions = command.add_subparsers(dest="azione", required=True)
    for name, help_text in [
        ("estrai", "Estrae pagine, testo, posizioni e ritagli vettoriali"),
        ("prepara", "Crea le schede per la redazione assistita in Codex"),
        ("genera", "Compila il capitolo o l'anteprima della singola fonte"),
        ("verifica", "Controlla sezioni e ritagli e rende le pagine in PNG"),
        ("libro", "Compone le lezioni con indice e numerazione comuni"),
    ]:
        action = actions.add_parser(name, help=help_text)
        if name in {"libro", "verifica"}:
            action.add_argument("lezioni", nargs="+")
        else:
            action.add_argument("lezione")
        if name in {"prepara", "genera"}:
            action.add_argument("--slide", type=int)
        if name == "estrai":
            action.add_argument("--forza", action="store_true", help="Aggiorna tutti gli estratti")
        if name in {"genera", "libro"}:
            action.add_argument("--latex", default="lualatex", help="Eseguibile LuaLaTeX")
        if name == "verifica":
            action.add_argument("--dpi", type=int, default=144)
            action.add_argument("--pdf", type=Path, help="PDF della lezione, se diverso dal percorso predefinito")
    return command


def main():
    args = parser().parse_args()
    try:
        if args.azione == "libro":
            result = build([Lesson.load(k) for k in args.lezioni], engine=args.latex, book=True)
        elif args.azione == "verifica":
            if not 72 <= args.dpi <= 600:
                raise ValueError("Specificare una risoluzione tra 72 e 600 dpi.")
            lessons = [Lesson.load(k) for k in args.lezioni]
            default_pdf = OUTPUT / "Machine_Learning.pdf"
            if len(lessons) == 1:
                default_pdf = BUILD / "anteprime" / f"Dispensa_{lessons[0].key}.pdf"
            result = inspect(lessons, args.pdf or default_pdf, dpi=args.dpi)
        else:
            lesson = Lesson.load(args.lezione)
            number = getattr(args, "slide", None)
            if number is not None:
                lesson.check_page(number)
            if args.azione == "estrai":
                extract(lesson, force=args.forza)
                result = lesson.sources / "indice.json"
            elif args.azione == "prepara":
                result = prepare(lesson, number)
            else:
                result = build([lesson], engine=args.latex, only=number)
        print(result.relative_to(ROOT))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Errore. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
