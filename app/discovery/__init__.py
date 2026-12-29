"""Topic dictionary and shared pre-ranked matches for SQLite and the offline worker."""
from collections import defaultdict
from functools import cache
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).parent
# Only interpret an alias inside a longer query when the remaining words can
# qualify it. Otherwise a book title containing e.g. Washington stays searchable.
QUALIFIERS = ("history historical biography biographies speech speeches address addresses "
              "inaugural memoirs letters book books audio film films footage video "
              "documentary data gdp economy economic per capita population unemployment "
              "inflation climate rainfall temperature spending military prices growth "
              "music poetry painting paintings architecture art literature").split()
# Context series for US terms. Never infer relevance from a date alone.
ECONOMY = ["fred-unrate", "fred-gdpca", "maddison-usa", "owid-2753", "nhgis-expansion"]
# Start a broad country query with a survey or national record where available.
PLACE_FEATURES = {
    "United States": ["pg16960", "pg5", "pg18", "course-yale-hist-116"],
    "United Kingdom": ["pg60524", "maddison-gbr"],
    "India": ["pg46151", "pg3310", "pg20847", "maddison-ind"],
    "Czechia": ["maddison-cze", "pg49955"],
    "Brazil": ["pg72778", "maddison-bra"],
    "China": ["pg11367", "maddison-chn"],
    "Niger": ["maddison-ner"],
    "Guinea": ["maddison-gin"],
}
PLACE_LINKS = {
    "United States": ["American Revolution", "American Civil War", "Great Depression"],
    "United Kingdom": ["British Empire", "Industrial Revolution", "England", "Scotland"],
    "France": ["French Revolution", "Napoleon", "Impressionism"],
    "Germany": ["World War I", "World War II", "Berlin Wall"],
    "Japan": ["Ukiyo-e", "Hokusai", "Pearl Harbor"],
    "Vietnam": ["Vietnam War", "Cold War"],
    "Egypt": ["Ancient Egypt", "Suez Canal"],
    "India": ["Mahatma Gandhi", "British Empire"],
    "Russia": ["Russian Revolution", "Soviet Union"],
    "Soviet Union": ["Russia", "Cold War", "Space Race"],
    "China": ["Chinese painting", "Chinese history"],
    "Italy": ["Ancient Rome", "Italian Renaissance", "Leonardo da Vinci"],
    "Korea": ["North Korea", "South Korea", "Korean War"],
    "South Korea": ["North Korea", "Korean War"],
    "North Korea": ["South Korea", "Korean War"],
    "Congo": ["Republic of the Congo", "Democratic Republic of the Congo"],
    "Georgia": ["Georgia USA"],
}
# Exclude longer names with different geography. Data uses exact place fields.
PLACE_EXCLUSIONS = {
    "Mexico": ["New Mexico"], "Georgia": ["Georgia US", "Georgia United States",
        "Atlanta Georgia", "Georgia Ga", "Georgia history civil war", "Georgia slavery"],
    "India": ["West India", "India ink"],
    "Grenada": ["Nieuw Grenada", "New Grenada"],
    "Niger": ["Haut Senegal Niger"], "Guinea": ["Papua New Guinea", "Guinea Bissau", "New Guinea",
        "Equatorial Guinea", "Guinea pig", "Guinea pigs"],
    "Dominica": ["Dominican Republic"], "Sudan": ["South Sudan"],
    "Republic of the Congo": ["Democratic Republic of the Congo", "Congo Democratic Republic"],
    "China": ["China ware", "White House China"], "Ireland": ["Northern Ireland"],
    "Jordan": ["Jordan River", "River Jordan"],
}


def fold(value):
    text = unicodedata.normalize("NFD", value.lower())
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in text if not unicodedata.combining(c))))


def key(s):
    return fold(s).removeprefix("the ")


def read(name):
    path = ROOT / (name + ".json")
    return json.loads(path.read_text(encoding="utf8"))


def places():
    for name, aliases in read("places").items():
        # Acronyms such as US, or a bare author name, are weak evidence of place.
        phrases = [x for x in aliases if len(x) > 4 and x not in (
            "America", "Georgia country", "Republic of Georgia", "Korea Republic of")]
        if name in ("East Germany", "West Germany"):
            phrases = []  # e.g. Leipzig (Germany) -- East ... is not the former state
        if name == "United Kingdom":
            phrases.extend(["Great Britain", "Britain"])
        if name == "Korea":
            phrases.extend(["North Korea", "South Korea"])
        if name == "China":
            aliases = [*aliases, "Chinese history"]
        if name == "Georgia":
            phrases = ["Georgia Republic", "Republic of Georgia", "Kingdom of Georgia"]
        yield dict(name=name, aliases=aliases, phrases=phrases, strict=name == "Georgia",
                   feature=PLACE_FEATURES.get(name, []),
                   exclude=PLACE_EXCLUSIONS.get(name, []), related=PLACE_LINKS.get(name, []))


def records():
    yield from (("Place", place) for place in places())
    for group, kind in (("presidents", "US president"), ("history", "History"),
                        ("art", "Art"), ("subjects", "Subject")):
        for record in read(group):
            yield ("Artist" if record.get("artist") else kind), record
    for record in read("expanded"):
        yield ("Person" if record.get("person") else "Subject"), record


def spans(t):
    return t.get("terms") or ([t["years"]] if t.get("years") else [])


def overlaps(d, t):
    if not spans(t):
        return True
    observed = d.get("observationYears")
    if d.get("chart"):
        observed = [int(s[:4]) for s in d["chart"]["labels"]]
    return any(any(start <= y <= end for y in observed) if observed else
               d["start"] <= end and d["end"] >= start for start, end in spans(t))


class Dictionary:
    def __init__(self):
        self.topics = []
        self.aliases = {}
        self.candidates = defaultdict(set)
        self.featured = defaultdict(dict)
        self.geography = defaultdict(set)
        self.areas = read("areas")
        self.tag_areas = defaultdict(set)
        self.pick_areas = defaultdict(set)
        self.video_areas = defaultdict(set)
        for area in self.areas:
            for tag in area["tags"]:
                self.tag_areas[tag].add(area["slug"])
            for wid in area["picks"]:
                self.pick_areas[wid].add(area["slug"])
            for video in area.get("videoKinds", []):
                self.video_areas[video].add(area["slug"])
        for kind, record in records():
            n = len(self.topics)
            name = record["name"]
            aliases = {key(x) for x in [name, *record.get("aliases", [])]}
            phrases = record.get("phrases", []) + ([] if record.get("strict") else [name])
            topic = dict(name=name, kind=kind, related=record.get("related", []),
                         phrases=list(dict.fromkeys(fold(p) for p in phrases)),
                         exclude=[fold(p) for p in record.get("exclude", [])])
            areas = set(record.get("areas", []))
            areas.update(a["slug"] for a in self.areas if kind in a.get("kinds", []) or name in a["topics"])
            if name in ("Nelson Mandela", "Mahatma Gandhi", "Napoleon Bonaparte",
                        "Winston Churchill", "Martin Luther King Jr"):
                topic["role"] = "Leader"
                areas.add("people")
            if name in ("Zora Neale Hurston", "Langston Hughes", "Claude McKay"):
                topic["role"] = "Writer"
                areas.add("people")
            topic["areas"] = sorted(areas)
            for field in ("years", "terms", "role", "aliases"):
                if field in record:
                    topic[field] = record[field]
            self.topics.append(topic)
            for a in sorted(aliases):
                if a in self.aliases:
                    raise ValueError(f"Ambiguous topic alias {a} for {name} and {self.topics[self.aliases[a]]['name']}")
                self.aliases[a] = n
                if kind == "Place":
                    self.geography[a].add(n)
            for p in topic["phrases"]:
                self.candidates[p.split()[0]].add(n)
            for i, wid in enumerate(record.get("feature", [])):
                self.featured[wid][n] = 1000 - i
            for i, wid in enumerate(record.get("charts", [])):
                self.featured[wid][n] = (1100 if record.get("chartFirst") else 850) - i
            if kind == "US president":
                for i, wid in enumerate(ECONOMY):
                    self.featured[wid].setdefault(n, 180 - i)

    def area_membership(self, work, hits):
        areas = set(self.pick_areas.get(work["id"], ()))
        areas.update(self.video_areas.get(work.get("kind"), ()))
        for tag in work["categories"]:
            areas.update(self.tag_areas.get(tag, ()))
        for n, _, _ in hits:
            areas.update(self.topics[n]["areas"])
        return sorted(areas)

    def export(self):
        # Topic membership is computed during the build. Readers only need the
        # names and qualifiers used to recognize queries and display results.
        topics = [{k: v for k, v in t.items() if k not in ("phrases", "exclude")} for t in self.topics]
        return dict(topics=topics, aliases=self.aliases, qualifiers=QUALIFIERS)

    def resolve(self, query):
        """Longest complete topic first, then supported refinements. See portable/search.js."""
        words = key(query).split()[:12]
        for size in range(len(words), 0, -1):
            for i in range(len(words) - size + 1):
                n = self.aliases.get(" ".join(words[i:i+size]))
                if n is None:
                    continue
                rest = words[:i] + words[i+size:]
                if self.topics[n]["kind"] == "US president":
                    rest = [w for w in rest if w not in ("presidency", "administration", "president", "of", "s")]
                elif rest[:2] == ["history", "of"]:
                    rest = ["history", *rest[2:]]
                if all(w in QUALIFIERS or re.fullmatch(r"[0-9]{4}", w) for w in rest):
                    return n, rest
        return None, []

    def artwork_matches(self, work):
        """Use exact labels and credits. A portrait of an artist is not by that artist."""
        art = work["art"]
        importance = work["priority"]
        hits = {}
        creator = self.aliases.get(key(work["author"]))
        if creator is not None and self.topics[creator]["kind"] in ("Artist", "Person"):
            hits[creator] = (1200 - importance, "By the artist")
        for label in work["subjects"]:
            n = self.aliases.get(key(label))
            if n is None:
                continue
            kind = self.topics[n]["kind"]
            if kind == "Artist":
                continue
            if kind == "Art" and self.topics[n]["name"] != "Jazz Age":
                hits[n] = (1150 - importance, "Artwork")
            else:
                hits[n] = (480 - importance, "Related artwork")
        for n, score in self.featured.get(work["id"], {}).items():
            hits[n] = (score, "Selected artwork")
        if art.get("country"):
            for n in self.geography.get(key(art["country"]), ()):
                hits.setdefault(n, (230 - importance, "Origin or culture"))
        return [[n, *hits[n]] for n in sorted(hits)]

    def matches(self, work):
        """Assign a relevance tier per work/topic. Popularity only breaks ties."""
        if work.get("art"):
            return self.artwork_matches(work)
        wid = work["id"]
        d = work.get("dataset")
        title = fold(work["title"])
        fields = [title, *(fold(s) for s in work["subjects"])]
        author = fold(work["author"])
        # Separate boundaries prevent a phrase spanning two unrelated subjects.
        text = " | ".join(" " + f + " " for f in fields)
        explicit = self.featured.get(wid, {})
        possible = set(explicit)
        for token in set(text.split()) | set(author.split()):
            possible.update(self.candidates.get(token, ()))
        geo = set()
        if d:
            for place in d["places"]:
                geo.update(self.geography.get(key(place), ()))
            if wid == "maddison-cog":
                geo.add(self.aliases["republic of the congo"])
            if "United States" in d["places"]:
                geo.discard(self.aliases["georgia"])
                if "Georgia" in d["places"]:
                    possible.add(self.aliases["georgia usa"])
            for area in ("Korea", "Congo"):
                if any(area in p for p in d["places"]):
                    geo.add(self.aliases[key(area)])
            possible.update(geo)
        fiction = not d and not work.get("kind") and any(
            "fiction" in s.lower() for s in work["categories"] + work["subjects"])
        hits = []
        for n in sorted(possible):
            t = self.topics[n]
            kind = t["kind"]
            reason = ""
            if d and not overlaps(d, t):
                continue
            if d and "United States" in d["places"] and "Georgia" in d["places"] and t["name"] == "Georgia (US state)":
                score = 400
            elif n in explicit:
                score = explicit[n]
            elif d and kind == "Place":
                if n not in geo:
                    continue
                score = 455 if wid.startswith("maddison-") and len(d["places"]) == 1 else 280
                if d.get("chart"):
                    score += 100
            else:
                if any(f" {p} " in text for p in t["exclude"]):
                    continue
                phrases = t["phrases"]
                person = kind in ("Artist", "US president", "Person")
                subject = any(f" {p} " in f" {s} " for p in phrases for s in fields[1:])
                direct = any(f" {p} " in f" {title} " for p in phrases)
                if person and author in phrases:
                    score = 630
                elif not (subject or direct):
                    continue
                elif d:
                    score = 340 + 80 * bool(d.get("chart"))
                    if work.get("priority") is not None:
                        score = 650 - work["priority"]
                elif kind == "Place":
                    if not subject and not work.get("kind") and (
                            fiction or len(title) > 260 or "encyclopaedia britannica" in title or t["name"] in
                            {"Georgia", "Jordan", "Chad", "Turkey", "Dominica", "Togo", "Congo"}):
                        continue
                    # A region mentioned in a biography has less geographic
                    # specificity than a full survey or a national chart.
                    score = 450 if subject else 300
                    if work.get("kind") and direct:
                        score = 510
                    if any(s == p or s.startswith((p + " history", p + " description and travel"))
                           for p in phrases for s in fields[1:]):
                        score += 85
                    if subject and direct:
                        score += 40 if work.get("kind") else 80
                        if title in phrases or any(title.startswith(("history of " + p, "a history of " + p))
                                                   for p in phrases):
                            score += 100
                else:
                    score = 440 * subject + 160 * direct
                    if title in phrases:
                        score += 90
                    if work.get("kind") == "Course":
                        score += 65
                if fiction and kind in ("Place", "History", "US president"):
                    score = 105
            if d and spans(t):
                reason = "Period data"
            elif fiction and kind in ("Place", "History", "US president"):
                reason = "Fiction"
            elif kind == "US president" and not d and author in t["phrases"]:
                reason = "By the president"
            elif kind == "Person" and author in t["phrases"]:
                reason = "By the creator"
            hits.append([n, score, reason])
        return hits


@cache
def dictionary():
    return Dictionary()


def navigation(db):
    """Keep links with searchable destinations. Build once alongside the index."""
    rules = dictionary()
    active = {r[0] for r in db.execute("SELECT DISTINCT topic FROM topic_hits")}

    def available(q, current):
        target, rest = rules.resolve(q)
        if target is not None:
            if target not in active or (target == current and not rest):
                return False
            if not rest:
                return True
            terms = " ".join(f'"{w}"*' for w in rest)
            return db.execute("SELECT 1 FROM topic_hits h JOIN search ON search.rowid=h.work "
                              "JOIN works w ON w.rowid=h.work WHERE h.topic=? AND search MATCH ? "
                              "AND (? OR w.data_start IS NULL) LIMIT 1",
                              (target, terms, "history" not in rest)).fetchone()
        phrase = fold(q)
        return phrase and db.execute("SELECT 1 FROM search WHERE search MATCH ? LIMIT 1",
                                     (f'"{phrase}"',)).fetchone()

    for i, t in enumerate(rules.topics):
        links = list(t["related"])
        if t["kind"] == "Place" and i in active:
            # Avoid shortcuts that just repeat a single national GDP result.
            if db.execute("SELECT 1 FROM topic_hits WHERE topic=? LIMIT 1 OFFSET 1", (i,)).fetchone():
                links.extend([t["name"] + " GDP", "History of " + t["name"]])
        yield [q for q in dict.fromkeys(links) if available(q, i)][:6]


def client_rules(db):
    config = dictionary().export()
    config["topics"] = [dict(t, related=json.loads(row[0])) for t, row in zip(
        config["topics"], db.execute("SELECT links FROM navigation ORDER BY topic"), strict=True)]
    return config


def directory(db):
    """Count unique works. A book with a recording contributes to both access formats."""
    formats = ("books", "video", "dataset", "art", "ebook", "audio")
    totals = """count(*),sum(w.kind IS NULL AND w.data_start IS NULL AND NOT w.artwork),
                sum(w.kind IS NOT NULL),sum(w.data_start IS NOT NULL),sum(w.artwork),
                sum(w.ebook>0),sum(w.audio>0)"""

    def coverage(key):
        return {n: dict(total=total, counts=dict(zip(formats, counts))) for n, total, *counts in db.execute(
            f"SELECT {key},{totals} FROM {key}_hits h JOIN works w ON w.rowid=h.work GROUP BY {key}")}

    empty = dict(total=0, counts=dict.fromkeys(formats, 0))
    topics = coverage("topic")
    areas = coverage("area")
    images = {}
    for n, wid in db.execute("""SELECT topic,w.id FROM topic_hits h JOIN works w ON w.rowid=h.work
            WHERE w.artwork AND w.cover IS NOT NULL ORDER BY h.score DESC,w.priority,w.title"""):
        images.setdefault(n, wid)
    profiles = []
    for n, profile in enumerate(client_rules(db)["topics"]):
        profile.update(topics.get(n, empty))
        if n in images:
            profile["image"] = images[n]
        profiles.append(profile)
    counts = db.execute(f"SELECT {totals} FROM works w").fetchone()
    return dict(areas=[dict(a, **areas.get(a["slug"], empty)) for a in dictionary().areas],
                profiles=profiles, formatCounts=dict(zip(formats, counts[1:])),
                sourceCounts=dict(db.execute("SELECT source,count(distinct work) FROM versions GROUP BY source")))
