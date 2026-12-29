"""Summarize the bundled Categories index without rebuilding it or fetching data."""

import argparse
from collections import defaultdict
from contextlib import closing
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))

from indexer import DB, fingerprint
import server


def join_names(names):
    if len(names) < 3:
        return " and ".join(names)
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def source_priorities(profiles):
    places = [p for p in profiles if p["kind"] == "Place"]
    empty = sum(p["total"] == 0 for p in places)
    data_only = sum(0 < p["total"] == p["counts"]["dataset"] for p in places)
    events = sorted(p["name"] for p in profiles if p["kind"] == "History" and p["total"] <= 2)
    if empty:
        yield (
            f"**Give {empty} empty place topics a starting point.** Try the "
            "[World Bank population series](https://data.worldbank.org/indicator/SP.POP.TOTL) "
            "via the Indicators API. Match countries by code, skip aggregates and add a chart "
            "only where observations exist."
        )
    if data_only:
        yield (
            f"**Add context for {data_only} places with datasets alone.** Look for local "
            "histories in [Library of Congress Country Studies](https://www.loc.gov/collections/"
            "country-studies/) and maps in [Wikimedia Commons](https://commons.wikimedia.org/). "
            "Check publication dates and historical borders before linking a work to a country."
        )
    if events:
        yield (
            f"**Find eyewitness material for {join_names(events)}.** Search the "
            "[US National Archives](https://catalog.archives.gov/) and "
            "[Imperial War Museums](https://www.iwm.org.uk/collections) for digitized footage "
            "and photographs. Verify the event in the caption and link to an accessible item page."
        )
    sparse = {p["name"] for p in profiles if p["total"] <= 2}
    if "Machine learning" in sparse:
        yield (
            "**Add a book on machine learning.** Check [An Introduction to Statistical Learning]"
            "(https://www.statlearning.com/) for a freely accessible textbook. Group the R and "
            "Python editions under one work and label their different programming examples."
        )
    if "Carbon emissions" in sparse:
        yield (
            "**Explain carbon emissions in absolute terms.** Compare the "
            "[Our World in Data annual CO₂ series](https://ourworldindata.org/grapher/annual-co2-emissions-per-country) "
            "with the existing shares. Label the units and distinguish annual from cumulative emissions."
        )


def report(db):
    info = server.info(db)
    profiles = info["profiles"]
    in_area = db.execute("SELECT count(DISTINCT work) FROM area_hits").fetchone()[0]
    in_topic = db.execute("SELECT count(DISTINCT work) FROM topic_hits").fetchone()[0]
    gaps = defaultdict(list)
    for p in profiles:
        if p["total"] <= 2:
            gaps[p["total"], p["kind"]].append(p["name"])

    def row(name, works, counts, topics):
        thin = sum(t["total"] <= 2 for t in topics)
        values = [len(topics), thin, works, *(counts[f] for f in
                  ("books", "ebook", "audio", "video", "dataset", "art"))]
        return f"| {name} | " + " | ".join(f"{v:,}" for v in values) + " |"

    empty = sum(p["total"] == 0 for p in profiles)
    thin = sum(1 <= p["total"] <= 2 for p in profiles)
    lines = [
        "# Category coverage",
        "",
        f"Of **{info['total']:,} works** in the bundled catalog, {in_area:,} appear in at least one "
        f"area and {in_topic:,} match a named topic. Of **{len(profiles)} topics**, {empty} have "
        f"no matches and {thin} have only one or two.",
        "",
        "| Area | Topics | ≤2 works | Works | Books | Ebooks | Audio | Videos | Datasets | Art |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for area in info["areas"]:
        members = [p for p in profiles if area["slug"] in p["areas"]]
        lines.append(row(area["name"], area["total"], area["counts"], members))
    lines.extend([
        row("**Whole catalog**", info["total"], info["formatCounts"], profiles),
        "",
        "A work counts once per area, even with several editions. The Books column includes audio-only works. "
        "Ebooks and Audio overlap when a book has both. Topics and works can belong to several areas. "
        "Category tags, video types and curated picks also place works in areas without a topic match.",
        "",
    ])
    if outside := info["total"] - in_area:
        tags = db.execute("""
            SELECT c.name, count(*) FROM works w JOIN categories c ON w.id=c.work
            WHERE w.rowid NOT IN (SELECT work FROM area_hits)
            GROUP BY c.name ORDER BY count(*) DESC, c.name LIMIT 3
        """)
        examples = join_names([f"**{tag}** ({count:,})" for tag, count in tags])
        lines.append(f"The {outside:,} works outside these areas remain searchable. "
                     f"Try {examples} in the Category filter.")
        lines.append("")
    lines.extend([
        "## Topics with two or fewer works",
        "",
        "Each topic appears once under its catalog type. Aliases share a topic. "
        "A keyword search can still find material outside these matches.",
        "",
    ])
    for total in range(3):
        groups = [(kind, sorted(names)) for (n, kind), names in sorted(gaps.items()) if n == total]
        lines.extend([f"### {total} {'work' if total == 1 else 'works'} "
                      f"({sum(len(names) for _, names in groups)} topics)", ""])
        for kind, names in groups:
            lines.append(f"- **{kind}** — {', '.join(names)}")
        lines.append("")

    priorities = list(source_priorities(profiles))
    if priorities:
        lines.extend(["## Sources to investigate next", ""])
        places = sum(p["kind"] == "Place" and p["total"] <= 2 for p in profiles)
        lines.extend([f"Places account for {places} of the {empty + thin} topics with two or fewer works.", ""])
        lines.extend(f"{i}. {idea}" for i, idea in enumerate(priorities, 1))
        lines.extend(["", "Check access and reuse terms per item. These are candidates for future imports.", ""])
    lines.extend([
        "## Repeat the check",
        "",
        "From `app/`, run `python3 indexer.py` then `python3 benchmark/categories.py`. "
        "Review changes to this file after each import. Use `python3 benchmark/categories.py --check` "
        "to detect a difference without rewriting the report. Browser-only updates are excluded.",
        "",
        "Track which topics gained a first work, which reached three works and which gained another "
        "format. Inspect the leading cards for changed topics and rerun the "
        "[685 search checks](README.md) with `npm run test:search`. More matches alone cannot "
        "establish relevance.",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if categories.md is out of date")
    args = parser.parse_args()
    rebuild = "Catalog missing or stale. Run python3 indexer.py first."
    if not DB.exists():
        raise SystemExit(rebuild)
    with closing(server.connect()) as db:
        if db.execute("SELECT value FROM meta WHERE name='stamp'").fetchone()[0] != fingerprint():
            raise SystemExit(rebuild)
        markdown = report(db)
    path = HERE.with_suffix(".md")
    if args.check:
        if not path.exists() or path.read_text(encoding="utf8") != markdown:
            raise SystemExit("Coverage changed. Run python3 benchmark/categories.py and review the diff.")
    else:
        path.write_text(markdown, encoding="utf8")


if __name__ == "__main__":
    main()
