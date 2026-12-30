from unittest import TestCase
from unittest.mock import patch
import httpx
from research import Search, research
from pydantic import ValidationError


class Research(TestCase):
    def test_empty(self):
        with self.assertRaises(ValidationError):
            Search(query="  ")

    @patch("research.fetch")
    def test_partial(self, fetch):
        def answer(url, **params):
            if "wikipedia" in url:
                raise httpx.TimeoutException("offline")
            item = dict(title="Water", doi="10.0000/test", abstractText="<b>Evidence</b>")
            return {"resultList": {"result": [item, item, dict(item, abstractText=None)]}}
        fetch.side_effect = answer
        result = research(Search(query="water"))
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(result["sources"][0]["excerpt"], "Evidence")
        self.assertIn("Wikipedia", result["warnings"][0])

    @patch("research.fetch")
    def test_web(self, fetch):
        fetch.return_value = {"query":{"pages":[dict(pageid=32,index=1,title="Test",extract="Example")]}}
        result = research(Search(query="water"))
        self.assertTrue(result["sources"][0]["url"].endswith("=32"))
        self.assertIn("Europe PMC", result["warnings"][0])
