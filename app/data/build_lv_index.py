"""Reproduce the LibriVox additions and the set of already-seen project IDs."""

import gzip
import json
from itertools import groupby
from pathlib import Path
import re
from urllib.request import urlopen

DATA = Path(__file__).resolve().parent
REVISION = "c19ad4ce5bafedca80186bb5863803c492afbd64"
BASE = f"https://raw.githubusercontent.com/rabiul43/wordtrail-data/{REVISION}/"
PAGE = re.compile(r"https://librivox\.org/([A-Za-z0-9_-]+)/?", re.ASCII | re.I)


def fetch(name):
    with urlopen(BASE + name, timeout=60) as response:
        doc = json.load(response)
    if doc["v"] != 1 or not doc["b"]:
        raise ValueError(f"Unexpected catalog format in {name}")
    return doc["b"]


def recording(row, detail):
    project, title, author, _, language, _, seconds, sections, archive, genres, _ = row
    # The mirror also includes unfinished projects that have an ID and title.
    if not (project > 0 and seconds > 0 and sections > 0 and archive.strip()
            and title.strip() and language.strip()):
        return None
    page = PAGE.fullmatch(detail.get("l", "").strip())
    rss = detail.get("r", "").strip().removesuffix("/")
    if not page or rss != f"https://librivox.org/rss/{project}":
        return None
    authors = [person[1].strip() for person in detail.get("a", []) if person[1].strip()]
    tags = [tag.strip() for tag in genres.split("|") if tag.strip()]
    return [page[1], title.strip(), authors or [author.strip()], language.strip(),
            tags, seconds, sections, [], 0]


def main():
    with gzip.open(DATA / "librivox.jsonl.gz", "rt", encoding="utf-8") as source:
        slugs = {json.loads(line)[0] for line in source}
    ids, extra = [], []
    rows = sorted(fetch("catalog.json"), key=lambda row: row[0])
    for chunk, entries in groupby(rows, key=lambda row: row[0] // 1000):
        details = fetch(f"details/{chunk}.json")
        for row in entries:
            item = recording(row, details[str(row[0])])
            if item:
                ids.append(row[0])
                if item[0] not in slugs:
                    extra.append(item)
                    slugs.add(item[0])
    if len(set(ids)) != 22_003 or len(ids) != 22_003:
        raise ValueError("Incomplete or duplicated project IDs in the pinned snapshot")
    payload = json.dumps(dict(ids=ids, extra=extra), ensure_ascii=False, separators=(",", ":"))
    (DATA / "lv-index.json").write_text(payload + "\n", encoding="utf-8")
    print(f"{len(ids):,} published projects, {len(extra):,} additional recordings")


if __name__ == "__main__":
    main()
