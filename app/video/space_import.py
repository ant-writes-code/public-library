"""Reproduce the space collection from public catalog metadata. No media downloads."""
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/"
OPEN = "o-avdieiev/openfootage/db99aed035f80c12378604fd83b78dba756418c4/tests/fixtures/"
MOON = "rmluck/NASA-Media-Explorer/269cdbf8608c1cca7f97b19bea8b7b51b0cff64e/data/nasa_full_corpus/nasa_data_1969.json"
SPACE = "crypticsaiyan/Ephemeris/e90c7209c6b45e83f771542d3ad25a7ace887e60/data/candidates.json"
COMMONS = {
    61243021: ("Memories of Apollo 11 — Mónica Mihánovich", "Casa Rosada", "Spanish"),
    91010657: ("Apollo 11 Moonwalk", "NASA", "English"),
    96464383: ("Jack King’s Apollo 11 Launch Commentary", "NASA Kennedy Space Center", "English"),
    99745199: ("Apollo 11 Films from the National Archives", "US National Archives", "English"),
    148077485: ("The Apollo 11 Mission", "NASA Kennedy Space Center", "English"),
}


def read(path):
    with urlopen(BASE + path, timeout=45) as response:
        return response.read()


def records():
    for page in json.loads(read(OPEN + "commons/search_page.json"))["query"]["pages"]:
        number = page["pageid"]
        title, creator, language = COMMONS[number]
        info = page["imageinfo"][0]
        rights = info["extmetadata"]["LicenseShortName"]["value"]
        video = dict(source="Wikimedia Commons", label="Apollo 11 collection", language=language,
                     seconds=round(info["duration"]), url=info["descriptionurl"], rights=rights)
        work = dict(id=f"commons-{number}", title=title, author=creator, kind="Historical footage",
                    categories=["Science", "History"], subjects=["Apollo 11", "Moon landing", "Space exploration"],
                    videos=[video])
        if number == 91010657:
            work.update(priority=2, year=1969, description="The restored recording of the first lunar walk. "
                        "Follow Neil Armstrong and Buzz Aldrin on the surface of the Moon in July 1969.")
        yield work

    mars = json.loads(read(OPEN + "nasa/search_perseverance.json"))["collection"]["items"]
    rows = [v["data"][0] for v in mars] + list(map(json.loads, read(MOON).splitlines()))
    rows += json.loads(read(SPACE))["candidates"]
    seen, titles = set(), set()
    for r in rows:
        if r["media_type"] != "video":
            continue
        raw = r["nasa_id"].strip()
        title = re.sub(r"^(?:Video - |HQ-\d+, )", "", " ".join(r["title"].split()))
        if not raw or raw in seen or title.lower() in titles or not 6 <= len(title) <= 125:
            continue
        if not re.search("[a-z]{3}", title) or re.search(r"_|\bThis Week|B[- ]?roll|\.(mp4|mov)$|^KSC-", title, re.I):
            continue
        seen.add(raw)
        titles.add(title.lower())
        tags = [x.strip() for x in (r.get("keywords") or []) if x.strip() and len(x) < 55]
        if r.get("domain"):
            tags.insert(0, r["domain"].replace("_", " ").title())
        tags.append("Space exploration")
        url = "https://images.nasa.gov/details/" + quote(raw, safe="")
        video = dict(source="NASA", url=url, label="NASA Image and Video Library", language="Unknown",
                     rights="Check NASA media guidelines and individual credits")
        doc = re.search(r"launch|splashdown|footage|mission control|landing|touchdown|briefing|remarks|interview|ceremony|views", title, re.I)
        work = dict(id="nasa-" + sha256(raw.encode()).hexdigest()[:16], title=title,
                    author="NASA" + (" · " + r["center"] if r.get("center") else ""),
                    kind="Historical footage" if doc else "Science video",
                    categories=["Science", "Technology"], subjects=list(dict.fromkeys(tags))[:12],
                    videos=[video])
        if title.startswith("Perseverance Rover’s Descent"):
            work.update(priority=3, year=2021, description="Onboard cameras captured the descent of the "
                        "Perseverance rover to Jezero Crater on Mars in February 2021.")
        if title.startswith("First Images from the James Webb Space Telescope"):
            work.update(priority=5, year=2022)
        if title.startswith("Eagle Has Landed"):
            work.update(priority=6, year=1969, kind="Documentary")
        yield work


if __name__ == "__main__":
    works = list(records())
    assert len(works) > 300 and len({w["id"] for w in works}) == len(works)
    Path(__file__).with_name("space.json").write_text(json.dumps(works, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(len(works), "space entries")
