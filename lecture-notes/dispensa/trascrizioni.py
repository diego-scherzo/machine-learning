from collections import Counter
import math
import re
import unicodedata
import xml.etree.ElementTree as xml
from zipfile import BadZipFile, ZipFile

import pymupdf as pdf

from .modello import Lesson, read_json, sha256


TIME = re.compile(r"(?:(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})\s*-->\s*\S+")
WORDS = re.compile(r"[^\W\d_]{3,}", re.UNICODE)
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
STOP = set((
    "the and for that with this from into may its can using used are was were than "
    "che con per una uno del della delle degli dei nel nella sono come anche quando "
    "slide lezione machine learning fabio giampaolo"
).split())


def transcript_blocks(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with pdf.open(path) as document:
            return [
                (f"pagina {page.number + 1}", part)
                for page in document
                for part in paragraphs(page.get_text(sort=True))
            ]
    if suffix == ".docx":
        return docx_blocks(path)
    if suffix not in {".txt", ".md", ".srt", ".vtt"}:
        raise ValueError(f"Formato di trascrizione non supportato: {path.suffix}")
    text = path.read_text(encoding="utf-8-sig")
    if suffix in {".srt", ".vtt"}:
        blocks = []
        for part in re.split(r"\n\s*\n", text.strip()):
            lines = part.splitlines()
            for i, line in enumerate(lines):
                timestamp = TIME.match(line)
                if timestamp and lines[i + 1:]:
                    blocks.append((timestamp.group(), "\n".join(lines[i + 1:])))
                    break
        return blocks
    return [("testo", part) for part in paragraphs(text)]


def docx_blocks(path):
    try:
        with ZipFile(path) as package:
            body = xml.fromstring(package.read("word/document.xml")).find(WORD + "body")
    except (BadZipFile, KeyError, xml.ParseError) as error:
        raise ValueError(f"Trascrizione Word non leggibile: {path.name}") from error
    if body is None:
        return []
    inline = {WORD + "t": None, WORD + "tab": "\t", WORD + "br": "\n", WORD + "cr": "\n"}
    blocks = []
    for number, paragraph in enumerate(body.iter(WORD + "p"), 1):
        text = "".join(
            (node.text or "") if node.tag == WORD + "t" else inline[node.tag]
            for node in paragraph.iter() if node.tag in inline
        )
        blocks.extend((f"paragrafo {number}", part) for part in paragraphs(text))
    return blocks


def paragraphs(text):
    # Spezza i blocchi molto lunghi fra periodi senza cambiare il testo.
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        if not paragraph.strip():
            continue
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÀÈÉÌÒÙ])", paragraph.strip())
        group = []
        size = 0
        for sentence in sentences:
            if group and size + len(sentence) > 1200:
                yield " ".join(group)
                group, size = [], 0
            group.append(sentence)
            size += len(sentence) + 1
        if group:
            yield " ".join(group)


def terms(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return {word for word in WORDS.findall(normalized) if word not in STOP}


def map_transcript(lesson: Lesson):
    slides = lesson.selected_slides()
    if lesson.transcript is None:
        return {
            "stato": "assente", "fonte": None, "blocchi": [],
            "slide": {str(page): {"verificati": [], "candidati": []} for page in slides},
        }
    raw_blocks = transcript_blocks(lesson.transcript)
    if not raw_blocks:
        raise ValueError(f"La trascrizione {lesson.transcript.name} non contiene blocchi leggibili.")
    blocks = [
        {"id": number, "posizione": position, "testo": text}
        for number, (position, text) in enumerate(raw_blocks, 1)
    ]
    digest = sha256(lesson.transcript)
    vocabulary = {block["id"]: terms(block["testo"]) for block in blocks}
    prevalence = Counter(word for distinct in vocabulary.values() for word in distinct)
    correction = lesson.content / "associazioni.json"
    reviewed = {}
    excluded = {}
    partial_exclusions = {}
    layout = {}
    if correction.exists():
        review = read_json(correction)
        if review["sha256"] != digest:
            raise ValueError("La trascrizione è cambiata: ricontrollare associazioni.json.")
        reviewed = review["slide"]
        excluded = review.get("blocchi_esclusi", {})
        partial_exclusions = review.get("passaggi_esclusi", {})
        layout = review.get("impaginazione", {})
        for key, ids in reviewed.items():
            if key not in {str(number) for number in lesson.numbers}:
                raise ValueError(f"Slide non valida nelle associazioni: {key}")
            if len(set(ids)) != len(ids) or any(i not in vocabulary for i in ids):
                raise ValueError(f"Blocchi duplicati o inesistenti per la slide {key}.")

    matches = {}
    for number in slides:
        key = str(number)
        text = read_json(lesson.sources / f"slide/{number:02}.json")["testo"]
        query = terms(text)
        ranked = []
        for index, block in vocabulary.items():
            common = query & block
            if not common:
                continue
            weight = sum(1 + math.log((1 + len(blocks)) / (1 + prevalence[w])) for w in common)
            ranked.append((weight / math.sqrt(len(block)), index))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        matches[key] = {
            "verificati": reviewed.get(key),
            "candidati": [{"id": i, "punteggio": round(s, 3)} for s, i in ranked[:5]],
        }
    result = {
        "stato": "verificata" if all(str(number) in reviewed for number in slides) else "da rivedere",
        "fonte": lesson.transcript.name, "sha256": digest, "blocchi": blocks, "slide": matches,
        "impaginazione": layout,
    }
    if lesson.transcript_first:
        ids = {str(number): number for number in vocabulary}
        if not isinstance(excluded, dict) or any(
            key not in ids or not isinstance(reason, str) or not reason.strip()
            for key, reason in excluded.items()
        ):
            raise ValueError("blocchi_esclusi deve associare un motivo a ogni blocco escluso.")
        used = {block for number in slides for block in reviewed.get(str(number), [])}
        skipped = {ids[key] for key in excluded}
        if used & skipped:
            raise ValueError("Un blocco della trascrizione risulta sia associato sia escluso.")
        if not isinstance(partial_exclusions, dict):
            raise ValueError("passaggi_esclusi deve essere un oggetto indicizzato per blocco.")
        for key, exclusion in partial_exclusions.items():
            if key not in ids or ids[key] not in used or not isinstance(exclusion, dict):
                raise ValueError(f"Passaggio da escludere senza blocco associato: {key}.")
            excerpt, reason = exclusion.get("testo"), exclusion.get("motivo")
            source = blocks[ids[key] - 1]["testo"]
            if (not isinstance(excerpt, str) or not excerpt.strip() or source.count(excerpt) != 1
                    or not source.replace(excerpt, "").strip()
                    or not isinstance(reason, str) or not reason.strip()):
                raise ValueError(f"Passaggio escluso non valido nel blocco {key}.")
        pending = sorted(vocabulary.keys() - used - skipped)
        result["blocchi_esclusi"] = excluded
        result["passaggi_esclusi"] = partial_exclusions
        result["blocchi_da_riesaminare"] = pending
        if pending:
            result["stato"] = "da rivedere"
    return result
