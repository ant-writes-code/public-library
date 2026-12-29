"""Build original monthly comparisons from two archived Treasury daily tables."""
from collections import defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import sys
from urllib.request import urlopen


def monthly(data, fields, start):
    buckets = defaultdict(list)
    dates = set()
    for row in csv.DictReader(data.decode("utf-8-sig").splitlines()):
        day = date.fromisoformat(row["date"])
        if day in dates:
            raise ValueError(f"Duplicate Treasury date {day}")
        dates.add(day)
        if start <= day.year <= 2025:
            buckets[day.strftime("%Y-%m")].append(row)
    labels = [f"{year}-{m:02d}" for year in range(start, 2026) for m in range(1, 13)]
    series = []
    for field, label in fields.items():
        values = []
        for month in labels:
            samples = [float(row[field]) for row in buckets[month] if row[field]]
            if len(samples) < 12:
                raise ValueError(f"Incomplete Treasury series {field} in {month}")
            values.append(round(mean(samples), 3))
        series.append(dict(name=label, values=values))
    return dict(labels=labels, series=series, focus=labels.index("2008-12"))


def comparison(slug, rev, name, digest, fields, start, table, title, description, method, directory):
    package = "us-treasury-" + slug
    path = f"datasets/{package}/{rev}/data/{name}"
    if directory:
        source = (Path(directory) / package / name).read_bytes()
    else:
        with urlopen("https://raw.githubusercontent.com/" + path, timeout=60) as response:
            source = response.read()
    if sha256(source).hexdigest() != digest:
        raise ValueError(f"Unexpected Treasury file {name}")
    return dict(id="treasury-" + slug, title=title, source="US Treasury", author="US Department of the Treasury",
                url="https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=" + table,
                landing=f"https://github.com/datasets/{package}/blob/{rev}/data/{name}",
                description=description, places=["United States"], categories=["Economics", "Business"],
                subjects=["Interest rates", "Treasury bills", "Bond yields", "Great Recession", "Monetary policy"],
                priority=18 if slug == "yield-curve" else 24, frequency="Monthly", start=start, end=2025,
                unit="Annual yield (%)", chart=monthly(source, fields, start),
                note=method + " For each maturity, Library averaged reported trading days by month and rounded to three decimal places. Missing quotes are excluded.",
                access="US public domain. The source reports daily rates.",
                credits=["US Department of the Treasury, Office of Debt Management. Daily rates archived by DataHub in December 2026. Library calculated these monthly means."])


def build(directory=None):
    return [
        comparison("yield-curve", "0c1d8f4c3a5b4047835c639fd45bb4812958361e", "us-treasury-yield-curve.csv",
                   "c7a2ef18b12566dd5706a7e31c40ceb99eb8ce6cd1528a3f0e547c8849646629",
                   {"3mo":"3 months", "2yr":"2 years", "10yr":"10 years"}, 1995, "daily_treasury_yield_curve",
                   "US Treasury yields over three months, two years and ten years",
                   "When short-term yields rise above long-term yields, the yield curve is inverted. Look for crossings before the 2008 financial crisis.",
                   "Daily Treasury Par Yield Curve Rates. These are estimates from a fitted curve. Treasury omitted three short-term quotes in December 2008.", directory),
        comparison("bill-rates", "192d778694a9c24b0b444c95c00f2a12b7d4006f", "daily.csv",
                   "51ac5dfda8e3b1b21a83cca6fa2648badf0de3a315ece1ba0cb84f780f47d021",
                   {"yield_4_week":"4 weeks", "yield_13_week":"13 weeks", "yield_26_week":"26 weeks"}, 2002, "daily_treasury_bill_rates",
                   "Short-term US Treasury bill yields",
                   "Track what investors could earn on short-term loans to the government. When did rates approach zero?",
                   "Daily Treasury Bill Rates. These are coupon-equivalent yields on recently auctioned bills in the secondary market.", directory),
    ]


if __name__ == "__main__":
    rows = build(*sys.argv[1:])
    Path(__file__).with_name("treasury.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
