import io
import unittest
from docx import Document
from forge import Brief
from editorial import export


class Bibliography(unittest.TestCase):
    def test_styles(self):
        b = Brief(topic="Waves", body="Testing [2]. Again [2].", references="unused\npaper")
        evidence = {"paper": dict(title="Wave study", people=[dict(family="Jones", given="Alex")],
                                  year="2022", url="https://example.org/paper", journal="Test Journal")}
        for style, expected in [("APA","(Jones, 2022)"), ("MLA","(Jones)"), ("IEEE","[1]")]:
            with self.subTest(style=style):
                doc = Document(io.BytesIO(export(b,"Green",style,evidence)))
                self.assertEqual(doc.paragraphs[1].text.count(expected), 2, doc.paragraphs[1].text)
                self.assertIn("Jones", doc.paragraphs[-1].text)
                self.assertEqual(len(doc.paragraphs), 4)

    def test_missing(self):
        with self.assertRaises(ValueError):
            export(Brief(body="Test [1]",references="changed"),"Green","APA",{})
