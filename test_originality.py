import unittest
from unittest.mock import patch
from originality import compare, passages

TEXT = "The blue whale is the largest animal on the planet."
PARAPHRASE = "Earth's biggest living creature is a blue whale."
OTHER = "She baked bread in a warm kitchen yesterday."


class Originality(unittest.TestCase):
    @patch("originality.encode", side_effect=ImportError)
    def test_fallback(self, _):
        result = compare("> Note\n# Heading\n"+TEXT, OTHER+"\n"+TEXT.lower()+" https://example.org")
        self.assertFalse(result["semantic"])
        hit, = result["matches"]
        self.assertEqual((hit["line"],hit["source"],hit["url"]), (3,2,"https://example.org"))
        self.assertTrue(hit["exact"])
        self.assertIsNone(hit["cosine"])

    def test_scope(self):
        self.assertFalse(list(passages("> "+TEXT, True)))
        with self.assertRaises(ValueError):
            compare(TEXT,"")
        with self.assertRaises(ValueError):
            compare(TEXT,(OTHER+"\n")*321)

    @unittest.skipUnless(__import__('os').getenv("TEST_MINILM"),"optional local model")
    def test_real_model(self):
        result = compare(TEXT,PARAPHRASE+"\n"+OTHER)
        self.assertTrue(result["semantic"])
        match, = result["matches"]
        self.assertFalse(match["exact"])
        self.assertEqual(match["source"],1)
