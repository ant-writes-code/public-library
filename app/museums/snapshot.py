"""Import National Gallery of Art CSVs, Wikidata genre statements and CC0 thumbnails.

See README.md for the filenames, revisions and source links. This maintainer
step is independent of the offline build and requires ImageMagick for WebP.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parent
STYLE = {
    "Impressionist": "Impressionism", "Post-Impressionist": "Post-Impressionism",
    "Gothic": "Gothic art", "Medieval": "Medieval art", "Romantic": "Romanticism",
    "Rococo": "Rococo", "Renaissance": "Renaissance", "Baroque": "Baroque",
    "Realist": "Realism", "Neoclassic": "Neoclassicism", "Symbolist": "Symbolism",
    "Abstract Expressionist": "Abstract Expressionism", "Pop": "Pop Art", "Minimalist": "Minimalism",
    "German Expressionist": "Expressionism", "Austrian Expressionist": "Expressionism",
    "Abstraction": "Abstract art", "Fauve": "Fauvism", "Futurist": "Futurism",
    "Conceptual Art": "Conceptual art", "Art Nouveau": "Art Nouveau", "Modernist": "Modernism",
    "Neo-Impressionist": "Neo-Impressionism", "Surrealist": "Surrealism", "Cubist": "Cubism",
    "Ukiyo-e": "Japanese prints", "Post-Minimalist": "Post-Minimalism",
}
CREDITS = {
    "Rembrandt van Rijn": "Rembrandt", "Edouard Manet": "Édouard Manet",
    "Andō Hiroshige": "Utagawa Hiroshige", "Sir Peter Paul Rubens": "Peter Paul Rubens",
    "Auguste Renoir": "Pierre-Auguste Renoir", "Georgia O'Keeffe": "Georgia O’Keeffe",
    "Joseph Mallord William Turner": "J. M. W. Turner", "Jean Honoré Fragonard": "Jean-Honoré Fragonard",
}
# Hand selections use object numbers, never a creator's entire career.
TAGS = {
    "Northern Renaissance": "46 51 598 41598 41599 41645",
    "High Renaissance": "26 27 28 1196 12131",
    "Dutch Golden Age": "63 79 82 83 85 1236 46437",
    "Fauvism": "106384", "Pop Art": "72039 61318",
    "Pointillism": "53139 61383 157929", "Art Nouveau": "56662",
    "Harlem Renaissance": "166444 166490", "American painting": "45961 61252 131206",
    "Hudson River School": "50727 52450 52451 52452 52453 166436",
    "Romanticism": "74798 130555 139124", "Modernism": "70178 70179 70180 70181 70182 70183",
    "Abstract art": "56670 70180 195814 55819", "Surrealism": "46590",
    "Realism": "30231 43681 46485 46587", "Rococo": "46303",
    "Neoclassicism": "46114", "Japanese prints": "49078 181425 183183 224457",
}
TOPICS = {
    "Great Depression": "73830 149055 148330 149252 169312 208640",
    "Dust Bowl": "208640", "American Civil War": "45961 46411 142249 142252 142253 198172",
    "World War II": "119195 146243", "Napoleon": "46114",
    "Spanish Civil War": "142126 142129 142130 142139 142140 142141 173424 173425",
    "Martin Luther King Jr": "194796 195953 196121 197797 198256",
    "Civil rights movement": "194796 195953 198256", "Nelson Mandela": "172547",
    "Apartheid": "172547", "South Africa": "172547", "Berlin Wall": "232890",
    "West Germany": "211901 230774", "Bahamas": "214174", "Andorra": "86531",
    "Grenada": "175631", "Persia": "41201", "Spain": "142126 142129 142130 173424",
    "Slavery": "166444", "George Washington": "561 565",
}
HIGHLIGHTS = {
    1: "50724 61379 79 1236 46569 106382 142126 195953 106384",
    2: "26 166444 12200 46114 55819 50727 46303 166436 46 50298 43624 61368",
    3: "88 41598 74798 195471 72039 46624 56670 56662 74796 73830 208640 52451 70179",
    4: "173424 194796 172547 214174 175631 86531 232890 92 117 1211 1158 24 21 1225 164967 1224 53139 61383 46566 46437 46681 46485 195814",
    5: "166503 46495 61374 61377 169312 61252 10153 130555 46590 49078 149055 46411 45961",
}
NOTES = {
    "172547": "García called for the release of South African political prisoners in this 1981 print, nine years before Mandela was freed.",
    "195953": "Benedict J. Fernandez photographed King addressing a crowd in New York in 1967.",
    "142126": "David Seymour, also known as Chim, documented fighting on the Republican side during the Spanish Civil War.",
    "208640": "Dorothea Lange photographed Florence Owens Thompson and her children at a pea pickers’ camp in Nipomo, California, during the Great Depression.",
    "50727": "Thomas Cole, a founder of the Hudson River School, painted this mountain pass in New Hampshire’s White Mountains.",
    "106384": "Matisse used patches of pure color for the boats, water and window frame in this early example of Fauvism.",
    "164967": "A study for Seurat’s large canvas at the Art Institute of Chicago.",
    "166444": "Aaron Douglas used layered silhouettes to depict the Atlantic slave trade. The painting was part of a mural series for the 1936 Texas Centennial.",
}


def write(name, data):
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding="utf8")


def paintings(archive):
    """Recover only structured Wikidata facts, keyed by work QID."""
    facts = {}
    with tarfile.open(archive) as source:
        for item in source:
            if item.name.endswith("/paintings.json"):
                rows = json.load(source.extractfile(item))
                for row in rows["paintings"]:
                    if row.get("genre"):
                        facts[row["wikidata_id"]] = row["genre"]
    return facts


def thumbnails(archive):
    with tarfile.open(archive) as source:
        data = next(item for item in source if item.name.endswith("/index.html"))
        html = source.extractfile(data).read().decode()
        wk = json.JSONDecoder().raw_decode(html.split("const WK = ")[1])[0]
        thumbs = {Path(i.name).stem.lower().replace("_", "-"): i for i in source
                  if re.search(r"/thumbs/(?:NGA|AIC|Met)_\d+\.jpg$", i.name)}
        extra = []
        for row in wk["works"]:
            prefix = ["aic", "met", "nga"][row[4]]
            wid = prefix + "-" + row[7]
            if wid not in thumbs:
                continue
            path = ROOT / "covers" / (wid + ".webp")
            if not path.exists():
                subprocess.run(["convert", "jpg:-", "-thumbnail", "360x300>", "-strip",
                                "-quality", "78", str(path)], input=source.extractfile(thumbs[wid]).read(), check=True)
            if prefix != "nga":
                base = "www.artic.edu/artworks/" if prefix == "aic" else "www.metmuseum.org/art/collection/search/"
                # Use the approximate date only as a fallback. Artist-level
                # movement labels here are not object classifications.
                extra.append(dict(id=wid, author=wk["artists"][row[5]], title=row[6],
                                  year=row[0], date=f"c. {row[0]}", medium="Painting",
                                  publicDomain=True, url="https://" + base + row[7],
                                  subjects=[], movements=[]))
        write("paintings.json", extra)
        return set(thumbs)


def nga(directory, thumbs, facts):
    csv.field_size_limit(2**24)

    def rows(filename):
        with (directory / filename).open(encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)

    priority = {k: n for n, ids in HIGHLIGHTS.items() for k in ids.split()}
    movements, topics, places = defaultdict(list), defaultdict(list), {}
    for table, target in [(TAGS, movements), (TOPICS, topics)]:
        for label, ids in table.items():
            for k in ids.split():
                target[k].append(label)
    countries = json.loads((ROOT.parent / "discovery/places.json").read_text())
    for r in rows("objects_terms.csv"):
        k, term, kind = r["objectid"], r["term"], r["termtype"]
        if kind == "Style" and term in STYLE:
            movements[k].append(STYLE[term])
        if kind == "Place Executed" and term in countries and term != "Georgia":
            places[k] = term
    # Additional known places of creation for selected highlights.
    for country, ids in {
        "France": "61379 61374 74796 106384 53139 61383 157929 106382 61368 46114 12200",
        "Italy": "50724 26 27 28 24", "Netherlands": "79 1236 46437",
        "United States": "50727 55819 166444 208640 169312 195953 70179 195814 61252",
        "Japan": "49078 181425 183183 224457",
    }.items():
        places.update(dict.fromkeys(ids.split(), country))
    photos = {r["depictstmsobjectid"]: r["iiifthumburl"] for r in rows("published_images.csv")
              if r["viewtype"] == "primary" and r["openaccess"] == "1" and r["iiifthumburl"]}
    artists = defaultdict(set)
    for person in rows("constituents.csv"):
        if person["wikidataid"] and person["constituenttype"] == "individual":
            artists[person["forwarddisplayname"]].add(person["wikidataid"])
    genres, count = {}, 0
    with gzip.GzipFile(str(ROOT / "nga.jsonl.gz"), "wb", mtime=0) as file:
        for row in rows("objects.csv"):
            k = row["objectid"]
            wid = "nga-" + k
            if row["accessioned"] != "1" or not (k in movements or k in topics or k in priority or
                    wid in thumbs or row["classification"] == "Painting"):
                continue
            artist, title = row["attribution"], " ".join(row["title"].split())
            if not artist or not title:
                continue
            item = dict(id=wid, title=title, author=CREDITS.get(artist, artist), date=row["displaydate"],
                        medium=row["classification"], subjects=topics[k], movements=list(dict.fromkeys(movements[k])),
                        url=f"https://www.nga.gov/collection/art-object-page.{k}.html")
            if len(artists[artist]) == 1:
                item["artistId"] = next(iter(artists[artist]))
            qid = row["wikidataid"]
            if qid:
                item["wikidata"] = qid
                if qid in facts:
                    genres[qid] = facts[qid]
            if k in photos:
                item.update(image=photos[k], publicDomain=True)
            if k in places:
                item["country"] = places[k]
            if row["beginyear"]:
                item["year"] = int(row["beginyear"])
            if k in priority:
                item["priority"] = priority[k]
            if k in NOTES:
                item["description"] = NOTES[k]
            file.write((json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
            count += 1
    write("wikidata.json", genres)
    print(count, "National Gallery objects,", len(genres), "Wikidata genres,", len(thumbs), "thumbnails")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    nga(directory, thumbnails(directory / "550.tar.gz"), paintings(directory / "wd.tar.gz"))
