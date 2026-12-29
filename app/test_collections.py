"""Verify the reading paths against the catalog we actually ship."""
from collections import Counter
import unittest

from indexer import prepare
from server import connect, find, info


class CollectionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)
        groups = info(cls.db)["collections"]
        cls.guides = {group["slug"]: group for group in groups}

    def test_directory(self):
        g = self.guides
        self.assertEqual(Counter(item["mode"] for item in g.values()), {"Discover": 20, "Learn": 20})
        self.assertTrue({"essential-novels", "gothic-fiction", "adventures-at-sea", "philosophy",
                         "russian-classics", "jane-austen", "science-fiction-pioneers", "mystery"} <= g.keys())
        self.assertEqual({h["time"] for h in g.values()}, {"short", "evening", "weekend", "project"})
        self.assertEqual({h["style"] for h in g.values()},
                         {"comparison", "tour", "shelf", "exhibition", "timeline", "data"})
        self.assertEqual(set(g), {slug for h in g.values() for slug in h["next"]})
        self.assertTrue(all(h["hero"]["title"] for h in g.values()))

    def test_chapter_paths_and_links(self):
        for slug, g in self.guides.items():
            with self.subTest(slug=slug):
                self.assertTrue(g["description"] and g["intro"] and g["subject"])
                self.assertGreaterEqual(len(g["chapters"]), 2)
                self.assertTrue(any(c.get("prompt") for c in g["chapters"]))
                self.assertGreaterEqual(len(set(g["next"])), 2)
                self.assertGreater(find(self.db, {"q": g["query"], "limit": 1})["total"], 0)
                books = {b["id"]: b for b in g["books"]}
                self.assertIn(g["pick"], books)
                for chapter in g["chapters"]:
                    self.assertTrue(chapter["title"] and chapter["intro"] and chapter["items"])
                    for item in chapter["items"]:
                        book = books[item["id"]]
                        self.assertTrue(item["note"].strip())
                        if book["dataset"]:
                            if not book["dataset"].get("chart"):
                                self.assertNotIn("focus", item)
                                self.assertTrue(book["dataset"]["url"].startswith("https://"))
                                continue
                            labels = book["dataset"]["chart"]["labels"]
                            if "focus" in item:
                                self.assertIn(str(item["focus"]), {s[:4] for s in labels})

    def test_flagships(self):
        for slug in ("adventures-at-sea", "moon", "great-depression", "cold-war", "impressionism", "good-life"):
            with self.subTest(slug=slug):
                group = self.guides[slug]
                self.assertGreaterEqual(len(group["chapters"]), 3)
                books = group["books"]
                self.assertTrue(any(b["art"] for b in books))
                self.assertTrue(any(b["ebook"] for b in books))
                if slug in ("great-depression", "adventures-at-sea", "good-life"):
                    for kind in ("kind", "dataset", "audio"):
                        self.assertTrue(any(b[kind] for b in books), kind)
        self.assertTrue(all(b["cover"] for b in self.guides["impressionism"]["books"] if b["art"]))
        # The old Gutenberg edition 2701 still leads to the grouped text and recordings.
        whale = next(b for b in self.guides["adventures-at-sea"]["books"] if b["id"] == "pg15")
        self.assertTrue(whale["ebook"] and whale["audio"])
