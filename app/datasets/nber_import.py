"""Turn the commit-pinned NBER text files into searchable references."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

REVISION = "067ba861f6405ea7aaf3a7ec8c566657724ceb87"
BASE = f"https://github.com/UstDoesTech/economic-history-data/blob/{REVISION}/nber-macrohistory-database/"
NBER = "https://www.nber.org/research/data/nber-macrohistory-database"
CHAPTERS = [
    "Production", "Construction", "Transportation", "Prices", "Inventories", "Trade",
    "International trade", "Employment", "Business activity", "Investment", "Financial markets",
    "Business cycles", "Interest rates", "Banking", "Government finance", "Economic indicators",
]
# For reviewed series replace the all-caps finding aid with a plain-language description.
FEATURES = {
    "m11025a": (1, "US stock prices through the 1929 crash",
                "Compare US common stock prices in September 1929 with prices in June 1932. How long after the crash did prices continue to fall?",
                "Cowles Commission and Standard & Poor’s. This price index excludes dividends.",
                ["Wall Street", "stock market crash", "share prices", "Black Tuesday"]),
    "m08292a": (6, "US unemployment rate during the Depression",
                "Monthly estimates from the National Industrial Conference Board show how unemployment changed through the slump and recovery.",
                "Seasonally adjusted historical estimates. Definitions differ from the modern US labor force survey.",
                ["jobs", "labor market", "joblessness"]),
    "m09036": (7, "US bank suspensions",
               "How many banks closed because of financial difficulties each month? Compare the banking panics of 1930 and 1931.",
               "Federal Reserve Board annual reports. Some banks reopened. The March 1933 banking legislation interrupted this series.",
               ["bank runs", "bank failures", "banking crisis", "bank closures"]),
    "m09039": (13, "Deposits at suspended US banks",
               "The value of deposits in banks that suspended operations. Compare with the number of suspensions to gauge their scale.",
               "Some banks reopened. Deposits are not a measure of realized losses.",
               ["banking crisis", "bank failures", "bank runs"]),
}


def parse(path, name):
    lines = [s.strip() for s in path.read_text(encoding="latin1").splitlines() if s.strip()]
    split = next((i for i, s in enumerate(lines) if s in ("-1", "-4", "-12")), None)
    if not split:
        return
    freq = -int(lines[split])
    header = [s.removeprefix('"c').strip(' "') for s in lines[:split]]
    title_end = next((i for i, s in enumerate(header) if re.fullmatch("-{4,}", s)), 0)
    original = " ".join(" ".join(header[4:title_end]).split())
    if not 5 <= len(original) <= 145 or not original.isascii():
        return

    def field(key):
        return next((s.split(":", 1)[1].strip() for s in header if s.startswith(key + ":")), "")

    area = field("AREA COVERED")
    unit = field("UNITS")
    if not area or not unit or "SEE" in unit or "NONE" in unit:
        return
    place = {"U.S.": "United States", "UNITED STATES": "United States", "GREAT BRITAIN": "United Kingdom",
             "UNITED KINGDOM": "United Kingdom", "FRANCE": "France", "GERMANY": "Germany"}.get(area)
    if not place:
        return
    first, last = lines[split + 1:split + 3]
    values = lines[split + 3:]
    if not re.fullmatch(r"\d{4}\.?0?1?", first) or not re.fullmatch(r"\d{4}\.?(12|4)?", last):
        return
    year = int(first[:4])
    if len(values) != freq * (int(last[:4]) - year + 1):
        return
    try:
        values = [None if x == "NA" else float(x) for x in values]
    except ValueError:
        return
    known = [i for i, v in enumerate(values) if v is not None and abs(v) < 1e13]
    if len(known) < 10 or any(v is not None and abs(v) >= 1e13 for v in values):
        return
    start, end = year + known[0] // freq, year + known[-1] // freq
    if end - start < 4:
        return
    chapter = int(name[:2])
    code = path.stem
    categories = ["Economics", "History"]
    if re.search(r"FARM|CROP|WHEAT|COTTON|CORN |LIVESTOCK", original):
        categories.append("Agriculture")
    if chapter in (6, 9, 10, 11, 13, 14):
        categories.append("Business")
    title = original.lower().capitalize().replace("u.s.", "US").replace("g.n.p.", "GNP")
    title = re.sub(r"\b(new york|london|england|germany|france|united states|united kingdom|great britain|canada|british|federal reserve)\b",
                   lambda m: m[0].title(), title)
    unit = unit.capitalize().replace("Per cent", "Percent").replace("u.s.", "US")
    row = dict(id="nber-" + code, source="NBER Macrohistory", author="National Bureau of Economic Research",
               title=title, categories=categories, subjects=[CHAPTERS[chapter - 1], code], places=[place],
               url=BASE + name, landing=NBER, start=start, end=end, unit=unit,
               frequency={1:"Annual", 4:"Quarterly", 12:"Monthly"}[freq],
               description=f"{place} · {CHAPTERS[chapter - 1]}. Historical series {code.upper()} from the NBER Macrohistory Database.",
               note="Coverage can have gaps. See the archived series for the original definitions and adjustment notes.",
               access="Public text file with notes and values. Check source terms before reuse.")
    if code in FEATURES:
        priority, row["title"], row["description"], row["note"], tags = FEATURES[code]
        row["priority"] = priority
        row["subjects"].extend([original.title(), *tags])
    # Prefer versions with a continuous run during the relevant period.
    lo, hi = known[0], known[-1] + 1
    if code == "m11025a":
        lo, hi = (1929-year)*freq, (1940-year)*freq
    elif hi - lo > 240:
        lo = min(hi-240, max(lo, (1925-year)*freq))
        hi = lo + 240

    if (code in FEATURES or (start <= 1929 and end >= 1933 and chapter in (1, 6, 7, 8, 9, 11, 13, 14, 15))
            or (freq == 1 and end - start >= 45)) and None not in values[lo:hi]:
        row["preferred"] = True
    return row


def build(root):
    groups = defaultdict(list)
    with (root / "MANIFEST.csv").open() as manifest:
        for entry in csv.DictReader(manifest):
            name = entry["file"]
            path = root / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                raise ValueError(name)
            row = parse(path, name)
            if row:
                groups[(row["title"], row["unit"], row["frequency"], row["places"][0])].append(row)
    result = []
    for rows in groups.values():
        rows.sort(key=lambda b: (not b.get("preferred"), b["start"] - b["end"], b["id"]))
        main = rows[0]
        main.pop("preferred", None)
        main["title"] = main["title"].rstrip(",")
        if len(rows) > 1:
            main["variants"] = [dict(label=f'{r["subjects"][1].upper()} · {r["start"]}–{r["end"]}', url=r["url"])
                                for r in rows[1:]]
        result.append(main)
    assert all(any(r["id"] == "nber-" + code for r in result) for code in FEATURES)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Path to the pinned nber-macrohistory-database directory")
    records = build(parser.parse_args().directory)
    print(len(records), "NBER records,", sum("chart" in r for r in records), "previews")
    Path(__file__).with_name("nber.json").write_text(
        "".join(["[\n", ",\n".join(json.dumps(r, ensure_ascii=False) for r in records), "\n]\n"]), encoding="utf8")
