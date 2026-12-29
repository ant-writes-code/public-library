"""Materialize the local search index from the compact, versioned catalog."""

import hashlib
from itertools import chain
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import art_catalog
import catalog
import discovery
import video_catalog
import dataset_catalog

ROOT = Path(__file__).resolve().parent
DB = ROOT / ".local" / "books.sqlite"
PICKS = "1342 2701 84 64317 11 768 174 35 1260 345 2554 514 1661 98 1727 1400 16389 2641 1513 43 145 120 45 36".split()
COVER_LIMIT = 150_000_000
TOP_N = 100
SCHEMA = """
CREATE TABLE works(
    id TEXT UNIQUE, title TEXT COLLATE NOCASE, author TEXT COLLATE NOCASE, year INTEGER,
    downloads INTEGER, ebook INTEGER, audio INTEGER, details TEXT, cover TEXT, pick INTEGER,
    kind TEXT, priority INTEGER, data_start INTEGER, data_end INTEGER, artwork INTEGER NOT NULL
);
CREATE TABLE categories(name TEXT, work TEXT, PRIMARY KEY(name,work)) WITHOUT ROWID;
CREATE TABLE versions(work TEXT, source TEXT, language TEXT, voice TEXT);
CREATE TABLE pg(pg TEXT PRIMARY KEY, work TEXT) WITHOUT ROWID;
CREATE VIRTUAL TABLE search USING fts5(title, author, subjects, contributors, aliases, description,
    content='', tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE terms USING fts5vocab(search,'row');
CREATE TABLE topic_hits(topic INTEGER, work INTEGER, score INTEGER, reason TEXT,
    PRIMARY KEY(topic,work)) WITHOUT ROWID;
CREATE INDEX topics_by_work ON topic_hits(work);
CREATE TABLE area_hits(area TEXT, work INTEGER, PRIMARY KEY(area,work)) WITHOUT ROWID;
CREATE TABLE navigation(topic INTEGER PRIMARY KEY, links TEXT);
CREATE TABLE meta(name TEXT PRIMARY KEY, value TEXT);
"""
INDEXES = """
CREATE INDEX popular ON works(downloads DESC, audio DESC, title);
CREATE INDEX alphabetical ON works(title);
CREATE INDEX by_author ON works(author);
CREATE INDEX version_work ON versions(work);
CREATE INDEX category_work ON categories(work);
INSERT INTO search(search) VALUES('optimize');
ANALYZE;
"""


def json_file(path):
    path = ROOT / path
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else {}


def fingerprint():
    files = [
        ROOT / "indexer.py",
        discovery.ROOT / "__init__.py",
        *sorted(discovery.ROOT.glob("*.json")),
        ROOT / "catalog.py",
        ROOT / "art_catalog.py",
        *sorted(art_catalog.ROOT.glob("*.json*")),
        *sorted((art_catalog.ROOT / "covers").glob("*.webp")),
        ROOT / "dataset_catalog.py",
        dataset_catalog.ROOT / "reviewed.sha256",
        dataset_catalog.ROOT / "PUBLIC.md",
        *sorted(dataset_catalog.ROOT.glob("*.json")),
        ROOT / "video_catalog.py",
        *sorted(video_catalog.ROOT.glob("*.json")),
        ROOT / "signals/books.json",
        ROOT / "signals/online.json",
        ROOT / "enrich/books.json",
        catalog.DATA / "lv-index.json",
        *sorted(catalog.DATA.glob("*.gz")),
        *sorted((ROOT / "artwork").glob("*.webp")),
        *sorted((ROOT / "enrich/covers").glob("*.webp")),
    ]
    key = hashlib.sha256()
    for file in files:
        if file.is_file():
            key.update(file.name.encode())
            key.update(file.read_bytes())
    return key.hexdigest()


def add_works(db):
    books = json_file("enrich/books.json")
    popularity = json_file("signals/books.json")
    updates = json_file("signals/online.json")
    art = {}
    for work in chain(catalog.works(), video_catalog.works(), dataset_catalog.works(), art_catalog.works()):
        wid = work["id"]
        # Index a common subject for period sources and matching videos.
        if (any(s.startswith("Depressions -- 1929") or "great depression" in s.lower()
                for s in work["subjects"]) or wid in {
                "pg104", "pg5038", "pg5767"}):
            if "The Great Depression" not in work["subjects"]:
                work["subjects"].insert(0, "The Great Depression")
        numbers = [e["url"].split("/")[-1] for e in work["editions"]]
        db.executemany("INSERT INTO pg VALUES (?,?)", ((n, wid) for n in numbers))
        top = max(
            numbers, key=lambda n: popularity.get(n, {}).get("downloads", 0), default=""
        )
        signal = popularity.get(top, {})
        data = next((books[n] for n in numbers if n in books), {})
        extra = {
            key: popularity[n][key]
            for n in numbers
            if n in popularity
            for key in ("openlibrary", "wikidata")
            if key in popularity[n]
        }
        extra.update(next((updates[n] for n in numbers if n in updates), {}))
        aliases = [work["title"], work["author"], catalog.normalize(work["title"])]
        if wid == "pg104":
            work.update(title="First Inaugural Address", year=1933)
        if wid == "pg5767":
            work.update(title="Fireside Chats",
                        description="Roosevelt’s radio addresses from 1933 to 1944. "
                                    "The LibriVox edition is read by volunteers.")
        if data:
            work["editions"].insert(0, data["edition"])
            work["categories"] = list(
                dict.fromkeys(
                    data["categories"] + [c for c in work["categories"] if c != "Other"]
                )
            )
            for key in ("title", "author", "description", "year", "wikipedia"):
                if data.get(key):
                    work[key] = data[key]
            if data.get("cover"):
                path = Path(data["cover"]).name
                art[wid] = (
                    "artwork/" + path
                    if (ROOT / "artwork" / path).exists()
                    else "enrich/covers/" + path
                )
        if signal.get("wikipedia"):
            work.setdefault("wikipedia", signal["wikipedia"])
        for k, v in extra.items():
            if v and k in (
                "wikidata",
                "wikipedia",
                "openlibrary",
                "rating",
                "ratingsCount",
                "year",
                "summary",
                "revision",
            ):
                work.setdefault(k, v)
        work["downloadId"] = top
        downloads = signal.get("downloads")
        contributors = []
        versions = []
        dataset = work.get("dataset", {})
        if artwork := work.get("art"):
            for record in [artwork, *artwork.get("alternate", [])]:
                versions.append((wid, record["source"], "", ""))
            aliases.extend(art_catalog.search_terms(artwork))
            if artwork.get("publicDomain"):
                art[wid] = f"museums/covers/{wid}.webp"
        if dataset:
            versions.append((wid, dataset["source"], "", ""))
            aliases.extend(dataset_catalog.search_terms(dataset))
        for v in work["editions"] + work["recordings"] + work.get("videos", []):
            if work.get("kind"):
                aliases.append(v["source"])
            for role in ("translator", "editor"):
                if v.get(role):
                    contributors.append(v[role])
            aliases.append(v["label"])
            contributors.extend(v.get("narrators", []))
            count = v.get("reader_count", 0)
            voice = "solo" if count == 1 else ("multi" if count > 1 else "")
            for language in v["language"].split(", "):
                versions.append((wid, v["source"], language, voice))
        db.executemany("INSERT INTO versions VALUES (?,?,?,?)", versions)
        db.executemany(
            "INSERT INTO categories VALUES (?,?)",
            ((cat, wid) for cat in work["categories"]),
        )
        pick = min((PICKS.index(n) for n in numbers if n in PICKS), default=None)
        hits = discovery.dictionary().matches(work)
        work["_areas"] = discovery.dictionary().area_membership(work, hits)
        title, author = work["title"], work["author"]
        row = db.execute(
            "INSERT INTO works VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                wid,
                title,
                author,
                work.get("year"),
                downloads,
                len(work["editions"]),
                len(work["recordings"]),
                json.dumps(work, ensure_ascii=False, separators=(",", ":")),
                None,
                pick,
                work.get("kind"),
                work.get("priority"),
                dataset.get("start"),
                dataset.get("end"),
                bool(artwork),
            ),
        )
        db.executemany("INSERT INTO topic_hits VALUES (?,?,?,?)",
                       ((n, row.lastrowid, score, reason)
                        for n, score, reason in hits))
        db.executemany("INSERT INTO area_hits VALUES (?,?)",
                       ((slug, row.lastrowid) for slug in work["_areas"]))
        db.execute(
            "INSERT INTO search(rowid,title,author,subjects,contributors,aliases,description) VALUES (?,?,?,?,?,?,?)",
            (
                row.lastrowid,
                title,
                author,
                " ".join(work["categories"] + work["subjects"]),
                " ".join(contributors),
                " ".join(aliases),
                work["description"],
            ),
        )
    return art


def set_covers(db, art):
    # Rank before checking availability so missing covers never widen a category's quota.
    rows = db.execute(
        """
        SELECT id FROM (
            SELECT w.id, w.downloads,
                row_number() OVER (PARTITION BY c.name ORDER BY w.downloads DESC,w.id) AS position
            FROM categories c JOIN works w ON c.work = w.id WHERE NOT artwork
        ) WHERE position <= ? GROUP BY id ORDER BY downloads DESC,id
    """,
        (TOP_N,),
    ).fetchall()
    # Use each movement's significance order for art. Unclassified works
    # compete in their medium. A work qualifying more than once costs one slot.
    rows += db.execute("""
        WITH objects AS (
            SELECT id, priority, title, json_extract(details,'$.art') AS a
            FROM works WHERE artwork
        ), ranked AS (
            SELECT objects.id, priority, row_number() OVER (
                PARTITION BY coalesce(m.value,json_extract(a,'$.medium'))
                ORDER BY priority, title, objects.id
            ) AS position
            FROM objects LEFT JOIN json_each(a,'$.movements') m
        )
        SELECT id FROM ranked WHERE position<=? GROUP BY id ORDER BY priority,id
    """, (TOP_N,)).fetchall()
    total = 0
    for (wid,) in rows:
        if wid in art and (ROOT / art[wid]).is_file():
            size = (ROOT / art[wid]).stat().st_size
            if total + size <= COVER_LIMIT:
                db.execute("UPDATE works SET cover=? WHERE id=?", (art[wid], wid))
                total += size
    return total


def build(path, stamp):
    db = sqlite3.connect(path)
    try:
        db.executescript(SCHEMA)
        art = add_works(db)
        db.executescript(INDEXES)
        db.executemany("INSERT INTO navigation VALUES (?,?)",
                       ((n, json.dumps(links)) for n, links in enumerate(discovery.navigation(db))))
        total = set_covers(db, art)
        datasets = [json.loads(row[0]) for row in db.execute(
            "SELECT json_extract(details,'$.dataset') FROM works WHERE data_start IS NOT NULL"
        )]
        meta = dict(
            **discovery.directory(db),
            **art_catalog.metadata(db),
            datasetSources=sorted({d["source"] for d in datasets}),
            datasetPlaces=sorted({place for d in datasets for place in d["places"]}),
            frequencies=sorted({d["frequency"] for d in datasets}),
            datasetTotal=len(datasets),
            chartTotal=sum("chart" in d for d in datasets),
            total=db.execute("SELECT count(*) FROM works").fetchone()[0],
            categories=[
                dict(name=n, count=c)
                for n, c in db.execute(
                    "SELECT name,count(*) FROM categories GROUP BY name"
                )
            ],
            languages=[
                l
                for (l,) in db.execute(
                    'SELECT DISTINCT language FROM versions WHERE language != "" ORDER BY language'
                )
            ],
            videoKinds=[row[0] for row in db.execute("SELECT DISTINCT kind FROM works WHERE kind IS NOT NULL ORDER BY kind")],
            videoSources=[row[0] for row in db.execute(
                "SELECT DISTINCT source FROM versions JOIN works ON work=id WHERE kind IS NOT NULL ORDER BY source"
            )],
            videoTotal=db.execute("SELECT count(kind) FROM works").fetchone()[0],
            covers=db.execute("SELECT count(cover) FROM works").fetchone()[0],
            coverBytes=total,
        )
        db.executemany(
            "INSERT INTO meta VALUES (?,?)",
            [("stamp", stamp), ("info", json.dumps(meta))],
        )
        db.commit()
        print(
            f"Indexed {meta['total']:,} works with {meta['covers']} thumbnails.",
            flush=True,
        )
    finally:
        db.close()


def prepare():
    stamp = fingerprint()
    DB.parent.mkdir(exist_ok=True)
    if DB.exists():
        db = sqlite3.connect(DB)
        try:
            if db.execute("SELECT value FROM meta WHERE name='stamp'").fetchone() == (
                stamp,
            ):
                return
        finally:
            db.close()
    print("Building search index…", flush=True)
    with TemporaryDirectory(dir=DB.parent) as scratch:
        temp = Path(scratch) / DB.name
        build(temp, stamp)
        os.replace(temp, DB)


if __name__ == "__main__":
    prepare()
