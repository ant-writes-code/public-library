"""Fast catalog contracts on a slice of the actual compact snapshots."""
from unittest import TestCase
from unittest.mock import patch

import catalog


class CatalogTest(TestCase):
    @classmethod
    def setUpClass(cls):
        def keep(row):
            return any(x in row[1].casefold() for x in (
                "pride and prejudice", "orgullo y prejuicio", "ylpeys ja",
                "the republic", "the art of war", "frankenstein",
                "crime and punishment", "little women", "oliver twist", "dorian gray",
                "tom sawyer", "tom sawyers", "meditations", "thoughts of marcus aurelius",
            ))

        sample = {source: [row for row in catalog.rows(source) if keep(row)]
                  for source in ("gutenberg", "librivox")}
        with patch("catalog.rows", side_effect=sample.__getitem__):
            cls.works = {work["id"]: work for work in catalog.works()}

    def test_recording_versions(self):
        work = self.works["pg1342"]
        self.assertIn("Spanish", work["languages"])
        self.assertIn("Finnish", work["languages"])
        audio = work["recordings"]
        solo = next(r for r in audio if r["narrators"] == ["Karen Savage"])
        self.assertEqual(solo["sections"], 61)
        self.assertEqual(solo["seconds"], 38768)
        self.assertEqual(solo["url"], "https://librivox.org/pride-and-prejudice-by-jane-austen-2/")
        self.assertTrue(any("dramatic reading" in r["label"] for r in audio))
        self.assertFalse(any("A Play" in r["label"] for r in audio))
        self.assertTrue(any(e["editor"] == "R. W. Chapman" for e in work["editions"]))
        self.assertIn("pg37431", self.works)  # Play and novel retained separately

    def test_edition_credits_and_titles(self):
        self.assertIn("Science Fiction", self.works["pg84"]["categories"])
        self.assertIn("History", self.works["pg132"]["categories"])
        self.assertEqual(self.works["pg150"]["editions"][0]["translator"], "Benjamin Jowett")
        self.assertEqual(self.works["pg2554"]["editions"][0]["translator"], "Constance Garnett")
        self.assertTrue(any(e["url"].endswith("/37106") for e in self.works["pg514"]["editions"]))

    def test_reviewed_publications_keep_provenance(self):
        def edition(work_id, number):
            return next(e for e in self.works[work_id]["editions"] if e["url"].endswith(f"/{number}"))

        french = edition("pg84", 62405)
        self.assertEqual(french["language"], "French")
        self.assertIn("Volume 2 (of 3)", french["label"])
        self.assertIn("Vol. 3", edition("pg730", 47531)["label"])
        self.assertEqual(edition("pg150", 55201)["translator"], "Benjamin Jowett")
        self.assertEqual(edition("pg174", 44238)["language"], "German")
        self.assertIn("Thoughts of Marcus Aurelius", edition("pg2680", 6920)["label"])
        self.assertIn("Part 3", edition("pg74", 7195)["label"])
        self.assertIn("pg93", self.works)  # Tom Sawyer, Detective is a sequel
        self.assertIn("pg13549", self.works)  # Jomini's Art of War
        self.assertIn("pg54161", self.works)  # Cicero's Republic

    def test_ambiguous_authors(self):
        self.assertNotEqual(catalog.group_key("Tales", "Various", "pg1"),
                            catalog.group_key("Tales", "Various", "pg2"))
        self.assertNotEqual(catalog.group_key("The Art of War", "Sunzi", "pg132"),
                            catalog.group_key("Art of War", "Niccolò Machiavelli", "lvabc"))
