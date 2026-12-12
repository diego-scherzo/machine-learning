from dataclasses import replace
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import pymupdf as pdf

from dispensa import editoria, fonti, modello
from dispensa.notebook import render_plot_on_white
from dispensa.trascrizioni import map_transcript, transcript_blocks


def lesson_fixture(root, key, number, texts, *, transcript=None):
    folder = root / "lezioni" / key
    source = root / f"{key}.pdf"
    color = (0.1, number / 10, 0.5)
    with pdf.open() as document:
        for text in texts:
            page = document.new_page(width=240, height=180)
            page.insert_text((24, 25), text)
            page.draw_rect(pdf.Rect(50, 50, 95, 85), fill=color)
        document.save(source)
    figures = {"grafico": {"pagina": 1, "area": [45, 45, 100, 90]}}
    for page, text in enumerate(texts, 1):
        body = (
            rf"\TitoloSlide{{{text}}}" + "\n"
            r"\begin{traduzione}" + "\n"
            rf"\TestoTitolo{{{text}}}" + "\n"
            r"\PieSlide" + "\n"
            r"\end{traduzione}" + "\n\n"
            "Trattazione di prova.\n"
        )
        if page == 1:
            body += r"\Figura{grafico}{0.5}{Figura di prova.}" + "\n"
        modello.write_text(folder / f"slide/{page:02}.tex", body)
    return modello.Lesson(
        key, number, f"Capitolo {number}", "", "Corso", "Docente", "2026/2027",
        source, transcript, len(texts), figures,
    )


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory())
        self.root = Path(temp)
        (self.root / "template").mkdir()
        shutil.copyfile(
            modello.ROOT / "template/dispensa.sty", self.root / "template/dispensa.sty",
        )
        build = self.root / "build"
        output = self.root / "output"
        self.enterContext(patch.object(modello, "ROOT", self.root))
        self.enterContext(patch.object(fonti, "ROOT", self.root))
        self.enterContext(patch.multiple(editoria, ROOT=self.root, BUILD=build, OUTPUT=output))

    def test_crop_preserves_cmyk_page_group(self):
        with pdf.open() as document:
            page = document.new_page(width=150, height=100)
            page.draw_rect(pdf.Rect(20, 20, 110, 60), color=None, fill=(0.9, 0.7, 0, 0.4))
            document.xref_set_key(
                page.xref, "Group", "<< /CS /DeviceCMYK /I false /K false /S /Transparency >>",
            )
            source_bytes = document.tobytes()
        area = pdf.Rect(16, 15, 122, 65)
        with pdf.open(stream=source_bytes, filetype="pdf") as source:
            original = source[0].get_pixmap(matrix=fonti.CHECK_MATRIX, clip=area)
            asset = fonti.make_figure(source, 0, area, "Ritaglio CMYK")
        with pdf.open(stream=asset, filetype="pdf") as crop:
            rendered = crop[0].get_pixmap(matrix=fonti.CHECK_MATRIX)
        self.assertEqual(fonti.pixel_difference(original, rendered), 0)

    def test_transcript_layout_preserves_original_text(self):
        source = {
            1: "1. Il grafo\nIl modello usa i nodi. Il modello usa gli archi.",
            2: "• due nodi;\n• un arco.",
            3: "y = x + 1",
        }
        style = {"titoli": {"1": "1. Il grafo"}, "concetti": ["modello"], "formule": [3]}
        text = editoria.format_transcript([1, 2, 3], source, style)
        self.assertIn(r"\TitoloTrascritto{1. Il grafo}", text)
        self.assertIn(r"Il \textbf{modello} usa i nodi. Il modello usa gli archi.", text)
        self.assertIn(r"\VoceTrascrizione{\CarattereTrascritto{•} due nodi;}", text)
        self.assertIn(r"\VoceTrascrizione{\CarattereTrascritto{•} un arco.}", text)
        self.assertTrue(text.endswith(r"\FormulaTrascritta{y = x + 1}"))

    def test_notebook_plot_keeps_visible_pixels_without_transparency(self):
        rgba = bytes([0, 0, 0, 0, 0, 0, 255, 255, 128, 0, 0, 128])
        source = pdf.Pixmap(pdf.csRGB, 3, 1, rgba, True).tobytes("png")
        plot = pdf.Pixmap(render_plot_on_white(source).tobytes("png"))

        self.assertEqual((plot.width, plot.height, plot.n, plot.alpha), (3, 1, 3, 0))
        self.assertEqual(plot.pixel(0, 0), (255, 255, 255))
        self.assertEqual(plot.pixel(1, 0), (0, 0, 255))
        self.assertTrue(all(abs(actual - expected) <= 1 for actual, expected in
                            zip(plot.pixel(2, 0), (255, 127, 127))))

    def test_extraction_and_transcript_review(self):
        transcript = self.root / "trascrizione.srt"
        modello.write_text(transcript, (
            "1\n00:00:01,000 --> 00:00:04,000\nStudiamo il rumore spettrale.\n\n"
            "2\n00:00:06,000 --> 00:00:07,000\nConsideriamo probabilità e Bayes.\n"
        ))
        lesson = lesson_fixture(
            self.root, "ProvaA", 2, ["Rumore spettrale", "Bayes"], transcript=transcript,
        )
        index = fonti.extract(lesson)
        checked = fonti.verify_figures(lesson, index)
        self.assertEqual(checked["grafico"]["canali_pixel_differenti"], 0)
        self.assertEqual(fonti.extract(lesson), index)
        suggested = map_transcript(lesson)
        self.assertIsNone(suggested["slide"]["1"]["verificati"])
        self.assertEqual(suggested["slide"]["1"]["candidati"][0]["id"], 1)
        self.assertEqual(suggested["slide"]["2"]["candidati"][0]["id"], 2)
        self.assertIn("00:00:06,000", suggested["blocchi"][1]["posizione"])
        modello.write_json(lesson.content / "associazioni.json", {
            "sha256": suggested["sha256"], "slide": {"1": [1], "2": []},
        })
        reviewed = map_transcript(lesson)
        self.assertEqual(reviewed["stato"], "verificata")
        self.assertEqual(reviewed["slide"]["1"]["verificati"], [1])
        self.assertEqual(reviewed["slide"]["2"]["verificati"], [])
        modello.write_text(transcript, transcript.read_text(encoding="utf-8") + "Rettifica.\n")
        with self.assertRaisesRegex(ValueError, "trascrizione è cambiata"):
            map_transcript(lesson)

    def test_word_transcript_preserves_paragraph_order(self):
        transcript = self.root / "trascrizione.docx"
        with ZipFile(transcript, "w") as package:
            package.writestr("word/document.xml", """
                <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
                  <w:body>
                    <w:p><w:r><w:t>L’entropia </w:t></w:r><w:r><w:t>misura l’incertezza.</w:t></w:r></w:p>
                    <w:p/>
                    <w:p><w:r><w:t>Prima domanda.</w:t><w:br/><w:t>Seconda domanda.</w:t></w:r></w:p>
                  </w:body>
                </w:document>
            """)
        self.assertEqual(transcript_blocks(transcript), [
            ("paragrafo 1", "L’entropia misura l’incertezza."),
            ("paragrafo 3", "Prima domanda. Seconda domanda."),
        ])

    @unittest.skipUnless(shutil.which("lualatex"), "LuaLaTeX non disponibile")
    def test_preview_and_book(self):
        first = lesson_fixture(self.root, "ProvaA", 2, ["Spettri", "Bayes"])
        second = lesson_fixture(self.root, "ProvaB", 4, ["Grafi"])
        transcript = self.root / "grafi.txt"
        modello.write_text(transcript, (
            "Frontespizio della trascrizione.\n\nI grafi descrivono relazioni. Avviso di servizio.\n"
        ))
        second = replace(second, transcript=transcript, transcript_first=True, compact_opening=True)
        modello.write_text(second.tex_file(1), (
            r"\TitoloSlide{Grafi}" "\n"
            r"\begin{traduzione}" "\n"
            "Rappresentazioni con nodi e archi.\n"
            r"\end{traduzione}" "\n\n"
            "Un arco mette in relazione due nodi.\n\n"
            r"\Figura{grafico}{0.5}{Figura di prova.}" "\n"
        ))
        fonti.extract(second)
        review = {"sha256": modello.sha256(transcript), "slide": {"1": [2]}}
        modello.write_json(second.content / "associazioni.json", review)
        self.assertEqual(map_transcript(second)["blocchi_da_riesaminare"], [1])
        review["blocchi_esclusi"] = {"1": "Frontespizio."}
        review["passaggi_esclusi"] = {
            "2": {"testo": "Avviso di servizio.", "motivo": "Nota organizzativa."},
        }
        modello.write_json(second.content / "associazioni.json", review)
        preview = editoria.build([first], engine="lualatex", only=2)
        self.assertEqual(preview.parent.name, "anteprime")
        with pdf.open(preview) as document:
            self.assertEqual(document.get_toc()[-1][:2], [2, "2.2 Bayes"])
            self.assertNotIn("Spettri", "".join(p.get_text() for p in document))
        source_preview = editoria.build([second], engine="lualatex", only=1)
        with pdf.open(source_preview) as document:
            section_page = document.get_toc()[-1][2] - 1
            text = document[section_page].get_text()
            box = text.index("Traduzione della slide 1")
            translation = text.index("Rappresentazioni con nodi e archi.")
            transcript_box = text.index("\nTrascrizione\n")
            quote = text.index("I grafi descrivono relazioni.")
            editorial = text.index("Spiegazione redazionale")
            discussion = text.index("Un arco mette in relazione due nodi.")
            self.assertLess(box, translation)
            self.assertLess(translation, transcript_box)
            self.assertLess(transcript_box, quote)
            self.assertLess(quote, editorial)
            self.assertLess(editorial, discussion)
            self.assertNotIn("Avviso di servizio", text)
        modello.write_text(first.manuscript, (
            r"\section{Strumenti di analisi}" "\n"
            "Lo spettro introduce il problema. Bayes serve a formalizzarlo." "\n\n"
            r"\UnitaLibro{1}" "\n"
            r"\UnitaLibro{2}" "\n"
        ))
        modello.write_text(second.manuscript, (
            r"\section{Relazioni tra nodi}" "\n"
            "I grafi descrivono le relazioni fra nodi." "\n\n"
            r"\UnitaLibro*{1}" "\n"
        ))
        book = editoria.build([second, first], engine="lualatex", book=True)
        report = modello.read_json(editoria.inspect([second, first], book, dpi=72))
        self.assertEqual(report["lezioni"], ["ProvaA", "ProvaB"])
        self.assertEqual(report["sezioni_nel_pdf"], ["2.1 Strumenti di analisi", "4.1 Relazioni tra nodi"])
        self.assertEqual(report["box_traduzione"], 0)
        self.assertEqual(report["riquadri_trascrizione"], 0)
        self.assertEqual(report["copertura_trascrizioni"]["ProvaB"]["blocchi"], 2)
        with pdf.open(book) as document:
            self.assertEqual(len(document[0].get_links()), 4)
            section_page = document.get_toc()[-1][2] - 1
            text = document[section_page].get_text()
            self.assertIn("I grafi descrivono le relazioni fra nodi.", text)
            self.assertIn("Un arco mette in relazione due nodi.", text)
            self.assertIn("Figura di prova.", text)
            self.assertNotIn("Rappresentazioni con nodi e archi.", text)
            self.assertNotIn("I grafi descrivono relazioni.", text)

    @unittest.skipUnless(shutil.which("lualatex"), "LuaLaTeX non disponibile")
    def test_service_slides_are_omitted_without_renumbering(self):
        fixture = lesson_fixture(self.root, "Prova", 3, ["Frontespizio", "Bayes", "Divisore", "Dati"])
        modello.write_json(fixture.content / "lezione.json", {
            "numero": 3, "titolo": "Probabilita", "sottotitolo": "Lezione",
            "corso": "Corso", "docente": "Docente", "anno": "2026/2027",
            "pdf": fixture.pdf.name, "trascrizione": None, "slide": 4, "figure": fixture.figures,
            "slide_omesse": [1, 3], "apertura_compatta": True,
        })
        lesson = modello.Lesson.load(fixture.key)
        with self.assertRaisesRegex(ValueError, "Slide 1 omessa"):
            lesson.selected_slides(1)
        self.assertEqual(list(map_transcript(lesson)["slide"]), ["2", "4"])
        path = editoria.build([lesson], engine="lualatex")
        report = modello.read_json(editoria.inspect([lesson], path, dpi=72))
        self.assertEqual(report["slide_nel_pdf"], ["3.2 Bayes", "3.4 Dati"])
        self.assertEqual(report["slide_omesse"], {"Prova": [1, 3]})
        with pdf.open(path) as document:
            first = document[0].get_text()
            self.assertIn("Indice", first)
            self.assertIn("Traduzione della slide 2", first)
            self.assertNotIn("Frontespizio", first)
            self.assertNotIn("Divisore", first)

    @unittest.skipUnless(shutil.which("lualatex"), "LuaLaTeX non disponibile")
    def test_index_page_numbers_when_index_spans_multiple_pages(self):
        source = [
            r"\documentclass[11pt,a4paper,oneside,openany]{book}",
            r"\usepackage{dispensa}\begin{document}",
            r"\Frontespizio{Lezione di prova}{Indice}\IndiceDispensa\clearpage",
            r"\chapter{Titolo del capitolo di prova}",
            *(rf"\section{{Argomento {number}}}Testo." for number in range(1, 39)),
            r"\end{document}",
        ]
        stage = self.root / "template"
        modello.write_text(stage / "main.tex", "\n".join(source))
        editoria.compile_tex(stage, "lualatex", self.root / "compilazione.log")
        with pdf.open(stage / "main.pdf") as document:
            chapter_page = document.get_toc()[0][2]
            self.assertGreater(chapter_page, 2)
            printed = document[0].get_text().split("Titolo del capitolo di prova", 1)[1]
            self.assertEqual(printed.split()[0], str(chapter_page))


if __name__ == "__main__":
    unittest.main()
