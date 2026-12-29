"""Offline checks for historical charts, including independent source boundaries."""
import json
from pathlib import Path
import unittest

from dataset_catalog import validate
from datasets import historical_import as history


class HistoricalChartsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "datasets" / "historical.json"
        cls.rows = {r["id"]: r for r in json.loads(path.read_text(encoding="utf-8"))}

    def observations(self, key, year):
        chart = self.rows[key]["chart"]
        i = chart["labels"].index(str(year))
        return {s["name"]: s["values"][i] for s in chart["series"]}

    def test_credits_and_periods(self):
        self.assertEqual(len(self.rows), 12)
        for row in self.rows.values():
            with self.subTest(series=row["id"]):
                validate(row)
                self.assertIn(row["author"], row["credits"][0])
                self.assertIn(row["source"], {"Federal Reserve Board", "Census Bureau", "USGS", "BEA"})
                step = 10 if row["source"] == "Census Bureau" else 1
                years = range(row["start"], row["end"] + 1, step)
                self.assertEqual(list(map(str, years)), row["chart"]["labels"])
                for line in row["chart"]["series"]:
                    self.assertEqual(len(line["values"]), len(years))

    def test_board_tables(self):
        for row in history.banks():
            self.assertEqual(self.rows[row["id"]], row)
            chart = row["chart"]
            self.assertEqual(chart["labels"][chart["baseline"]], "1929")
            self.assertEqual(chart["labels"][chart["focus"]], "1933")
        self.assertEqual(self.observations("board-bank-suspensions", 1933),
                         {"Total": 4000, "Fed members": 1275, "Nonmembers": 2725})
        self.assertEqual(self.observations("board-suspended-deposits", 1933),
                         {"Total": 3596698, "Fed members": 2393948, "Nonmembers": 1202750})
        self.assertIn("thousands", self.rows["board-suspended-deposits"]["unit"])

    def test_census_indexes_use_residents(self):
        self.assertEqual(self.rows["nhgis-western"]["start"], 1910)
        self.assertEqual(self.observations("nhgis-western", 1910),
                         {"California": 100, "Oregon": 100, "Washington": 100})
        self.assertEqual(self.observations("nhgis-western", 1930)["California"],
                         round(5677251 / 2377549 * 100, 1))
        self.assertEqual(self.observations("nhgis-sun-belt", 2010)["Arizona"],
                         round(6392017 / 499261 * 100, 1))

    def test_minerals_exclude_third_party_years(self):
        self.assertEqual(self.rows["usgs-pig-iron"]["start"], 1911)
        self.assertEqual(self.observations("usgs-pig-iron", 1911)["Pig iron"], 21500000)
        self.assertEqual(self.observations("usgs-steel", 1932)["Raw steel"], 12400000)
        self.assertEqual(self.observations("usgs-iron-ore", 1929)["Iron ore"], 74200000)
        self.assertEqual(self.observations("usgs-lead", 2021)["Primary refined lead"], 0)
        self.assertEqual(self.observations("usgs-copper", 2020)["Primary refined copper"], 874000)

    def test_bea_units_and_rebasing(self):
        self.assertEqual(self.observations("bea-gnp-recovery", 1933),
                         {"Current dollars": round(57454 / 105322 * 100, 1),
                          "Inflation-adjusted": round(883847 / 1202659 * 100, 1)})
        self.assertEqual(self.observations("bea-gnp-prices", 1929)["GNP price deflator"], 8.757)
        self.assertEqual(self.observations("bea-government-purchases", 1943),
                         {"Total": 98023, "Federal": 89488, "State and local": 8534})
