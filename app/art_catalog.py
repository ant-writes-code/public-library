"""Normalize the six museum snapshots and enrich works by exact Wikidata ID."""
import gzip
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).parent / "museums"
SOURCES = {
    "nga": ("National Gallery of Art", "www.nga.gov"),
    "met": ("The Metropolitan Museum of Art", "www.metmuseum.org"),
    "aic": ("Art Institute of Chicago", "www.artic.edu"),
    "moma": ("Museum of Modern Art", "www.moma.org"),
    "saam": ("Smithsonian American Art Museum", "americanart.si.edu"),
    "cma": ("Cleveland Museum of Art", "www.clevelandart.org"),
}
IMAGE_HOSTS = {"api.nga.gov", "images.metmuseum.org", "openaccess-cdn.clevelandart.org"}
# A short opening wall. All other order is determined by source selections,
# then illustrated highlights, then the remainder of the collection.
WALL = ["aic-27992", "nga-61379", "met-435844", "nga-50724", "aic-28560", "nga-46569",
        "met-436105", "nga-1236", "nga-106382", "met-435809", "nga-79", "aic-16568"]


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


def validate(record, prefix):
    wid = record["id"]
    if not re.fullmatch(prefix + r"-[a-z0-9-]+", wid) or not record["author"] or not record["title"]:
        raise ValueError(f"Invalid object {wid}")
    url = urlsplit(record["url"])
    if url.scheme != "https" or url.netloc != SOURCES[prefix][1] or not url.path.strip("/"):
        raise ValueError(f"Invalid object link {wid}")
    if record.get("image"):
        image = urlsplit(record["image"])
        if image.scheme != "https" or image.netloc not in IMAGE_HOSTS or record.get("publicDomain") is not True:
            raise ValueError(f"Invalid image link or permissions for {wid}")
    for field in ("wikidata", "artistId"):
        if field in record and not re.fullmatch(r"Q[1-9][0-9]*", record[field]):
            raise ValueError(f"Invalid {field} for {wid}")
    if not all(isinstance(record[k], list) and all(isinstance(s, str) and s.strip() for s in record[k])
               for k in ("movements", "subjects")):
        raise ValueError(f"Invalid subject or movement for {wid}")


def records():
    with gzip.open(ROOT / "nga.jsonl.gz", "rt", encoding="utf8") as f:
        for line in f:
            yield "nga", json.loads(line)
    for prefix in sorted(SOURCES.keys() - {"nga"}):
        for row in read(prefix):
            yield prefix, row


def works():
    # Museum IDs are the stable keys. A QID can refer to a portfolio or
    # multiple panels, so it is unsafe to merge distinct accessions by QID.
    paintings = {p["id"]: p for p in read("paintings")}
    genres = read("wikidata")
    unique = {}
    for prefix, row in records():
        wid = row["id"]
        validate(row, prefix)
        if wid in unique:
            raise ValueError(f"Duplicate museum object {wid}")
        unique[wid] = row
    for wid, p in paintings.items():
        validate(p, wid.split("-")[0])
        existing = unique.setdefault(wid, p)
        for key in ("date", "year", "medium"):
            if not existing.get(key):
                existing[key] = p[key]
        existing["publicDomain"] = True

    # Verified impressions of the same print and casts of one sculpture.
    # Keep the museum-specific dates and links, including the later cast.
    for primary, other in [("met-36491", "aic-89503"), ("met-336228", "aic-4091"),
                           ("met-485540", "moma-81179")]:
        first, copy = unique[primary], unique.pop(other)
        if first["author"] != copy["author"] or first["medium"] != copy["medium"]:
            raise ValueError(f"Check impressions for {primary}")
        first["alternate"] = [dict(source=SOURCES[other.split("-")[0]][0],
                                   url=copy["url"], date=copy["date"])]
        for key in ("artistId", "country"):
            if copy.get(key):
                first.setdefault(key, copy[key])
        for key in ("movements", "subjects"):
            first[key] = list(dict.fromkeys(first[key] + copy[key]))
    for wid, row in unique.items():
        source = SOURCES[wid.split("-")[0]][0]
        art = {k: row[k] for k in ("url", "date", "medium", "movements", "country", "publicDomain",
                                  "image", "wikidata", "artistId", "alternate") if k in row}
        art["source"] = source
        art["medium"] = {"Decorative Art": "Decorative art", "Ceramic": "Ceramics"}.get(art["medium"], art["medium"])
        subjects = [*art["movements"], *row["subjects"]]
        if wid == "moma-63658":
            subjects.append("Latin America")
        genre = genres.get(row.get("wikidata"))
        if genre:
            subjects.append(genre)
        priority = row.get("priority", 90)
        if (ROOT / "covers" / (wid + ".webp")).exists() and art.get("publicDomain"):
            priority = min(48, priority)
        if wid in WALL:
            priority = WALL.index(wid) - len(WALL)
        work = dict(id=wid, title=row["title"], author=row["author"], priority=priority,
                    description=row.get("description", ""), subjects=list(dict.fromkeys(subjects)),
                    art=art, categories=["Art"], editions=[], recordings=[], languages=[])
        if row.get("year") is not None:
            work["year"] = row["year"]
        yield work


def search_terms(art):
    return [art["source"], art["date"], art["medium"], art.get("country", ""),
            art.get("wikidata", ""), art.get("artistId", ""),
            *(v["source"] for v in art.get("alternate", []))]


def metadata(db):
    rows = [(author, json.loads(data), priority, bool(cover)) for author, data, priority, cover in
            db.execute("SELECT author, json_extract(details,'$.art'), priority, cover FROM works WHERE artwork")]
    return dict(artTotal=len(rows), artCovers=sum(c for _, _, _, c in rows),
                artImages=sum(bool(a.get("image")) and not c for _, a, _, c in rows),
                artArtists=sorted({name for name, _, p, _ in rows if p < 48 and name != "Unknown"}),
                artSources=sorted({a["source"] for _, a, _, _ in rows}),
                artCountries=sorted({a["country"] for _, a, _, _ in rows if a.get("country")}),
                artMovements=sorted({m for _, a, _, _ in rows for m in a["movements"]}),
                artMedia=sorted({a["medium"] for _, a, _, _ in rows if a["medium"]}))
