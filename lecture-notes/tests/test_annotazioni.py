from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pymupdf as pdf

from dispensa.annotazioni import ReadingText, publish_book


def make_pdf(path, pages):
    with pdf.open() as document:
        for lines in pages:
            page = document.new_page()
            for index, text in enumerate(lines):
                page.insert_text((60, 110 + 25 * index), text)
        document.save(path)


def add_underline(path, number, quote, note=""):
    with pdf.open(path) as document:
        page = document[number]
        annotation = page.add_underline_annot(page.search_for(quote, quads=True))
        annotation.set_info(content=note)
        annotation.set_colors(stroke=(0.1, 0.3, 0.9))
        annotation.update(opacity=0.7)
        document.saveIncr()


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.current = root / "book.pdf"
        self.new = root / "recompiled.pdf"
        self.backup = root / "history" / "previous.pdf"

    def test_underline_follows_text_and_keeps_note_and_appearance(self):
        repeated = "valutare il modello"
        make_pdf(self.current, [
            ["Nel primo caso dobbiamo valutare il modello con esempi gia noti."],
            ["Sul test finale vogliamo valutare il modello con osservazioni nuove."],
        ])
        add_underline(self.current, 1, repeated, note="Da ripetere")
        former = self.current.read_bytes()
        make_pdf(self.new, [
            ["Un nuovo capitolo."],
            ["Nel primo caso dobbiamo valutare il modello con esempi gia noti."],
            ["Sul test finale vogliamo valutare", "il modello con osservazioni nuove."],
        ])
        publish_book(self.new, self.current, self.backup)
        self.assertEqual(self.backup.read_bytes(), former)
        with pdf.open(self.current) as document:
            self.assertFalse(list(document[1].annots()))
            page = document[2]
            annotation, = page.annots()
            self.assertEqual(annotation.type[0], pdf.PDF_ANNOT_UNDERLINE)
            self.assertEqual(annotation.info["content"], "Da ripetere")
            self.assertAlmostEqual(annotation.opacity, 0.7)
            self.assertAlmostEqual(annotation.colors["stroke"][2], 0.9)
            self.assertEqual(len(annotation.vertices), 8)
            text = ReadingText(document)
            start, end = text.selection(page.number, annotation.vertices)
            self.assertEqual(text.text[start:end], repeated)

    def test_underline_can_follow_text_across_a_new_page_break(self):
        make_pdf(self.current, [["Osserviamo un errore quadratico medio sul test."]])
        add_underline(self.current, 0, "errore quadratico medio")
        make_pdf(self.new, [
            ["Osserviamo un errore quadratico"],
            ["medio sul test."],
        ])
        publish_book(self.new, self.current, self.backup)
        with pdf.open(self.current) as document:
            text = ReadingText(document)
            selected = []
            for page in document:
                annotation, = page.annots()
                start, end = text.selection(page.number, annotation.vertices)
                selected.append(text.text[start:end])
            self.assertEqual(selected, ["errore quadratico", "medio"])

    def test_missing_text_leaves_the_annotated_file_intact(self):
        make_pdf(self.current, [["Misuriamo il divario."]])
        add_underline(self.current, 0, "il divario")
        former = self.current.read_bytes()
        make_pdf(self.new, [["Misuriamo lo scarto."]])
        with self.assertRaisesRegex(ValueError, "il divario"):
            publish_book(self.new, self.current, self.backup)
        self.assertEqual(self.current.read_bytes(), former)
        self.assertFalse(self.backup.exists())

    def test_late_save_is_not_overwritten(self):
        make_pdf(self.current, [["Primo salvataggio."]])
        make_pdf(self.new, [["Aggiornamento del libro."]])
        saved_late = self.current.parent / "saved-late.pdf"
        make_pdf(saved_late, [["Nuove annotazioni salvate durante la pubblicazione."]])
        latest = saved_late.read_bytes()

        def concurrent_save(previous, current):
            self.current.write_bytes(latest)
            return 0

        with patch("dispensa.annotazioni.transfer", side_effect=concurrent_save):
            with self.assertRaisesRegex(ValueError, "cambiato durante il salvataggio"):
                publish_book(self.new, self.current, self.backup)
        self.assertEqual(self.current.read_bytes(), latest)
