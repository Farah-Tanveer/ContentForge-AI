import base64
import io
import unittest
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from documents import extract


def encode(stream):
    return base64.b64encode(stream.getvalue()).decode()


class Documents(unittest.TestCase):
    def test_docx(self):
        file = io.BytesIO()
        doc = Document()
        doc.add_paragraph("First paragraph")
        doc.add_table(1,1).cell(0,0).text = "Table data"
        doc.save(file)
        result = extract("brief.docx",encode(file))
        self.assertIn("paragraph 2 | Table data", result["text"])

    def test_pdf(self):
        pdf = PdfWriter()
        page = pdf.add_blank_page(width=300,height=300)
        font = DictionaryObject({NameObject("/Type"):NameObject("/Font"),
                                 NameObject("/Subtype"):NameObject("/Type1"),
                                 NameObject("/BaseFont"):NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"):
            DictionaryObject({NameObject("/F1"):font})})
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 20 30 Td (Evidence) Tj ET")
        page[NameObject("/Contents")] = pdf._add_object(content)
        pdf.add_blank_page(width=300,height=300)
        stream = io.BytesIO()
        pdf.write(stream)
        result = extract("test.pdf", encode(stream))
        self.assertIn("page 1 | Evidence", result["text"])
        self.assertEqual(result["skipped"], ["page 2"])

    def test_invalid(self):
        for name in ("test.pdf", "test.docx", "test.exe"):
            with self.assertRaises(ValueError):
                extract(name,"invalid!")
