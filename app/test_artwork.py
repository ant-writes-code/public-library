"""Artwork checks against the same index used to build the portable file."""
from collections import Counter
import json
import unittest

import art_catalog
from indexer import COVER_LIMIT, ROOT, TOP_N, prepare
from server import connect, details, find, info


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)

    def search(self, **params):
        return find(self.db, {"format": "art", **params})

    def test_sources_and_filters(self):
        meta = info(self.db)
        self.assertEqual(set(meta["artSources"]), {name for name, _ in art_catalog.SOURCES.values()})
        self.assertEqual(meta["artTotal"], self.search()["total"])
        for source in meta["artSources"]:
            self.assertGreater(self.search(source=source)["total"], 50)
        params = dict(artist="Claude Monet", movement="Impressionism", medium="Painting",
                      period="1800-1899", rights="public", country="France", illustrated="1")
        self.assertIn("nga-61379", {w["id"] for w in self.search(**params)["books"]})
        self.assertEqual(self.search(**{**params, "period": "1700-1799"})["total"], 0)
        self.assertEqual(self.search(language="English")["total"], 0)
        self.assertGreater(self.search(period="-9999-1499")["total"], 0)
        self.assertEqual(self.search(q="Q2395218")["books"][0]["id"], "nga-61379")
        monet = details(self.db, "nga-61379")
        self.assertIn("genre art", monet["subjects"])  # exact Wikidata genre join
        self.assertEqual(monet["art"]["artistId"], "Q296")

    def test_topics_and_credits(self):
        for query, wid in [("Pop Art", "moma-79809"), ("Pointillism", "aic-27992"),
                           ("Art Deco architecture", "moma-46897"), ("Afrofuturism", "aic-237293"),
                           ("Caravaggio", "met-435844"), ("Indian miniature painting", "cma-1971-78")]:
            self.assertEqual(self.search(q=query)["books"][0]["id"], wid)
        self.assertTrue(all(b["author"] == "Frida Kahlo" for b in self.search(q="Frida Kahlo")["books"]))
        for q in ("Cold War", "Civil War", "Vietnam War", "Great Depression", "WWI", "WWII"):
            result = find(self.db, {"q": q, "group": "1"})
            self.assertEqual(set(result["groups"]), {"art", "books", "video", "dataset"})
            self.assertTrue(all(b["art"] for b in result["groups"]["art"]["books"]))
            self.assertFalse(any(b["art"] for b in result["groups"]["books"]["books"]))

    def test_versions_and_distinct_objects(self):
        entry = details(self.db, "met-485540")
        copy, = entry["art"]["alternate"]
        self.assertIn("1931", copy["date"])
        self.assertIn("1950", entry["art"]["date"])
        for source in (copy["source"], entry["art"]["source"]):
            results = self.search(ids=json.dumps([entry["id"]]), source=source)
            self.assertEqual(results["total"], 1)
        self.assertNotEqual(details(self.db, "nga-7")["title"], details(self.db, "nga-8")["title"])
        self.assertEqual(self.search(ids='["nga-7","nga-8"]')["total"], 2)

    def test_permissions_and_quota(self):
        row = art_catalog.read("met")[0]
        for bad in (dict(url="https://www.metmuseum.org.invalid/object"),
                    dict(image="https://images.metmuseum.org/1", publicDomain=False),
                    dict(image="https://invalid.example/2", publicDomain=True)):
            with self.assertRaises(ValueError):
                art_catalog.validate({**row, **bad}, "met")
        positions = Counter()
        covered = 0
        for path, item in self.db.execute(
                "SELECT cover,details FROM works WHERE artwork ORDER BY priority,title,id"):
            art = json.loads(item)["art"]
            tags = art["movements"] or [art["medium"]]
            positions.update(tags)
            if path:
                covered += 1
                self.assertTrue(art["publicDomain"])
                self.assertTrue((ROOT / path).is_file())
                self.assertLessEqual(min(positions[t] for t in tags), TOP_N)
        self.assertGreater(covered, 100)
        self.assertEqual(covered, info(self.db)["artCovers"])
        self.assertLessEqual(info(self.db)["coverBytes"], COVER_LIMIT)
