"""Rebuild the NOAA climate charts from pinned public snapshots."""
import csv
import io
import json
from math import isfinite
from pathlib import Path
from urllib.request import urlopen

PRECIP = "datasets/us-precipitation/4b8f0af2329eaab12bec227aa2d3294541c3e001/"
TEMP = "datasets/us-temperature/fc2f1c45af1b841bbe5fee780628277a3b4c63d5/"
PDSI = ("lawinslow/nclimdivr/677c09425ff83c7d96e8da85fc46bb507dbaa81e/"
        "inst/extdata/climdiv-pdsidv-v1.0.0-20170206")
CLIMATE = "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/"


def fetch(path):
    with urlopen("https://raw.githubusercontent.com/" + path, timeout=50) as response:
        return response.read().decode("latin1")


def rows(path):
    return csv.DictReader(io.StringIO(fetch(path)))


def record(key, title, desc, categories, tags, places, unit, note, labels, series,
           url, priority=None, frequency="Annual"):
    result = dict(
        id=key, title=title, author="NOAA National Centers for Environmental Information",
        source="NOAA", url=url,
        description=desc, categories=categories, subjects=tags,
        places=["United States", *places],
        start=int(labels[0][:4]), end=int(labels[-1][:4]), frequency=frequency, unit=unit,
        access="US public domain. Cite NOAA NCEI.",
        note=note, chart=dict(labels=labels, series=[
            dict(name=name, values=values) for name, values in series.items()
        ]),
    )
    if priority:
        result["priority"] = priority
    return result


# Comparisons share scales within each card. Use shorter windows for the Dust Bowl.
REGIONS = [
    ("Southern Great Plains", "OK KS TX", 1920, 1945),
    ("Northern Great Plains", "ND SD NE MT", 1895, 2025),
    ("Pacific Coast", "CA OR WA", 1895, 2025),
    ("Desert Southwest", "AZ NM NV", 1895, 2025),
    ("Rocky Mountains", "CO WY ID UT", 1895, 2025),
    ("Upper Midwest", "MN WI MI", 1895, 2025),
    ("Corn Belt", "IA IL IN OH", 1895, 2025),
    ("Mississippi Valley", "MO AR MS LA", 1895, 2025),
    ("Southeast", "AL GA FL SC", 1895, 2025),
    ("Appalachia", "KY TN WV NC", 1895, 2025),
    ("Chesapeake Bay region", "VA MD DE", 1895, 2025),
    ("Mid-Atlantic", "NY NJ PA", 1895, 2025),
    ("Northern New England", "ME VT NH", 1895, 2025),
    ("Southern New England", "MA RI CT", 1895, 2025),
    ("Alaska", "AK", 1925, 2025),
    ("Hawaii", "HI", 1991, 2025),
]


def annual_climate():
    for repo, field, slug, metric, unit, extra in [
        (PRECIP, "precip_in", "pcp", "precipitation", "inches",
         ["Rainfall", "Snow", "Drought", "Water supply"]),
        (TEMP, "temp_f", "tavg", "temperature", "°F",
         ["Heat", "Global warming", "Climate change"]),
    ]:
        observations, states = {}, {}
        for row in rows(repo + "data/states-annual.csv"):
            code = row["usps"]
            states[code] = row["state"]
            observations[code, row["year"]] = float(row[field])
        links = {entry["file"]: entry["url"].removesuffix("/data.csv")
                 for entry in json.loads(fetch(repo + "archive/sources.json"))}
        is_precip = repo == PRECIP
        measure = "total precipitation" if is_precip else "mean temperature"
        tags = ["Climate", "Weather", *extra]
        note = ("Precipitation includes rain and the water equivalent of snow."
                if is_precip else "Annual means can hide heat waves and winter cold spells.")
        national = {row["year"]: float(row[field]) for row in rows(repo + "data/us-annual.csv")}
        labels = [str(y) for y in range(1895, 2026)]
        yield record(
            f"noaa-us-{slug}", f"Annual {metric} across the contiguous US",
            f"Track {measure} from 1895 onward across the lower 48 states. "
            "National averages can hide stark regional differences.",
            ["Nature", "Science"], tags, ["Contiguous United States"], unit, note,
            labels, {"Contiguous US": [national[y] for y in labels]},
            links["national-annual.csv"], priority=12 if not is_precip else None,
        )
        for region, codes, start, end in REGIONS:
            codes = codes.split()
            names = [states[code] for code in codes]
            labels = [str(y) for y in range(start, end + 1)]
            series = {states[c]: [observations[c, year] for year in labels] for c in codes}
            category = ["Nature", "Science"]
            subjects = list(tags)
            title = f"Annual {metric} in {region}"
            desc = (f"Compare {measure} in {', '.join(names[:-1])} and {names[-1]} "
                    "using the same calendar years." if len(names) > 1 else
                    f"Explore how {measure} across {region} varied from {start} through {end}.")
            if codes[0] == "OK":
                title = "Rainfall on the Southern Great Plains" if is_precip else "Heat on the Southern Great Plains"
                desc = ("Oklahoma recorded 22.77 inches of precipitation in 1936. Compare the dry "
                        "years of the Dust Bowl with conditions in Kansas and Texas."
                        if is_precip else "Compare annual temperatures before, during and after the "
                        "Dust Bowl, including the exceptionally hot year of 1934.")
                subjects.extend(["Dust Bowl", "Great Plains", "Great Depression", "1930s", "Farming"])
                category.extend(["Agriculture", "History"])
            yield record(
                f"noaa-{slug}-{'-'.join(codes).lower()}", title, desc,
                category, subjects, list(dict.fromkeys([region, *names])), unit,
                note + " Each line represents an entire state. The source opens on " + names[0] + ".",
                labels, series, links[f"state-{codes[0]}.csv"],
                priority=3 if is_precip and codes[0] == "OK" else None,
            )


def drought():
    divisions = {"3401": "Oklahoma Panhandle", "1407": "Southwest Kansas"}
    observations = {}
    for line in fetch(PDSI).splitlines():
        if line[:4] in divisions and line[4:6] == "05":
            months = list(map(float, line[10:].split()))
            if len(months) != 12:
                raise ValueError("Incomplete drought record")
            for month, value in enumerate(months, 1):
                observations[line[:4], f"{line[6:10]}-{month:02}"] = value
    labels = [f"{y}-{m:02}" for y in range(1925, 1946) for m in range(1, 13)]
    series = {name: [observations[code, date] for date in labels] for code, name in divisions.items()}
    if any(abs(v) >= 90 for values in series.values() for v in values):
        raise ValueError("Missing drought value")
    return record(
        "noaa-panhandle-drought", "Drought severity in the Oklahoma Panhandle and Kansas",
        "Follow dry spells month by month across two climate divisions. The Palmer index "
        "combines precipitation and temperature with estimates of soil moisture.",
        ["History", "Nature", "Agriculture", "Science"],
        ["Great Depression", "1930s", "Great Plains", "Dust Bowl", "Palmer Drought Severity Index",
         "PDSI", "Climate", "Water supply", "Soil moisture"],
        ["Oklahoma", "Kansas", "Great Plains"], "PDSI",
        "Negative readings indicate dry conditions. An index of −4 or lower indicates extreme "
        "drought. These are historical estimates from the February 2017 NOAA release.",
        labels, series, CLIMATE + "divisional/time-series", frequency="Monthly",
    )


def climate_credits(row):
    if row["source"] != "NOAA":
        return
    archive = ("February 2017 drought extract" if row["frequency"] == "Monthly"
               else "annual data archived December 18, 2026")
    row["credits"] = [
        "Russell S. Vose, Scott Applequist, Mike Squires, Imke Durre, Matthew J. Menne, Claude N. Williams Jr., "
        "Chris Fenimore, Karin Gleason and Derek Arndt (2014). NOAA Monthly U.S. Climate Divisional Database "
        "(NClimDiv). NOAA National Climatic Data Center. https://doi.org/10.7289/V5M32STR",
        f"{row['title']} ({row['start']}–{row['end']}). Library used the {archive}, checked December 29, 2026. "
        "NOAA NCEI may revise the data and supplies no warranty.",
    ]


def build():
    records = [*annual_climate(), drought()]
    by_id = {d["id"]: d for d in records}
    if len(by_id) != 35 or len(by_id) != len(records):
        raise ValueError("Unexpected snapshot size or duplicate ID")
    for d in records:
        climate_credits(d)
        labels = d["chart"]["labels"]
        if labels != sorted(set(labels)):
            raise ValueError(f"Repeated or out-of-order dates in {d['id']}")
        for line in d["chart"]["series"]:
            values = line["values"]
            if len(values) != len(labels) or not all(map(isfinite, values)):
                raise ValueError(f"Missing or misaligned observations in {d['id']}")
            if d["unit"] == "%" and not all(0 <= v <= 100 for v in values):
                raise ValueError(f"Share out of range in {d['id']}")

    # Cross-check the featured observations against their respective source rows.
    for key, place, date, expected in [
        ("noaa-pcp-ok-ks-tx", "Oklahoma", "1936", 22.77),
        ("noaa-panhandle-drought", "Oklahoma Panhandle", "1934-08", -5.79),
    ]:
        chart = by_id[key]["chart"]
        values = next(line["values"] for line in chart["series"] if line["name"] == place)
        if values[chart["labels"].index(date)] != expected:
            raise ValueError(f"Check the source or unit for {key}, {place}, {date}")
    return records


if __name__ == "__main__":
    records = build()
    dest = Path(__file__).with_name("geo.json")
    dest.write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(records), "datasets,", dest.stat().st_size, "bytes")
