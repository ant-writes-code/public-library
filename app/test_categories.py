"""Check the Categories directory against the index and the results its links open."""
from collections import defaultdict
import subprocess
import sys
import unittest

import discovery
from indexer import ROOT, prepare
from server import connect, details, find, info


SHELVES = {"books", "video", "dataset", "art"}


class CategoriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)
        cls.info = info(cls.db)
        cls.areas = {a["slug"]: a for a in cls.info["areas"]}
        cls.profiles = cls.info["profiles"]
        cls.by_name = {p["name"]: p for p in cls.profiles}
        cls.rules = discovery.dictionary()

    def search(self, **params):
        return find(self.db, {"limit": 1, **params})

    def check_image(self, wid):
        row = self.db.execute("SELECT cover FROM works WHERE id=?", (wid,)).fetchone()
        self.assertTrue(row and row[0] and (ROOT / row[0]).is_file(), wid)

    def test_area_links_and_picks(self):
        self.assertEqual(len(self.areas), len(self.info["areas"]))
        self.assertEqual(len(self.areas), 12)
        guides = {g["slug"] for g in self.info["collections"]}
        self.assertEqual(guides, {slug for a in self.areas.values() for slug in a["guides"]})
        tools = {"time", "movements", "people", "indicators", "places", "sources", "formats", "az"}
        for slug, area in self.areas.items():
            with self.subTest(area=slug):
                self.assertTrue(area["intro"] and area["topics"] and area["guides"] and area["tools"])
                self.assertFalse(set(area["guides"]) - guides)
                self.assertFalse(set(area["tools"]) - tools)
                self.assertFalse(set(area.get("videoKinds", [])) - set(self.info["videoKinds"]))
                for name in area["topics"]:
                    self.assertIn(slug, self.by_name[name]["areas"], name)
                    self.assertTrue(self.by_name[name]["total"], name)
                self.check_image(area["image"])
                self.assertIn(area["image"], area["picks"])
                self.assertEqual(len(area["picks"]), len(set(area["picks"])))
                formats = set()
                for wid in area["picks"]:
                    work = details(self.db, wid)
                    self.assertIsNotNone(work, wid)
                    self.assertIn(slug, work["_areas"], wid)
                    formats.add("art" if work["art"] else "dataset" if work["dataset"]
                                else "video" if work["kind"] else "books")
                self.assertIn(area["lead"], formats)
                self.assertTrue({"books", "video", "art"} <= formats)

    def test_every_shelf_is_reachable(self):
        tags = {name for a in self.areas.values() for name in a["tags"]}
        self.assertEqual(tags | {"Reference", "Other"}, {c["name"] for c in self.info["categories"]})
        # The two extra links on the Subjects page must reach every work outside the areas.
        missing = self.db.execute("""
            SELECT id FROM works WHERE rowid NOT IN (SELECT work FROM area_hits)
              AND id NOT IN (SELECT work FROM categories WHERE name IN ('Reference','Other')) LIMIT 1
        """).fetchone()
        self.assertIsNone(missing)
        for tag in ("Reference", "Other"):
            self.assertGreater(self.search(category=tag)["total"], 0)

    def test_profile_links_and_index_order(self):
        self.assertEqual(len(self.by_name), len(self.profiles))
        self.assertGreaterEqual(sum(p["total"] > 0 for p in self.profiles), 518)
        self.assertEqual(len(self.profiles), len(self.rules.topics))
        for n, (profile, (_, record)) in enumerate(zip(self.profiles, discovery.records(), strict=True)):
            name = profile["name"]
            with self.subTest(topic=name):
                self.assertEqual(name, record["name"])
                self.assertEqual(name, self.rules.topics[n]["name"])
                self.assertTrue(profile["areas"])
                self.assertFalse(set(profile["areas"]) - self.areas.keys())
                if profile.get("role") or profile["kind"] in ("Artist", "Person", "US president"):
                    self.assertIn("people", profile["areas"])
                    self.assertTrue(profile["total"])
                for alias in [name, *profile.get("aliases", [])]:
                    self.assertEqual(self.rules.resolve(alias), (n, []), alias)
                refs = record.get("feature", []) + record.get("charts", [])
                if profile.get("image"):
                    self.check_image(profile["image"])
                    refs.append(profile["image"])
                for wid in refs:
                    work = details(self.db, wid)
                    self.assertIsNotNone(work, wid)
                    self.assertIn(n, [hit[0] for hit in work["_topics"]], wid)
                for link in profile["related"]:
                    target, _ = self.rules.resolve(link)
                    if target is not None:
                        self.assertGreater(self.profiles[target]["total"], 0, link)
                    else:
                        phrase = f'"{discovery.fold(link)}"'
                        self.assertTrue(self.db.execute(
                            "SELECT 1 FROM search WHERE search MATCH ? LIMIT 1", (phrase,)).fetchone(), link)

    def test_topic_works_inherit_areas(self):
        memberships = defaultdict(set)
        for work, slug in self.db.execute("SELECT work,area FROM area_hits"):
            memberships[work].add(slug)
        parents = [set(p["areas"]) for p in self.profiles]
        for work, n in self.db.execute("SELECT work,topic FROM topic_hits"):
            self.assertTrue(parents[n] <= memberships[work], (work, self.profiles[n]["name"]))

    def test_format_and_source_filters(self):
        counts = self.info["formatCounts"]
        self.assertEqual(set(counts), SHELVES | {"ebook", "audio"})
        self.assertEqual(sum(counts[f] for f in SHELVES), self.info["total"])
        for fmt, total in counts.items():
            self.assertEqual(self.search(format=fmt)["total"], total, fmt)
        self.assertEqual(counts["ebook"] + counts["audio"] - self.search(format="both")["total"],
                         counts["books"])
        sources = self.info["sourceCounts"]
        self.assertEqual(set(sources), {r[0] for r in self.db.execute("SELECT DISTINCT source FROM versions")})
        for source, total in sources.items():
            self.assertEqual(self.search(source=source)["total"], total, source)

    def test_mixed_area_results(self):
        for slug, area in self.areas.items():
            with self.subTest(area=slug):
                result = self.search(area=slug, group="1")
                self.assertEqual(result["total"], area["total"])
                groups = result["groups"]
                self.assertIn(area["lead"], groups)
                self.assertEqual(sum(g["total"] for g in groups.values()), area["total"])
                for fmt in SHELVES:
                    self.assertEqual(groups.get(fmt, {}).get("total", 0), area["counts"][fmt], fmt)
                for fmt in ("ebook", "audio"):
                    self.assertEqual(self.search(area=slug, format=fmt)["total"], area["counts"][fmt], fmt)

    def test_profile_counts(self):
        for profile in self.profiles:
            name = profile["name"]
            with self.subTest(topic=name):
                self.assertEqual(self.search(q=name)["total"], profile["total"])
                for fmt, total in profile["counts"].items():
                    self.assertEqual(self.search(q=name, format=fmt)["total"], total, fmt)

    def test_first_matching_work(self):
        for area, query, fmt, wid in [
            ("literature", "Austen", "audio", "pg1342"),
            ("art", "Dorothea Lange", "art", "met-266199"),
            ("performing", "Charlie Chaplin", "video", "ia-Brzdac1921"),
            ("science", "Darwin", "books", "pg34730"),
            ("philosophy", "Stoicism", "books", "pg2680"),
            ("geography", "Japan", "dataset", "maddison-jpn"),
            ("economics", "Great Depression", "dataset", "nber-m11025a"),
        ]:
            with self.subTest(area=area, query=query):
                result = self.search(q=query, area=area, format=fmt)
                self.assertEqual(result["books"][0]["id"], wid)

    def test_coverage_report(self):
        subprocess.run([sys.executable, "benchmark/categories.py", "--check"], cwd=ROOT, check=True)
