"""Apply the public dataset policy to provider importer output before saving."""
from __future__ import annotations
import json
from pathlib import Path


def link_only(rows):
    # The reviewed charts replace these entries in the independent snapshots.
    replacements = {item["id"] for item in json.loads(
        Path(__file__).with_name("indicators.json").read_text(encoding="utf8"))}
    rows = [row for row in rows if row["id"] not in replacements]
    for row in rows:
        chart = row.pop("chart", None)
        if not chart:
            continue
        if row["frequency"] in {"Decennial", "Every five years"}:
            # Distinguish sparse census dates from annual coverage in search.
            row["observationYears"] = [int(date[:4]) for date in chart["labels"]]
        if row["source"] == "Our World in Data" and "The low was" in row["description"]:
            place = row["description"].split(" · ")[0]
            row["description"] = (
                f"{place} · Explore {row['frequency'].lower()} observations for "
                f"{row['start']}–{row['end']} in the archived table. Open the CSV to see the values."
            )
    return rows
