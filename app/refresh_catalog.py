"""Rebuild compact factual snapshots from Project Gutenberg and Wistful Books (see data/SOURCES.md)."""
import argparse
import codecs
import csv
import gzip
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

DATA = Path(__file__).resolve().parent / "data"
PG = "https://codeload.github.com/datasets/gutenberg-catalogue/tar.gz/"
LV = "https://codeload.github.com/smwa/wistfulbooks/tar.gz/"


def gutenberg(source):
    with tarfile.open(fileobj=source, mode="r|gz") as archive:
        for member in archive:
            if member.name.endswith("/data/catalogue.csv"):
                with codecs.getreader("utf-8")(archive.extractfile(member)) as stream:
                    for row in csv.DictReader(stream):
                        if row["type"] == "Text" and row["title"] and row["title"] != "No title":
                            yield [int(row["id"]), row["title"], row["authors"],
                                   row["language"], row["bookshelves"], row["subjects"],
                                   row["issued"]]


def librivox(source):
    recordings = []
    names = defaultdict(Counter)
    with tarfile.open(fileobj=source, mode="r|gz") as archive:
        for member in archive:
            if "/catalog/books/" not in member.name or not member.name.endswith(".json"):
                continue
            doc = json.load(archive.extractfile(member))
            sections = doc["sections"]
            readers = sorted({i for s in sections for i in s["readers"]})
            names_here = [p["name"] for p in doc["supporters"] if p["role"] == "Read by"]
            if names_here in (["LibriVox Volunteers"], ["Solo"]):
                names_here = []
            # Only attribute a single voice if every section has credits.
            if len(readers) == 1 and any(not s["readers"] for s in sections):
                readers = []
            if len(readers) == len(names_here) == 1:
                names[readers[0]][names_here[0]] += 1
            seconds = (sum(s["duration"] for s in sections)
                       if all(s["duration"] for s in sections) else 0) or doc["duration"]
            slug = Path(member.name).stem.removeprefix("https:libriVox.org")
            recordings.append([slug, doc["title"],
                               [a["name"] for a in doc["authors"]], doc["language"],
                               doc["genres"], seconds, len(sections), names_here, readers])
    for row in recordings:
        reader_ids = row.pop()
        if not row[-1]:
            row[-1] = list(dict.fromkeys(names[i].most_common(1)[0][0]
                                         for i in reader_ids if names[i]))
        row.append(len(reader_ids))
        yield row


def snapshot(directory, name, importer, uri, local):
    temp = directory / f"{name}.jsonl.gz"
    count = 0
    with (local.open("rb") if local else urlopen(uri, timeout=120)) as source:
        with gzip.GzipFile(filename=str(temp), mode="wb", mtime=0, compresslevel=6) as stream:
            for row in importer(source):
                stream.write((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
                count += 1
    if not count:
        raise ValueError(f"Empty {name} import")
    print(name, count, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg", type=Path, help="local gutenberg-catalogue tar.gz")
    parser.add_argument("--lv", type=Path, help="local wistfulbooks tar.gz")
    parser.add_argument("--pinned", action="store_true", help="use the included snapshot revisions")
    args = parser.parse_args()
    pg_rev = "b6b6408bfda633595e6c594dbfa08ca0abcb1754" if args.pinned else "HEAD"
    lv_rev = "d78f21372ddd74eae1c31b3976150db695766c7d" if args.pinned else "HEAD"
    with TemporaryDirectory(dir=DATA) as scratch:
        target = Path(scratch)
        snapshot(target, "gutenberg", gutenberg, PG + pg_rev, args.pg)
        snapshot(target, "librivox", librivox, LV + lv_rev, args.lv)
        for path in target.iterdir():
            path.replace(DATA / path.name)
