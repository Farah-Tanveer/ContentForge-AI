import io
import unittest
from unittest.mock import patch
from docx import Document
from editorial import export, pipeline, inspect_sources
from forge import Brief


class Editorial(unittest.TestCase):
    def test_export(self):
        b = Brief(topic="Test", body="# Intro\n> Note\nHi")
        doc = Document(io.BytesIO(export(b, "Yellow")))
        self.assertTrue(doc.paragraphs[1].runs[0].bold)
        self.assertTrue(doc.paragraphs[2].runs[0].font.highlight_color)
        self.assertEqual(doc.paragraphs[3].text, "Hi")

    def test_sources(self):
        line = "one two three four five six seven eight"
        self.assertEqual(len(inspect_sources(line + " [2]", line)), 2)
        self.assertFalse(inspect_sources("Hello [1]", line))

    @patch("editorial.httpx.post")
    def test_consent(self, post):
        result = pipeline.invoke({"brief": Brief(topic="Clouds", provider="Azure",
                                                 audience="Students", length="100")})
        self.assertTrue(result["questions"])
        post.assert_not_called()

    def test_video_link(self):
        url = "https://www.youtube.com/watch?v=abcdefgh123&t=63s"
        b = Brief(topic="Example",body="> Clip candidate · Verify visuals " + url)
        doc = Document(io.BytesIO(export(b, "Green")))
        self.assertEqual(doc.paragraphs[1].hyperlinks[0].address, url)
