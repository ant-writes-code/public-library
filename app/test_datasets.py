"""Check offline discovery, subject matching and preview integrity."""
from collections import Counter
from copy import deepcopy
import json
import unittest

import dataset_catalog
from datasets import treasury_import
from indexer import prepare
from server import connect, details, find, info


class DatasetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.db = connect()
        cls.addClassCleanup(cls.db.close)

    def search(self, **params):
        return find(self.db, {"format": "dataset", **params})

    def test_coverage_and_preview_filter(self):
        meta = info(self.db)
        catalog = {w["id"]: w["dataset"] for w in dataset_catalog.works()}
        charts = {wid: d for wid, d in catalog.items() if "chart" in d}
        sources = Counter(d["source"] for d in catalog.values())
        chart_sources = Counter(d["source"] for d in charts.values())
        self.assertEqual((len(catalog), len(charts)), (2815, 416))
        self.assertEqual(set(meta["datasetSources"]), set(sources))
        self.assertEqual(meta["datasetTotal"], len(catalog))
        self.assertEqual(meta["chartTotal"], len(charts))
        self.assertEqual(self.search()["total"], len(catalog))
        self.assertEqual(self.search(preview="links")["total"], len(catalog) - len(charts))
        self.assertEqual(set(dataset_catalog.reviewed_charts()), set(charts))
        self.assertTrue(all(d["credits"] for d in charts.values()))
        denmark = details(self.db, "maddison-dnk")["dataset"]
        self.assertIn("Hansen", denmark["credits"][0])
        self.assertIn("Larsen", denmark["credits"][1])
        for source, count in sources.items():
            for mode, expected in (("1", chart_sources[source]), ("links", count - chart_sources[source])):
                with self.subTest(source=source, preview=mode):
                    result = self.search(source=source, preview=mode, limit="3")
                    self.assertEqual(result["total"], expected)
                    self.assertEqual(len(result["books"]), min(3, expected))
                    for card in result["books"]:
                        self.assertEqual(card["dataset"]["source"], source)
                        self.assertEqual("chart" in card["dataset"], mode == "1")
                        self.assertFalse(card["kind"] or card["audio"] or card["ebook"])

    def test_split_search_limits_each_section_independently(self):
        # This source has both charts and external references. The counts must
        # use every match even when each section only shows a small sample.
        query = dict(source="Our World in Data", limit="2", sort="title")
        split = self.search(**query, split="1")
        charts = self.search(**query, preview="1")
        links = self.search(**query, preview="links")
        self.assertGreater(charts["total"], 2)
        self.assertGreater(links["total"], 2)
        self.assertEqual(split["chartTotal"], charts["total"])
        self.assertEqual(split["total"], charts["total"] + links["total"])
        self.assertEqual(split["books"], charts["books"] + links["books"])
        # Entering one section restores normal pagination within that section.
        page = self.search(**query, split="1", preview="links", offset="2")
        self.assertEqual(page["total"], links["total"])
        self.assertEqual(page["books"], self.search(**{**query, "limit": "4"}, preview="links")["books"][2:])
        only_links = self.search(**{**query, "source": "NBER Macrohistory"}, split="1")
        self.assertEqual(only_links["chartTotal"], 0)
        self.assertEqual(len(only_links["books"]), 2)

    def test_depression_results_cover_the_period(self):
        result = find(self.db, {"q": "Great Depression", "group": "1"})
        self.assertEqual(set(result["groups"]), {"dataset", "video", "books", "art"})
        group = result["groups"]["dataset"]
        charts = self.search(q="Great Depression", preview="1", limit="3")
        links = self.search(q="Great Depression", preview="links", limit="3")
        self.assertEqual(group["chartTotal"], charts["total"])
        self.assertEqual(group["total"], charts["total"] + links["total"])
        self.assertEqual(group["books"], charts["books"] + links["books"])
        matches = {}
        for offset in range(0, group["total"], 100):
            page = self.search(q="Great Depression", offset=str(offset), limit="100")
            matches.update((w["id"], w["dataset"]) for w in page["books"])
        self.assertEqual(len(matches), group["total"])
        for wid, d in matches.items():
            self.assertLessEqual(d["start"], 1939, wid)
            self.assertGreaterEqual(d["end"], 1929, wid)
        for wid in ("board-bank-suspensions", "maddison-recovery", "noaa-pcp-ok-ks-tx", "fred-gdpca"):
            self.assertIn("chart", matches[wid], wid)
        for wid in ("nhgis-dust-bowl-population", "nber-m08292a", "nber-m11025a"):
            self.assertNotIn("chart", matches[wid], wid)
        self.assertNotIn("fred-unrate", matches)
        # The modern unemployment series is relevant to a different crisis.
        saved = json.dumps(["fred-unrate"])
        self.assertEqual(self.search(ids=saved, q="Great Recession")["total"], 1)
        self.assertEqual(self.search(ids=saved, q="Great Depression")["total"], 0)

    def test_place_year_and_frequency(self):
        wid = "noaa-pcp-ok-ks-tx"
        rain = self.search(q="Oklahoma rainfall 1934")
        self.assertIn(wid, [w["id"] for w in rain["books"]])
        params = dict(ids=json.dumps([wid]), place="Oklahoma", source="NOAA",
                      year="1934", frequency="Annual", preview="1")
        self.assertEqual(self.search(**params)["total"], 1)
        for field, other in (("year", "1910"), ("place", "California"),
                             ("frequency", "Monthly"), ("source", "BEA")):
            with self.subTest(field=field):
                self.assertEqual(self.search(**{**params, field: other})["total"], 0)
        # Free-text years match census dates even on link-only records.
        counties = json.dumps(["nhgis-dust-bowl-population"])
        self.assertEqual(self.search(ids=counties, q="Oklahoma 1934")["total"], 0)
        self.assertEqual(self.search(ids=counties, q="Oklahoma 1940")["total"], 1)

    def test_preview_observations_and_indexed_baselines(self):
        def value(wid, series, date):
            chart = details(self.db, wid)["dataset"]["chart"]
            row = next(line for line in chart["series"] if line["name"] == series)
            return row["values"][chart["labels"].index(date)]

        self.assertEqual(value("noaa-pcp-ok-ks-tx", "Oklahoma", "1936"), 22.77)
        self.assertAlmostEqual(value("maddison-recovery", "United States", "1933"), 67.33, places=2)
        self.assertEqual(value("board-bank-suspensions", "Total", "1933"), 4000)
        self.assertEqual(value("treasury-yield-curve", "3 months", "2008-12"), 0.039)
        self.assertEqual(value("treasury-bill-rates", "13 weeks", "2008-12"), 0.035)

    def test_saved_references_keep_source_links_without_values(self):
        ids = ["nhgis-dust-bowl-population", "nber-m11025a", "owid-126", "fred-fedfunds"]
        saved = json.dumps(ids + ["fred-indpro"])
        result = self.search(ids=saved, preview="links")
        self.assertCountEqual([w["id"] for w in result["books"]], ids)
        for wid in ids:
            with self.subTest(wid=wid):
                work = details(self.db, wid)
                data = work["dataset"]
                self.assertNotIn("chart", data)
                self.assertTrue(data["url"].startswith("https://"))
                self.assertNotIn("Preview covers", data["note"])
                self.assertNotIn("The low was", work["description"])
        # A saved key can now lead to an independent agency chart.
        charts = self.search(ids=saved, preview="1")["books"]
        self.assertEqual([w["id"] for w in charts], ["fred-indpro"])
        self.assertEqual(charts[0]["dataset"]["source"], "Federal Reserve Board")


class DatasetValidationTest(unittest.TestCase):
    def test_review_covers_measurements_source_and_attribution(self):
        wid = "board-bank-suspensions"
        data = next(w["dataset"] for w in dataset_catalog.works() if w["id"] == wid)
        reviewed = dataset_catalog.reviewed_charts()
        dataset_catalog.check_review(wid, data, reviewed)
        changed = deepcopy(data["chart"])
        changed["series"][0]["values"][0] += 1
        for patch in ({"chart": changed}, {"credits": ["Another source"]}, {"unit": "Percent"},
                      {"source": "BEA"}, {"url": "https://github.com/another/archive"}):
            with self.subTest(field=next(iter(patch))), self.assertRaisesRegex(ValueError, "Unreviewed"):
                dataset_catalog.check_review(wid, {**data, **patch}, reviewed)
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            dataset_catalog.check_review("new-chart", data, reviewed)
        # Even a matching digest cannot compensate for missing credit.
        uncredited = {**data, "credits": []}
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            dataset_catalog.check_review(wid, uncredited, {wid: dataset_catalog.chart_digest(uncredited)})

    def test_rejects_bad_dates_measurements_and_links(self):
        chart = {"labels": ["1930", "1931"], "series": [{"name": "US", "values": [1, 2]}]}
        row = dict(id="noaa-test", title="Test", author="Test", description="A test record",
                   source="NOAA", url="https://www.ncei.noaa.gov/test",
                   categories=["History"], places=["United States"], start=1930, end=1931,
                   frequency="Annual", unit="Index", note="Example", access="Public", chart=chart)
        dataset_catalog.validate(row)
        for source in ("FRED", "IPUMS NHGIS", "NBER Macrohistory"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "link-only"):
                dataset_catalog.validate({**row, "source": source})
        for patch in [
            {"labels": ["1931", "1930"]}, {"labels": ["1930", "1930"]},
            {"labels": ["1930", "1932"]}, {"labels": ["1930", "1931-13"]},
            {"series": []}, {"series": [{"name": "US", "values": [1]}]},
            {"series": [{"name": "US", "values": [1, float("nan")]}]},
            {"focus": 2}, {"baseline": -1},
        ]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                dataset_catalog.validate({**row, "chart": {**chart, **patch}})
        for patch in ({"url": "http://www.ncei.noaa.gov/test"},
                      {"landing": "https://www.ncei.noaa.gov.example.com/"},
                      {"observationYears": [1930, 1931]},
                      {"variants": [{"url": "https://example.com"}]}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                dataset_catalog.validate({**row, **patch})


class TreasuryTest(unittest.TestCase):
    def test_monthly_means_treat_zero_as_a_quote_and_exclude_blanks(self):
        # Give each maturity 13 quotes per month except the short rate,
        # which has one blank and twelve quotes including a genuine zero.
        days = ["date,short,long"]
        for year in range(2008, 2026):
            for month in range(1, 13):
                for day in range(1, 14):
                    short = "" if day == 13 else day - 1
                    days.append(f"{year}-{month:02d}-{day:02d},{short},{month + 0.12345}")
        fields = {"short": "Short", "long": "Long"}

        def calculate(rows):
            return treasury_import.monthly("\n".join(rows).encode(), fields, 2008)

        chart = calculate(days)
        self.assertEqual(chart["labels"][chart["focus"]], "2008-12")
        self.assertEqual(chart["series"][0]["values"][0], 5.5)
        self.assertEqual(chart["series"][1]["values"][:2], [1.123, 2.123])
        with self.assertRaisesRegex(ValueError, "Incomplete Treasury series"):
            calculate([days[0], *days[2:]])
        with self.assertRaisesRegex(ValueError, "Duplicate Treasury date"):
            calculate(days + [days[1]])
