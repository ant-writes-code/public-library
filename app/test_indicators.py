"""Offline checks of standalone charts, provenance, transformations and import guards."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dataset_catalog import validate
from datasets import indicator_import as indicators


class IndicatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "datasets" / "indicators.json"
        cls.rows = {row["id"]: row for row in json.loads(path.read_text(encoding="utf8"))}

    def at(self, key, year):
        chart = self.rows[key]["chart"]
        pos = chart["labels"].index(str(year))
        return [s["values"][pos] for s in chart["series"]]

    def test_reviewed_sources_and_terms(self):
        self.assertEqual(33, len(self.rows))
        self.assertEqual({k for k in self.rows if not k.startswith("owid-")},
                         {"census-first-marriage", "gcat-orbit", "bls-annual-unemployment", "omb-defense"})
        expected = {f"https://github.com/{repo}/tree/{rev}"
                    for repo, rev, _, _ in indicators.SNAPSHOTS.values()}
        self.assertEqual(expected, {r["url"] for r in self.rows.values()
                                    if not r["url"].startswith(indicators.owid_import.BASE)})
        for name, row in self.rows.items():
            with self.subTest(name=name):
                validate(row)
                credits = " ".join(row["credits"])
                self.assertIn("Library", credits)
                self.assertRegex(credits, r"public domain|Public domain|CC BY")
                if row["source"] == "Our World in Data":
                    self.assertIn(indicators.BY, credits)
                    self.assertIn("Our World in Data", credits)
                if row["source"] == "FAOSTAT":
                    self.assertIn(indicators.FAO_TERMS, credits)
                if row["source"] == "CDC":
                    self.assertIn(indicators.CDC_NOTE, credits)
        self.assertIn("© British Crown Copyright", self.rows["owid-1902"]["credits"][0])
        self.assertIn("https://doi.org/10.1093/jopres/xjag046", self.rows["owid-5539"]["credits"][1])

    def test_scoped_owid_columns_and_coverage(self):
        keys = {1874, 2898, 2822, 4865, 306, 2659, 651, 1937, 928}
        self.assertEqual(keys, set(indicators.ARCHIVED))
        for key in keys:
            row = self.rows[f"owid-{key}"]
            self.assertTrue(row["url"].startswith(indicators.owid_import.BASE))
            _, first, last, step, names, *_ = indicators.ARCHIVED[key]
            self.assertEqual(row["chart"]["labels"], list(map(str, range(first, last + 1, step))))
            self.assertEqual([line["name"] for line in row["chart"]["series"]], names)
        self.assertEqual(["United States"], self.rows["owid-4865"]["places"])
        self.assertIn(indicators.IGO, self.rows["owid-2898"]["credits"][0])
        self.assertEqual(self.at("owid-2822", 1790), [201655, 3727559])
        self.assertEqual(self.at("owid-2659", 1933)[2], 25)
        self.assertEqual(self.rows["owid-2659"]["priority"], 5)
        self.assertEqual(self.rows["owid-1902"]["priority"], 14)

    def test_featured_charts(self):
        for key, year in [("gcat-orbit", 1969), ("omb-defense", 1944), ("bls-annual-unemployment", 2010),
                          ("owid-2855", 1918), ("owid-1836", 1963), ("owid-2723", 2019)]:
            chart = self.rows[key]["chart"]
            self.assertEqual(chart["labels"][chart["focus"]], str(year))
        self.assertEqual(self.at("gcat-orbit", 1969), [82, 41])
        self.assertEqual(self.at("omb-defense", 1944), [37])
        self.assertEqual(self.at("bls-annual-unemployment", 2010), [9.6])
        self.assertEqual(self.at("owid-2723", 2019), [16.4])
        self.assertEqual(self.at("owid-1836", 1968), [22231])
        for a, b in zip(self.at("owid-2855", 1917), self.at("owid-2855", 1918)):
            self.assertAlmostEqual(a - b, 11.8)

    def test_distinct_definitions_and_transformations(self):
        self.assertEqual(self.at("owid-3086", "1989 Q3"), [60.8, 22.8])
        self.assertEqual(self.at("owid-5539", 1989), [54799])
        self.assertEqual(self.at("owid-2908", 1951), [round(100 * (2536927035 - 2493092848) / 2493092848, 4)])
        self.assertEqual(self.rows["owid-2753"]["end"], 2023)
        self.assertEqual(self.rows["owid-355"]["end"], 2020)
        self.assertEqual(self.rows["owid-204"]["end"], 2019)
        self.assertEqual(self.rows["owid-675"]["chart"]["labels"], ["2010", "2015", "2020", "2025"])
        self.assertEqual(self.at("owid-553", 1990), [-1.552])
        self.assertEqual(self.at("owid-3116", 2025), [12.913])
        self.assertEqual(self.at("owid-3115", 2025), [23.285])
        self.assertEqual(self.at("owid-1902", 2024), [1.1874])
        self.assertIn("1961–1990", self.rows["owid-1902"]["unit"])

    def test_reject_unreviewed_or_incomplete_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "world.csv").write_bytes(b"new data")
            with self.assertRaisesRegex(ValueError, "Unexpected revision"):
                indicators.read_table("wheat-production", Path(tmp))
        row = {"year": "2010", "amount": "8"}
        with self.assertRaises(KeyError):
            indicators.column([row], "amount", 2010, 2011)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            indicators.column([row, row], "amount", 2010, 2010)
        with self.assertRaisesRegex(ValueError, "finite"):
            indicators.column([dict(row, amount="nan")], "amount", 2010, 2010)
        changed = dict(self.rows["owid-1874"], places=["France"])
        with patch.object(indicators.owid_import, "build", return_value=[changed]):
            with self.assertRaisesRegex(ValueError, "Unreviewed archive selection"):
                next(indicators.archived_records(b"example"))


if __name__ == "__main__":
    unittest.main()
