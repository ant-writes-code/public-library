"""Check relevance at the level of individual formats, beyond the first card."""
import json
import unittest

import discovery
from indexer import prepare
from server import connect, find


class TopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)
        cls.rules = discovery.dictionary()

    def search(self, q, **opts):
        return find(self.db, {"q": q, "group": "1", **opts})

    def test_editorial_references_and_periods(self):
        ids = {row[0] for row in self.db.execute("SELECT id FROM works")}
        for _, record in discovery.records():
            for wid in record.get("feature", []) + record.get("charts", []):
                self.assertIn(wid, ids, record["name"])
        data = {row[0]: json.loads(row[1]) for row in self.db.execute(
            "SELECT rowid,json_extract(details,'$.dataset') FROM works WHERE data_start IS NOT NULL")}
        for n, work in self.db.execute("SELECT topic,work FROM topic_hits"):
            if work not in data:
                continue
            topic, dataset = self.rules.topics[n], data[work]
            if not topic.get("years"):
                continue
            # Check observed points, including sparse census years and gaps between terms.
            years = dataset.get("observationYears") or range(dataset["start"], dataset["end"] + 1)
            if "chart" in dataset:
                years = [int(label[:4]) for label in dataset["chart"]["labels"]]
            terms = topic.get("terms", [topic["years"]])
            self.assertTrue(any(a <= y <= b for y in years for a, b in terms), (work, topic["name"]))

    def test_wars_do_not_share_books(self):
        sets = []
        for aliases, lead in [(("WWI", "WW1", "World War I", "First World War", "1914–18"), "pg18910"),
                              (("WWII", "WW2", "World War 2", "World War II", "Second World War"), "pg69698")]:
            sizes = set()
            for q in aliases:
                result = self.search(q)
                sizes.add(result["total"])
                self.assertEqual(result["groups"]["books"]["books"][0]["id"], lead)
                self.assertGreater(result["groups"]["video"]["total"], 0)
                self.assertGreater(result["groups"]["dataset"]["total"], 0)
            self.assertEqual(len(sizes), 1)
            n, _ = self.rules.resolve(aliases[0])
            sets.append({w[0] for w in self.db.execute(
                "SELECT id FROM works w JOIN topic_hits h ON h.work=w.rowid "
                "WHERE topic=? AND kind IS NULL AND data_start IS NULL AND NOT artwork", (n,))})
        self.assertTrue(sets[0].isdisjoint(sets[1]))
        self.assertIn("pg62542", sets[1])
        self.assertIn("pg75011", sets[0])

    def test_dates_only_attach_to_selected_series(self):
        self.assertEqual(self.search("the Vietnam War")["total"], self.search("Vietnam War")["total"])
        self.assertEqual(self.search("Civil War", format="dataset", ids='["nhgis-expansion"]')["total"], 0)
        self.assertEqual(self.search("Cold War", format="dataset")["books"][0]["id"], "owid-5534")
        self.assertEqual(self.search("American Civil War", format="video")["books"][0]["id"], "course-yale-hist-119")
        self.assertEqual(self.search("WW2", keywords="1")["total"], 0)
        self.assertEqual(self.search("WW2", format="books", ids='["pg62542","pg75011"]')["total"], 1)
        recordings = self.search("WWI", format="audio", sort="title")["books"]
        self.assertTrue(recordings and all(b["audio"] for b in recordings))
        self.assertEqual(self.search("WWI", format="audio", sort="title", offset="1")["books"][0],
                         recordings[1])

    def test_presidencies(self):
        presidents = discovery.read("presidents")
        self.assertEqual(len(presidents), 45)
        for record in presidents:
            result = self.search(record["name"] + " presidency")
            self.assertEqual(result["topic"]["name"], record["name"])
            self.assertFalse(result["books"][0].get("dataset"))
        for q, wid in [("Kennedy administration", "pg3"), ("JFK", "pg3"), ("FDR's presidency", "pg104"),
                       ("presidency of George H. W. Bush", "pg5047"), ("George W Bush", "pg5049")]:
            self.assertEqual(self.search(q)["books"][0]["id"], wid)
        for book in self.search("JFK", format="video")["books"]:
            self.assertNotIn("STS-1", book["title"])

    def test_geography_and_refinements(self):
        for q, wid in [("UK GDP", "maddison-gbr"), ("Vietnam", "maddison-vnm"),
                       ("North Korea", "maddison-prk"), ("South Korea", "maddison-kor"),
                       ("Georgia GDP", "maddison-geo"), ("GDP Japan", "maddison-jpn")]:
            self.assertEqual(self.search(q, format="dataset")["books"][0]["id"], wid)
        for q in ("India climate", "Mexico climate"):
            self.assertEqual(self.search(q, format="dataset")["total"], 0)
        self.assertNotEqual(self.search("Georgia USA")["topic"]["name"], self.search("Georgia")["topic"]["name"])
        self.assertEqual(self.search("India", format="dataset", place="Indiana")["total"], 0)

    def test_movement_and_artist(self):
        self.assertEqual(self.search("Monet", format="books")["books"][0]["title"], "Claude Monet")
        movement = self.search("Impressionism")
        self.assertEqual(movement["groups"]["books"]["books"][0]["id"], "pg69533")
        self.assertIn("Claude Monet", movement["topic"]["related"])
        self.assertEqual(self.search("Art Nouveau", format="books")["books"][0]["id"], "pg49559")
        for q in ("Pop Art", "Art Deco", "Jackson Pollock", "Abstract Expressionism"):
            result = self.search(q)
            self.assertGreater(result["total"], 0)
            self.assertTrue(result["books"][0]["art"])
            self.assertNotIn("suggestion", result)
            for link in result["topic"]["related"]:
                self.assertGreater(self.search(link)["total"], 0, link)
