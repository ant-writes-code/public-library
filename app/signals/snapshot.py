"""Reproduce the bundled counts, Wikipedia links and manually checked external IDs."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/GnikDroy/gutenberg_api/releases/download/1.0.2%2Bdb/db.sqlite3.xz"
DIGEST = "fd5f7c462c31f96b907727c634c9c73e9fba902f0d23281d8d528bcf5c684859"
ARTICLE = re.compile(
    r"Wikipedia page (?:about this book|on this work): "
    r"(https://[a-z-]+\.wikipedia\.org/wiki/[^\s<>\x00-\x1f]+)"
)


# Selected Open Library work identifiers and Wikidata IDs, documented in README.md.
OPEN_LIBRARY = {
    84: "OL450063W", 97: "OL118388W", 120: "OL24034W", 215: "OL14942956W",
    345: "OL85892W", 521: "OL45089W", 768: "OL21177W", 1260: "OL1095427W",
    1321: "OL1142292W", 1322: "OL16333W", 1342: "OL66554W", 1497: "OL380265W",
    1727: "OL26446888W", 2680: "OL1317211W", 2852: "OL262454W", 3296: "OL137872W",
    4363: "OL98174W", 6130: "OL27292338W", 19942: "OL100672W",
    42671: "OL66554W", 64317: "OL468431W",
}
WIKIDATA = {
    120: "Q185118", 768: "Q202975", 1342: "Q170583", 2641: "Q120288",
    4363: "Q579794", 42671: "Q170583",
}


def extract(database):
    books = {}
    connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    try:
        rows = connection.execute("SELECT id, downloads, description FROM Book ORDER BY id")
        for pg, downloads, note in rows:
            info = {"downloads": downloads}
            match = ARTICLE.fullmatch((note or "").strip())
            if match:
                info["wikipedia"] = match[1]
            if pg in OPEN_LIBRARY:
                info["openlibrary"] = "https://openlibrary.org/works/" + OPEN_LIBRARY[pg]
            if pg in WIKIDATA:
                info["wikidata"] = "https://www.wikidata.org/wiki/" + WIKIDATA[pg]
            books[str(pg)] = info
    finally:
        connection.close()
    return books


def build(archive):
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "books.sqlite"
        if not archive:
            archive = db.with_suffix(".xz")
            with urlopen(URL, timeout=90) as response, archive.open("wb") as f:
                shutil.copyfileobj(response, f)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
            raise ValueError("The archive does not match the pinned release checksum")
        with lzma.open(archive) as stream, db.open("wb") as f:
            shutil.copyfileobj(stream, f)
        return extract(db)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="local copy of the pinned db.sqlite3.xz")
    items = build(parser.parse_args().archive)
    dest = ROOT / "books.json"
    dest.write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8")
    print(len(items), "records,", sum("wikipedia" in x for x in items.values()), "articles")
