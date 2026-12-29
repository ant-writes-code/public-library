"""Build curated AIC and MoMA discovery records from their public metadata."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
MOVEMENTS = {r["name"] for r in json.loads(
    (ROOT.parents[1] / "discovery/art.json").read_text(encoding="utf8")
) if not r.get("artist")} | {
    "Art Deco architecture", "De Stijl", "Suprematism", "Neo-Dada", "American Regionalism",
    "American realism", "Action painting", "Vienna Secession", "Color field painting",
    "Conceptual art", "Naïve art", "Mughal painting", "Rajput painting", "Persian painting",
}
# Normalize names only on exact credited matches, never on "school of", "after", etc.
NAMES = {
    "Élisabeth Louise Vigée Le Brun": "Élisabeth Vigée Le Brun",
    "Alphonse Marie Mucha": "Alphonse Mucha", "Jean François Millet": "Jean-François Millet",
    "Joseph Mallord William Turner": "J. M. W. Turner", "Jean Antoine Watteau": "Antoine Watteau",
    "Jean Honoré Fragonard": "Jean-Honoré Fragonard", "Jacques Louis David": "Jacques-Louis David",
    "Jean Auguste Dominique Ingres": "Jean-Auguste-Dominique Ingres",
    "Francisco José de Goya y Lucientes": "Francisco Goya", "Francisco de Goya": "Francisco Goya",
    "Hilaire Germain Edgar Degas": "Edgar Degas", "Michelangelo Buonarroti": "Michelangelo",
    "Rembrandt van Rijn": "Rembrandt", "Paul Cezanne": "Paul Cézanne", "Georgia O'Keeffe": "Georgia O’Keeffe",
    "Vasily Kandinsky": "Wassily Kandinsky", "Kasimir Malevich": "Kazimir Malevich",
    "Domenico Theotokópoulos, called El Greco": "El Greco", "Islamic": "Unknown artist",
}
NOTES = {
    "aic-237293": "Smith brings the Afrofuturist music of Sun Ra into the streets of Chicago through a marching band performance.",
    "aic-192445": "Gallagher’s Watery Ecstatic series imagines life in Drexciya, an underwater world from Afrofuturist mythology.",
    "aic-27992": "Seurat built up the scene on the bank of the Seine with small touches of contrasting colors, a technique known as pointillism.",
    "aic-76816": "This Mughal miniature illustrates a scene from the Akbarnama, a chronicle of the reign of Emperor Akbar.",
    "aic-272694": "Leonardo illustrated Luca Pacioli’s book on geometry and proportion.",
    "aic-11060": "This woodblock print from One Hundred Famous Views of Edo inspired a painted copy by Vincent van Gogh.",
    "aic-282198": "Rockwell prepared this study for an illustration of the Chicago Cubs’ dugout for The Saturday Evening Post.",
    "moma-46897": "Bourke-White photographed one of the metal ornaments projecting from New York’s Chrysler Building, a landmark of Art Deco architecture.",
    "moma-80682": "Rivera created this portable fresco for his 1931 MoMA exhibition. Emiliano Zapata stands at the head of a group of farm workers.",
    "moma-34635": "A drawing for Rivera’s mural at Rockefeller Center in New York, later destroyed.",
    "moma-81324": "Judd used a vertical series of identical units and equal spaces to explore how sculpture occupies a room.",
    "moma-50989": "Lange photographed Florence Owens Thompson and her children in a California farm workers’ camp during the Great Depression.",
    "moma-46373": "Lange photographed a bread line outside a San Francisco soup kitchen during the Great Depression.",
    "moma-56604": "The tracks of machinery around a deserted farm show the displacement of Dust Bowl farmers in Texas.",
    "moma-52710": "Adams photographed daily life near the Rocky Flats plant, which manufactured components for nuclear weapons during the Cold War.",
    "moma-55862": "Spectators watch the Apollo 11 launch in Florida during the Cold War space race.",
    "moma-81631": "Duchamp mounted a bicycle wheel on a stool. This version follows his lost 1913 original.",
    "moma-79809": "Warhol painted 32 canvases, one for each variety of Campbell’s condensed soup then on sale.",
    "moma-79802": "Van Gogh painted this view of the night sky while staying at Saint-Rémy in southern France.",
    "moma-180240": "James Van Der Zee photographed a couple in Harlem during the Harlem Renaissance.",
    "moma-110565": "Walker draws on the visual tradition of cut-paper silhouettes to examine slavery and depictions of the Civil War.",
    "moma-2724": "Josef Albers designed a set of geometric shapes that could be combined to form letters at the Bauhaus.",
}


def work(ident, title, artist, date, medium, tags, priority, country=""):
    if medium == "Painting" and country in {"France", "United States"}:
        tags.append("French painting" if country == "France" else "American painting")
    record = dict(id=ident, title=" ".join(title.split()), author=NAMES.get(artist, artist),
                  date=date, medium=medium, priority=priority)
    if country:
        record["country"] = country
    if m := re.search(r"\b(1[4-9]\d\d|20\d\d)\b", date):
        record["year"] = int(m.group())
    record["movements"] = list(dict.fromkeys(t for t in tags if t in MOVEMENTS))
    record["subjects"] = list(dict.fromkeys(t for t in tags if t not in MOVEMENTS))
    if ident in NOTES:
        record["description"] = NOTES[ident]
    return record


def selections(filename):
    with (ROOT / filename).open(encoding="utf8") as data:
        yield from csv.DictReader(data, delimiter="\t")


def chicago(source):
    # Print series in the checklist include one impression per selected design.
    entries = list(selections("chicago.tsv"))
    ids = {int(i) for entry in entries for i in entry["ids"].split()}
    with source.open(encoding="utf8") as data:
        objects = {r["id"]: r for r in map(json.loads, data) if r["id"] in ids}
    for entry in entries:
        for i in entry["ids"].split():
            obj = objects[int(i)]
            row = work(f"aic-{i}", obj["title"], obj["artist_title"], entry["date"], entry["medium"],
                       entry["topics"].split("|"), int(entry["priority"]), entry["country"])
            row["url"] = f"https://www.artic.edu/artworks/{i}"
            yield row


MEDIUM = {
    "A&D Graphic Design": "Graphic design", "A&D Design": "Design",
    "A&D Mies van der Rohe Archive": "Architectural drawing",
    "A&D Architectural Drawing": "Architectural drawing", "A&D Architectural Model": "Architectural model",
    "A&D Photograph": "Photograph", "Work on Paper": "Work on paper",
}
# Add a small selection for each featured artist, prioritizing stand-alone
# works. This expands name searches without assigning styles from a biography.
MEDIA = ["Painting", "Sculpture", "Installation", "Architectural model", "Design",
         "Photograph", "Print", "Drawing", "Graphic design", "Work on paper", "Architectural drawing"]
ADDITIONAL = """
Louise Bourgeois|Alexander Calder|Bridget Riley|David Hockney|Jean-Michel Basquiat|Keith Haring
Dorothea Tanning|Leonora Carrington|Remedios Varo|Sonia Delaunay|Franz Marc|Gabriele Münter
Kazimir Malevich|Käthe Kollwitz|El Lissitzky|László Moholy-Nagy|Anni Albers|Alma Thomas
Alberto Giacometti|Constantin Brancusi|Jean Arp|Man Ray (Emmanuel Radnitzky)|Max Beckmann
Joan Miró|Paul Klee|Marc Chagall|Giorgio de Chirico|Graham Sutherland|Henry Moore|Camille Pissarro
Gordon Parks|Diane Arbus|Berenice Abbott|Ansel Adams|Henri Cartier-Bresson|Robert Capa|Alfred Stieglitz
Jacob Lawrence|Romare Bearden|Agnes Martin|Louise Nevelson|Eva Hesse|Frank Stella|Judy Chicago
Richard Serra|Barbara Kruger|Lorna Simpson|Robert Frank|Lygia Clark|Yoko Ono|Nam June Paik|Ai Weiwei
""".strip().replace("\n", "|").split("|")


def new_york(source):
    highlights = {}
    for entry in selections("new-york.tsv"):
        for i in entry["ids"].split():
            if i in highlights:
                raise ValueError(f"Repeated MoMA selection {i}")
            highlights[i] = (int(entry["priority"]), entry["topics"].split("|"))
    with source.open(encoding="utf-8-sig") as data:
        rows = {x["ObjectID"]: x for x in csv.DictReader(data) if x["Cataloged"] == "Y" and x["URL"]}
    artists = {rows[i]["Artist"] for i in highlights} | set(ADDITIONAL)
    counts = Counter()
    seen = set()
    candidates = []
    for i, r in rows.items():
        key = (r["Artist"], r["Title"].casefold())
        medium = MEDIUM.get(r["Classification"], r["Classification"])
        if i in highlights:
            rank = highlights[i][0]
        elif (r["Artist"] in artists and not r["Artist"].startswith("Unknown") and
              medium in MEDIA and 2 < len(r["Title"]) <= 105 and
              not re.match(r"(untitled|no title|unknown|plate |page |n\.d\.)", r["Title"], re.I) and
              re.search(r"\b(1[5-9]\d\d|20\d\d)\b", r["Date"])):
            rank = 25 + MEDIA.index(medium)
        else:
            continue
        candidates.append((rank, int(i), key, medium))
    for rank, number, key, medium in sorted(candidates):
        i = str(number)
        r = rows[i]
        artist = r["Artist"]
        if i not in highlights and (counts[artist] >= 12 or key in seen):
            continue
        seen.add(key)
        counts[artist] += 1
        tags = list(highlights[i][1]) if i in highlights else []
        if r["Gender"] == "(Female)":
            tags.append("Women artists")
        if medium == "Painting" and r["Nationality"] in ("(American)", "(French)"):
            tags.append("American painting" if r["Nationality"] == "(American)" else "French painting")
        if medium in {"Architectural drawing", "Architectural model"}:
            tags.append("Architecture")
        date = " ".join(r["Date"].split())
        if len(date) > 90:
            date = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", date).group()
        row = work(f"moma-{i}", r["Title"], artist, date, medium, tags, rank)
        if not r["URL"].endswith(f"/works/{i}"):
            raise ValueError(f"Unrecognized MoMA link {r['URL']}")
        row["url"] = f"https://www.moma.org/collection/works/{i}"
        yield row


def artist_links():
    # Reuse Wikidata links from the companion NGA snapshot only for unambiguous,
    # exact credited names. These links identify artists, not individual objects.
    artists = defaultdict(set)
    with gzip.open(ROOT.parent / "nga.jsonl.gz", "rt", encoding="utf8") as rows:
        for record in map(json.loads, rows):
            if "artistId" in record:
                artists[record["author"]].add(record["artistId"])
    return {key: next(iter(ids)) for key, ids in artists.items() if len(ids) == 1}


def save(name, items, artists):
    rows = sorted(items, key=lambda item: (item["priority"], item["id"]))
    if len(rows) != len({row["id"] for row in rows}):
        raise ValueError(f"Duplicate {name} ID")
    for row in rows:
        if row["author"] in artists:
            row["artistId"] = artists[row["author"]]
    text = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in rows)
    (ROOT.parent / (name + ".json")).write_text("[\n" + text + "\n]\n", encoding="utf8")
    print(name, len(rows), "works by", len({row["author"] for row in rows}), "credited artists")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("allArtworks", type=Path)
    parser.add_argument("Artworks", type=Path)
    args = parser.parse_args()
    artists = artist_links()
    save("aic", chicago(args.allArtworks), artists)
    save("moma", new_york(args.Artworks), artists)
