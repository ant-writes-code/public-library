"""Offline tests for the agency snapshots, stable save keys and chart windows."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from dataset_catalog import contexts, validate
from datasets import federal_import as federal


class FederalChartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "datasets" / "federal.json"
        cls.rows = {r["id"]: r for r in json.loads(path.read_text(encoding="utf-8"))}

    def value(self, key, date):
        chart = self.rows[key]["chart"]
        return chart["series"][0]["values"][chart["labels"].index(date)]

    def test_credits_inputs_and_periods(self):
        self.assertEqual(Counter(r["source"] for r in self.rows.values()),
                         {"BEA": 43, "BLS": 36, "Census Bureau": 77, "Federal Reserve Board": 6, "OMB": 2})
        urls = {f"https://github.com/datasets/{repo}/blob/{revision}/{path}"
                for repo, (revision, path, _) in federal.INPUTS.items()}
        self.assertEqual({r["url"] for r in self.rows.values()}, urls)
        for key, row in self.rows.items():
            with self.subTest(key=key):
                validate(row)
                self.assertTrue(key.startswith("fred-"))
                self.assertNotIn("fred", json.dumps({k: v for k, v in row.items() if k != "id"}).lower())
                self.assertIn(row["author"], row["credits"][0])
                if row["source"] == "BLS":
                    self.assertIn(federal.BLS_NOTICE, row["credits"])
                labels = row["chart"]["labels"]
                self.assertEqual((row["start"], row["end"]), (int(labels[0][:4]), int(labels[-1][:4])))
                self.assertLessEqual(len(labels), 400)

    def test_compared_dates_and_topics(self):
        for key, (rank, base, focus) in federal.HIGHLIGHTS.items():
            row = self.rows["fred-" + key]
            chart = row["chart"]
            self.assertEqual(row["priority"], rank)
            self.assertEqual(chart["labels"][chart["baseline"]], base)
            self.assertEqual(chart["labels"][chart["focus"]], focus)
        self.assertIn("The Great Depression", {c["name"] for c in contexts(self.rows["fred-gdpca"])})
        self.assertIn("Global financial crisis", {c["name"] for c in contexts(self.rows["fred-unrate"])})
        self.assertNotIn("The Great Depression", {c["name"] for c in contexts(self.rows["fred-unrate"])})
        self.assertEqual(self.value("fred-gdpca", "1933"), 877.431)
        self.assertEqual(self.value("fred-cpiaucns", "1933-01"), 12.9)
        self.assertEqual(self.value("fred-indpro", "1932-07"), 3.6418)
        self.assertIn("2022", self.rows["fred-indpro"]["unit"])
        self.assertEqual(self.value("fred-gdpc1", "2020 Q2"), 19078)
        self.assertEqual(self.value("fred-houst", "2009-04"), 478)
        self.assertEqual(self.value("fred-unrate", "2020-04"), 14.8)
        self.assertEqual(self.rows["fred-unrate"]["chart"]["labels"][-1], "2025-09")

    def test_units_subsets_and_fiscal_years(self):
        self.assertEqual(self.value("fred-pmsave", "2020-04"), 5955.169)
        self.assertEqual(self.value("fred-ces9091000001", "2020-02"), 2857)
        self.assertEqual(self.value("fred-apu0000708111", "2025-03"), 6.227)
        self.assertEqual(self.rows["fred-apu0000708111"]["unit"], "Dollars per dozen")
        self.assertIn("May 2020", self.rows["fred-m1sl"]["note"])
        self.assertEqual(self.value("fred-mrtssm451211usn", "2020-04"), 173)
        self.assertEqual(self.value("fred-dgorder", "2020-04"), 165166)
        # Census rounds the headline and both components independently to millions.
        self.assertEqual(self.value("fred-ttlcons", "2020-04"), 1458956)
        parts = self.value("fred-tlprvcons", "2020-04") + self.value("fred-tlpblcons", "2020-04")
        self.assertAlmostEqual(self.value("fred-ttlcons", "2020-04"), parts, delta=1)
        self.assertEqual(self.rows["fred-tlamuscons"]["start"], 2002)
        for key, total in (("fred-fyfr", 5236421), ("fred-fyonet", 7011105)):
            self.assertEqual(self.rows[key]["end"], 2025)
            self.assertEqual(self.value(key, "2025"), total)
            self.assertNotIn("1976 TQ", self.rows[key]["chart"]["labels"])

    def test_windows_do_not_join_gaps_or_skip_periods(self):
        points = [("1999-12", 1), ("2000-01", 2), ("2000-03", 3), ("2000-04", 4)]
        self.assertEqual(federal.excerpt(points, "Monthly"), (points[2:], True))
        points = [(f"{year}-{month:02d}", 1) for year in range(1950, 2000) for month in range(1, 13)]
        self.assertEqual(federal.excerpt(points, "Monthly"), (points[-396:], False))
        for invalid in [("1950-01", 2), ("1950-13", 2), ("2000-01", float("nan"))]:
            with self.assertRaises(ValueError):
                federal.excerpt(points + [invalid], "Monthly")

    def test_changed_local_input_rejected_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gdp-us" / "data" / "quarter.csv"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"replacement")
            with self.assertRaisesRegex(ValueError, "Unexpected file content"):
                federal.rows("gdp-us", Path(directory))
