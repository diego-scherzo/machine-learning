import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf"
BUILD = ROOT / "build"
RULES = ROOT / "istruzioni" / "redazione.md"
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]*\Z")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_bytes(path: Path, content: bytes, *, expected_sha256: str | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == content:
        return
    with NamedTemporaryFile(dir=path.parent, prefix=".", delete=False) as temp:
        temporary_path = Path(temp.name)
        temp.write(content)
    try:
        if expected_sha256 is not None and (
            not path.exists() or sha256(path) != expected_sha256
        ):
            raise ValueError(f"{path.name} è cambiato durante il salvataggio. Riprova dopo aver salvato i segni.")
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def write_text(path: Path, content: str):
    write_bytes(path, content.encode("utf-8"))


def write_json(path: Path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_path(value: str) -> Path:
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f"Fonte esterna al progetto: {value}")
    return path


@dataclass(frozen=True)
class Lesson:
    key: str
    number: int
    title: str
    subtitle: str
    course: str
    lecturer: str
    year: str
    pdf: Path | None
    transcript: Path | None
    pages: int
    figures: dict
    without_discussion: tuple[int, ...] = ()
    omitted: tuple[int, ...] = ()
    compact_opening: bool = False
    transcript_first: bool = False
    notebook: Path | None = None
    cell_groups: tuple[tuple[int, ...], ...] = ()

    @property
    def manuscript(self) -> Path:
        return self.content / "capitolo.tex"

    @classmethod
    def load(cls, key: str):
        if not IDENTIFIER.fullmatch(key):
            raise ValueError(f"Identificatore di lezione non valido: {key}")
        data = read_json(ROOT / "lezioni" / key / "lezione.json")
        if min(data["numero"], data["slide"]) < 1:
            raise ValueError("Il numero della lezione e delle slide deve essere positivo.")
        selections = {}
        for field in ("senza_trattazione", "slide_omesse"):
            numbers = data.get(field, [])
            if not isinstance(numbers, list) or any(
                type(number) is not int or not 1 <= number <= data["slide"] for number in numbers
            ) or len(set(numbers)) != len(numbers):
                raise ValueError(f"{field} deve contenere numeri distinti di slide della lezione.")
            selections[field] = tuple(numbers)
        without_discussion = selections["senza_trattazione"]
        omitted = selections["slide_omesse"]
        if set(without_discussion).intersection(omitted) or len(omitted) == data["slide"]:
            raise ValueError("Le slide omesse devono essere distinte da quelle senza trattazione e lasciare almeno una slide.")
        compact_opening = data.get("apertura_compatta", False)
        if not isinstance(compact_opening, bool):
            raise ValueError("apertura_compatta deve essere true o false.")
        transcript_first = data.get("trascrizione_principale", False)
        if not isinstance(transcript_first, bool) or (transcript_first and not data["trascrizione"]):
            raise ValueError("trascrizione_principale richiede una trascrizione nel manifest.")
        notebook = data.get("notebook")
        if bool(data.get("pdf")) == bool(notebook):
            raise ValueError("Indica una sola fonte tra pdf e notebook.")
        groups = data.get("gruppi_celle", [])
        if notebook and (
            not isinstance(groups, list) or len(groups) != data["slide"] or any(
                not isinstance(group, list) or not group or any(
                    type(number) is not int or number < 1 for number in group
                ) for group in groups
            )
        ):
            raise ValueError("Il notebook richiede un gruppo di celle per ogni sezione.")
        return cls(
            key, data["numero"], data["titolo"], data["sottotitolo"],
            data["corso"], data["docente"], data["anno"],
            source_path(data["pdf"]) if data.get("pdf") else None,
            source_path(data["trascrizione"]) if data["trascrizione"] else None,
            data["slide"], data.get("figure", {}), without_discussion, omitted,
            compact_opening, transcript_first,
            source_path(notebook) if notebook else None,
            tuple(tuple(group) for group in groups),
        )

    @property
    def sources(self) -> Path:
        return ROOT / "estratti" / self.key

    @property
    def content(self) -> Path:
        return ROOT / "lezioni" / self.key

    @property
    def numbers(self) -> range:
        return range(1, self.pages + 1)

    def selected_slides(self, only: int | None = None) -> tuple[int, ...]:
        if only is None:
            return tuple(number for number in self.numbers if number not in self.omitted)
        self.check_page(only)
        if only in self.omitted:
            raise ValueError(f"Slide {only} omessa dalla dispensa {self.key}.")
        return (only,)

    def check_page(self, number: int):
        if number not in self.numbers:
            raise ValueError(f"Slide {number} fuori intervallo per {self.key}.")

    def tex_file(self, number: int) -> Path:
        self.check_page(number)
        return self.content / "slide" / f"{number:02}.tex"
