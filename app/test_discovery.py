"""End-to-end search tests against the bundled offline index."""
import json
import unittest
from unittest.mock import patch

from indexer import ROOT, COVER_LIMIT, prepare, set_covers
from server import connect, details, find, info


class DiscoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)

    def test_index(self):
        meta = info(self.db)
        self.assertGreater(meta["total"], 90000)
        self.assertGreater(len(meta["languages"]), 60)
        self.assertIn("Science Fiction", [c["name"] for c in meta["categories"]])
        for group in meta["collections"]:
            self.assertGreater(len(group["books"]), 3)
        self.assertEqual(self.db.execute("PRAGMA quick_check").fetchone()[0], "ok")

    def test_search(self):
        for query in ("Pride Prejudice", "karen savage", "Jane Austen", "austen courtship"):
            items = find(self.db, {"q":query})["books"]
            self.assertIn("pg1342", [i["id"] for i in items[:4]])
        self.assertEqual(find(self.db, {"q":"frankenstien"})["suggestion"], "frankenstein")
        self.assertEqual(find(self.db, {"q":"% * ! \" --"})["total"], 0)

    def test_filter_one_version(self):
        saved = {"ids": json.dumps(["pg1342"])}
        self.assertEqual(find(self.db, {**saved, "language":"Spanish", "format":"ebook"})["total"], 0)
        self.assertEqual(find(self.db, {**saved, "language":"Spanish", "format":"audio", "voice":"solo"})["total"], 1)
        self.assertEqual(find(self.db, {**saved, "source":"Standard Ebooks", "language":"Finnish"})["total"], 0)
        b = details(self.db, "pg1342")
        self.assertEqual(b["year"], 1813)
        self.assertIn("/works/OL66554W", b["openlibrary"])
        self.assertIn("Q170583", b["wikidata"])
        self.assertEqual(b["editions"][0]["based_on"], ["42671"])
        self.assertTrue(any(r["narrators"] == ["Karen Savage"] for r in b["recordings"]))

    def test_pagination_and_popularity(self):
        a = find(self.db, {"sort":"popular","limit":"6"})
        b = find(self.db, {"sort":"popular","limit":"6","offset":"6"})
        rows = a["books"] + b["books"]
        self.assertEqual(len({r["id"] for r in rows}),12)
        counts = [r["downloads"] for r in rows]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_covers(self):
        allowed = {r[0] for r in self.db.execute("""
            SELECT id FROM (
                SELECT id, row_number() OVER (PARTITION BY name ORDER BY downloads DESC, id) n
                FROM categories JOIN works ON works.id=categories.work
            ) WHERE n<=100
        """)}
        art = dict(self.db.execute("SELECT id,cover FROM works WHERE cover IS NOT NULL AND NOT artwork"))
        self.assertTrue(art.keys() <= allowed)
        self.assertIn("pg1342",art)
        self.assertLessEqual(sum((ROOT / path).stat().st_size for path in art.values()), COVER_LIMIT)
        with patch("indexer.COVER_LIMIT", 1):
            self.assertEqual(set_covers(self.db, art), 0)

    def test_cross_format_topic_and_video_previews(self):
        result = find(self.db, {"q": "Great Depression", "group": "1"})
        video = result["groups"]["video"]
        books = result["groups"]["books"]
        datasets = result["groups"]["dataset"]
        self.assertEqual(result["total"], video["total"] + books["total"] + datasets["total"] + result["groups"]["art"]["total"])
        self.assertGreaterEqual(video["total"], 35)
        self.assertEqual({b["kind"] for b in video["books"]},
                         {"Documentary", "Course", "Historical footage", "Film"})
        self.assertIn("course-yale-econ-252", [b["id"] for b in video["books"]])
        for wid in ("pg5038", "pg5767"):
            work = next(b for b in books["books"] if b["id"] == wid)
            self.assertEqual((work["ebook"], work["audio"]), (1, 1))
        self.assertEqual(find(self.db, {"q": "The Great Depression", "format": "video"})
                         ["books"][0]["title"], "The Great Depression")

    def test_video_catalog(self):
        import video_catalog

        works = list(video_catalog.works())
        meta = info(self.db)
        self.assertEqual(set(meta["videoSources"]), set(video_catalog.HOSTS))
        self.assertEqual(len({w["id"] for w in works}), meta["videoTotal"])
        self.assertEqual(find(self.db, {"format": "video"})["total"], len(works))
        self.assertEqual(find(self.db, {"format": "books"})["total"],
                         meta["total"] - len(works) - meta["datasetTotal"] - meta["artTotal"])
        self.assertEqual(find(self.db, {"format": "audio", "source": "NASA"})["total"], 0)
        self.assertEqual(find(self.db, {"format": "video", "voice": "multi"})["total"], 0)

    def test_video_copies_courses_and_adaptations(self):
        river = details(self.db, "loc-2007640253")
        self.assertEqual({v["source"] for v in river["videos"]},
                         {"Library of Congress", "Internet Archive"})
        for v in river["videos"]:
            rows = find(self.db, {"q": "The River", "source": v["source"]})["books"]
            self.assertIn(river["id"], [b["id"] for b in rows])
        courses = find(self.db, {"q": "financial regulation 1929", "kind": "Course"})
        self.assertIn("course-yale-econ-252", [b["id"] for b in courses["books"]])
        matches = find(self.db, {"q": "Frankenstein Shelley", "group": "1"})["groups"]
        self.assertIn("pg84", [b["id"] for b in matches["books"]["books"]])
        self.assertIn("Film", [b["kind"] for b in matches["video"]["books"]])
