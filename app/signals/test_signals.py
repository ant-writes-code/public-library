import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from signals import refresh


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.pg = "1342"
        self.book = {"wikipedia": "https://en.wikipedia.org/wiki/Pride_and_Prejudice"}
        self.page = {"ns": 0, "pageprops": {"wikibase_item": "Q170583"},
                     "extract": "A novel by Jane Austen.\nMore.", "lastrevid": 135}
        self.doc = {"key": "/works/OL66554W", "id_project_gutenberg": [1342],
                    "first_publish_year": 1813, "ratings_average": 4.555, "ratings_count": 100}

    def lookup(self, url, **params):
        if url == refresh.WIKIPEDIA:
            return {"query": {"pages": [self.page]}}
        if url == refresh.WIKIDATA:
            self.assertEqual(params["ids"], "Q170583")
            claims = [{"mainsnak": {"datavalue": {"value": "OL66554W"}}},
                      {"mainsnak": {"datavalue": {"value": "OL123M"}}}]
            return {"entities": {"Q170583": {"claims": {"P648": claims}}}}
        self.assertEqual(url, refresh.OPENLIBRARY)
        self.assertIn(params["q"], ("key:/works/OL66554W", "id_project_gutenberg:1342"))
        return {"docs": [self.doc]}

    def test_snapshot(self):
        books = json.loads((refresh.ROOT / "books.json").read_text(encoding="utf-8"))
        self.assertEqual(len(books), 77977)
        self.assertEqual(books[self.pg]["downloads"], 92780)
        self.assertEqual(books[self.pg]["wikipedia"], books["42671"]["wikipedia"])
        self.assertTrue(all(isinstance(item["downloads"], int)
                            and item["downloads"] >= 0 for item in books.values()))

    def test_context(self):
        row = refresh.enrich(self.lookup, self.pg, self.book)
        self.assertEqual(row["summary"], "A novel by Jane Austen.")
        self.assertTrue(row["revision"].endswith("oldid=135"))
        self.assertTrue(row["wikidata"].endswith("/Q170583"))
        self.assertTrue(row["openlibrary"].endswith("/OL66554W"))
        self.assertEqual(row["year"], 1813)
        self.assertEqual(row["ratingsCount"], 100)

    def test_ambiguous_articles_and_mismatched_editions(self):
        self.page["pageprops"]["disambiguation"] = ""
        self.assertEqual(refresh.wikipedia(self.lookup, self.book), {})
        self.doc["id_project_gutenberg"] = ["999"]
        self.assertEqual(refresh.enrich(self.lookup, self.pg, self.book), {})

    def test_cache_hit_does_not_use_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "online.json"
            argv = ["refresh.py", "--ids", self.pg, "--contact", "https://example.com"]
            with patch.object(refresh, "CACHE", cache), patch("sys.argv", argv), \
                    patch("sys.stdout"), patch.object(refresh, "enrich", return_value={"year": 1813}) as enrich:
                self.assertEqual(refresh.main(), 0)
                self.assertEqual(refresh.main(), 0)
                self.assertEqual(enrich.call_count, 1)
                self.assertEqual(json.loads(cache.read_text())[self.pg]["year"], 1813)

    def test_source_failure_preserves_cached_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "online.json"
            record = {self.pg: {"year": 1813, "fetched": 0}}
            cache.write_text(json.dumps(record))
            argv = ["refresh.py", "--ids", self.pg, "--contact", "https://example.com"]
            with patch.object(refresh, "CACHE", cache), patch("sys.argv", argv), \
                    patch.object(refresh, "urlopen", side_effect=OSError("offline")), \
                    patch("sys.stderr"), patch("sys.stdout"):
                self.assertEqual(refresh.main(), 1)
                self.assertEqual(json.loads(cache.read_text()), record)
