"""Offline discovery catalog. Load bibliographic facts only, without fetching media."""
import gzip
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

DATA = Path(__file__).resolve().parent / "data"

LANGUAGES = {
    "en": "English", "fr": "French", "de": "German", "nl": "Dutch", "fi": "Finnish",
    "es": "Spanish", "it": "Italian", "pt": "Portuguese", "hu": "Hungarian", "zh": "Chinese",
    "sv": "Swedish", "el": "Greek", "la": "Latin", "eo": "Esperanto", "ca": "Catalan",
    "da": "Danish", "tl": "Tagalog", "pl": "Polish", "no": "Norwegian", "ja": "Japanese",
    "fy": "Frisian", "af": "Afrikaans", "cy": "Welsh", "cs": "Czech", "ga": "Irish",
    "ru": "Russian", "he": "Hebrew", "is": "Icelandic", "fur": "Friulian", "bg": "Bulgarian",
    "enm": "Middle English", "te": "Telugu", "ro": "Romanian", "sl": "Slovenian",
    "ang": "Old English", "sr": "Serbian", "gla": "Scottish Gaelic", "nai": "North American Indian",
    "nah": "Nahuatl", "myn": "Mayan", "ilo": "Iloko", "ceb": "Cebuano", "gl": "Galician",
    "nav": "Navajo", "grc": "Ancient Greek", "oc": "Occitan", "mi": "Maori", "arp": "Arapaho",
    "brx": "Bodo", "ko": "Korean", "sa": "Sanskrit", "ale": "Aleut", "yi": "Yiddish",
    "lt": "Lithuanian", "kha": "Khasi", "ia": "Interlingua", "kld": "Gamilaraay",
    "nap": "Neapolitan", "br": "Breton", "iu": "Inuktitut", "bgs": "Tagabawa", "csb": "Kashubian",
    "rmq": "Caló", "oji": "Ojibwa", "ar": "Arabic", "et": "Estonian", "fa": "Persian",
    "sco": "Scots", "bo": "Tibetan", "hai": "Haida"
}

# Shared shelf names, followed by corresponding publisher tags and subject headings.
TAGS = {
    "Classics": ["Classics of Literature", "Best Books Ever Listings", "Harvard Classics",
                 "Classics (Greek & Latin Antiquity)", "Classical literature"],
    "Fiction": ["Novels", "General Fiction", "Literary Fiction", "Westerns"],
    "History": ["Ancient", "War & Military", "Medieval", "Early Modern", "Antiquity"],
    "Science Fiction": ["Science fiction", "Science Fiction by Women", "Precursors of Science Fiction"],
    "Fantasy": ["Fantastic Fiction", "Fantasy Fiction", "Fantasy fiction", "Fantasy literature"],
    "Mystery": ["Crime, Thrillers and Mystery", "Detective Fiction", "Crime Fiction",
                "Crime & Mystery Fiction", "Suspense", "Detective and mystery stories"],
    "Romance": ["Love stories"],
    "Horror": ["Horror & Supernatural Fiction", "Gothic Fiction", "Ghost stories", "Horror tales"],
    "Adventure": ["Action & Adventure", "Action & Adventure Fiction", "Adventure stories"],
    "Historical Fiction": ["Historical Novels"],
    "Poetry": ["Sonnets", "Elegies & Odes", "Multi-version (Weekly and Fortnightly poetry)"],
    "Drama": ["Plays/Films/Dramas", "Plays", "Tragedy"],
    "Short Stories": ["Short stories"],
    "Children's Literature": ["Children & Young Adult Reading", "Children's Fiction",
                               "Children's stories", "Children's Non-fiction"],
    "Philosophy": ["Philosophy & Ethics", "Ethics"],
    "Psychology": ["Psychiatry/Psychology"],
    "Science": ["Physics & Mechanics", "Chemistry", "Earth Sciences", "Life Sciences", "Astronomy"],
    "Mathematics": ["Geometry", "Algebra"],
    "Nature": ["Animals & Nature", "Animals", "Nature/Gardening/Animals", "Environmental Issues"],
    "Medicine": ["Health & Medicine", "Medical", "Health & Fitness"],
    "Technology": ["Engineering & Technology", "Technology & Engineering"],
    "Business": ["Business & Economics", "Commerce"],
    "Economics": ["Economics", "Finance"],
    "Politics": ["Political Science", "Political science"],
    "Law": ["Law & Criminology", "True Crime"],
    "Sociology": ["Social Science (Culture & Anthropology)", "Archaeology & Anthropology"],
    "Religion": ["Religion/Spirituality", "Bibles", "Christianity", "Other religions"],
    "Biography": ["Biographies", "Biography & Autobiography", "Memoirs"],
    "Travel": ["Travel Writing", "Travel & Geography", "Exploration"],
    "Essays": ["Essays, Letters & Speeches", "Essays & Short Works"],
    "Mythology": ["Mythology, Legends & Folklore", "Legends & Fairy Tales", "Myths"],
    "Art": ["Architecture", "Arts", "Design & Architecture", "Performing Arts"],
    "Music": [], "Language": ["Writing & Linguistics", "Language learning", "Language & Communication"],
    "Education": ["Teaching & Education"], "Agriculture": ["Gardening"],
    "Cooking": ["Cooking & Drinking"], "Humor": ["Comedy", "Humour", "Humorous Fiction", "Satire"],
    "Reference": ["Encyclopedias/Dictionaries/Reference"], "Self-Help": ["How To ..."],
}
CATEGORY = {tag.casefold(): key for key, tags in TAGS.items() for tag in [key, *tags]}


def categories(tags, subjects):
    found = []
    for tag in tags + subjects:
        tag = tag.removeprefix("Category: ")
        category = CATEGORY.get(tag.casefold())
        if tag.startswith("History - "):
            category = "History"
        elif tag.startswith("Science - "):
            category = "Science"
        elif tag.startswith("Christianity - "):
            category = "Religion"
        if category and category not in found:
            found.append(category)
    if "Category: Science-Fiction & Fantasy" in tags and not {"Fantasy", "Science Fiction"}.intersection(found):
        found.append("Science Fiction")
    return found


@lru_cache(maxsize=65536)
def contributor(value):
    name, _, role = value.partition(" [")
    name = re.sub(r", (?:active |ca\. |approximately |[?\d-]).*$", "", name)
    name = re.sub(r" \([^)]*\)", "", name)
    if ", " in name and name != "Marcus Aurelius, Emperor of Rome":
        parts = name.split(", ")
        name = f"{parts[1]} {parts[0]}"
    return role.rstrip("]") or "Author", name.split(", Emperor of Rome")[0]


def credits(raw):
    result = {}
    for item in raw.split("; "):
        if item:
            role, name = contributor(item)
            result.setdefault(role, []).append(name)
    return {role: ", ".join(names) for role, names in result.items()}


def normalize(value):
    return ''.join(c for c in unicodedata.normalize("NFKD", value.casefold()) if c.isalnum())


VARIANT = re.compile(
    r"(?:\s*\((?:version\b|dramatic reading|abridged|unabridged|edition \d{4}|\d{4})[^()]*\)|, version \d+)$", re.I
)
ARTICLE = re.compile(r"^(?:the|an|a)\s+", re.I)

# Alternative spellings and dates shouldn't split the same creator. Only fold
# verified aliases, never infer identity from surname or initial alone.
NAMES = {
    "Sir Arthur Conan Doyle": "Arthur Conan Doyle", "Sun Tzu 孙武": "Sunzi",
    "Friedrich Nietzsche": "Friedrich Wilhelm Nietzsche",
    "Lucy Maud Montgomery": "L. M. Montgomery", "Count Leo Tolstoy": "Leo Tolstoy",
    "Miguel de Cervantes": "Miguel de Cervantes Saavedra",
    "Friedrich Engels, Karl Marx": "Karl Marx, Friedrich Engels",
    "Samuel Butler, Homer": "Homer", "Willa Sibert Cather": "Willa Cather",
}

# Explicit title equivalences for translations, subtitles and volume sets.
# Store the original labels and credits on individual source records.
ALIASES = {
    "Franklin D. Roosevelt": {
        "State of the Union Addresses": ["State of the Union Addresses by United States Presidents"],
    },
    "Jane Austen": {
        "Pride and Prejudice": ["Orgullo y prejuicio (Vol 1)", "Orgullo y prejuicio (Vol 2)",
                                "Ylpeys ja ennakkoluulo"],
        "Sense and Sensibility": ["Gevoel en verstand"],
    },
    "Herman Melville": {"Moby-Dick": ["Moby Dick or the Whale"]},
    "Mary Wollstonecraft Shelley": {
        "Frankenstein": ["Frankenstein or The Modern Prometheus", "Frankenstein oder der moderne Prometheus",
                         "Frankenstein El Moderno Prometeo"]},
    "Charlotte Brontë": {"Jane Eyre": ["Jane Eyre An Autobiography", "Jane Eyre die Waise von Lowood"]},
    "Oscar Wilde": {
        "Picture of Dorian Gray": ["Bildnis des Dorian Gray", "Portrait de Dorian Gray"],
        "Importance of Being Earnest": ["Importance of Being Earnest A Trivial Comedy for Serious People"],
    },
    "Charles Dickens": {"Christmas Carol": ["Christmas Carol in Prose Being a Ghost Story of Christmas"]},
    "Mark Twain": {"Adventures of Tom Sawyer": ["Adventures of Tom Sawyer Complete",
                                         "Abenteuer Tom Sawyers", "Tom Sawyer De Lotgevallen van",
                                         "Aventuras de Masín (Tom) Sawyer"],
                   "Adventures of Huckleberry Finn": ["Adventures of Huckleberry Finn Complete"]},
    "Lewis Carroll": {"Alice's Adventures in Wonderland": ["Alice's Adventures in Wonderland HTML Edition",
                                                          "Alicia en el País de las Maravillas (abreviado)"]},
    "L. M. Montgomery": {"Blue Castle": ["Blue Castle a novel"]},
    "Jane Addams": {"Twenty Years at Hull House": ["Twenty Years at Hull House with Autobiographical Notes"]},
    "Louisa May Alcott": {"Little Women": ["Little Women Or Meg Jo Beth and Amy"]},
    "J. M. Barrie": {"Peter Pan": ["Peter and Wendy"]},
    "H. G. Wells": {"Invisible Man": ["Invisible Man A Grotesque Romance"]},
    "Jules Verne": {"Journey to the Centre of the Earth": ["Journey to the Interior of the Earth",
                                                         "Journey into the Interior of the Earth"]},
    "Jonathan Swift": {"Gulliver's Travels": ["Gulliver's Travels into Several Remote Nations of the World",
                                             "Gullivers Reisen", "Gulliver’s Reizen", "Gullivers Rejser"]},
    "Karl Marx, Friedrich Engels": {"Communist Manifesto": ["Manifesto of the Communist Party"]},
    "Friedrich Wilhelm Nietzsche": {"Beyond Good and Evil": ["Beyond Good and Evil Prelude to a Philosophy of the Future"]},
    "Daniel Defoe": {"Robinson Crusoe": ["Life and Adventures of Robinson Crusoe",
                                       "Aventuras de Robinson Crusoe", "Leben und Abenteuer des Robinson Crusoe"]},
    "Thomas Hardy": {"Tess of the d'Urbervilles": ["Tess of the d'Urbervilles A Pure Woman"]},
    "Frederick Douglass": {"Narrative of the Life of Frederick Douglass": [
        "Narrative of the Life of Frederick Douglass an American Slave"]},
    "Mary Wollstonecraft": {"Vindication of the Rights of Woman": [
        "Vindication of the Rights of Woman With Strictures on Political and Moral Subjects"]},
    "Homer": {"Odyssey": ["Odyssey of Homer", "Odysseys of Homer",
                          "Odyssey Rendered into English prose for the use of those who cannot read the original"]},
    "Alexandre Dumas": {"Three Musketeers": ["d'Artagnan Romances Vol 1 The Three Musketeers"]},
    "Marcus Aurelius": {"Meditations": ["Meditations of the Emperor Marcus Aurelius Antoninus"]},
    "Sunzi": {"Art of War": ["孫子兵法 The Art of War"]},
    "Adam Smith": {"Wealth of Nations": ["Inquiry into the Nature and Causes of the Wealth of Nations"]},
    "Henry David Thoreau": {"Walden": ["Walden and On The Duty Of Civil Disobedience",
                                      "Walden oder Leben in den Wäldern"]},
}

# Override particularly verbose publication titles for matching, not display.
EDITION_TITLES = {
    1004: "Divine Comedy", 146: "Little Princess", 37332: "Little Princess", 1228: "Origin of Species by Means of Natural Selection",
    2009: "Origin of Species by Means of Natural Selection", 23042: "Tempest", 2397: "Story of My Life",
}

# Reviewed Gutenberg translations, alternate titles and individual parts.
# Resolve the selected IDs to a matching title while retaining the source
# creator check in group_key. Shared Wikipedia links alone can refer to a
# collection, sequel or adaptation and never establish an automatic match.
REVIEWED = {
    "Fireside Chats": [5767],
    "Republic": [55201],
    "Frankenstein": [62404, 62405, 62406],
    "Oliver Twist": [37093, 46675, 47529, 47530, 47531, 61994, 62201],
    "David Copperfield": [17868, 17869, 18186, 18201, 43111, 47933],
    "Christmas Carol": [28560],
    "Tale of Two Cities": [66149],
    "Picture of Dorian Gray": [10512, 14192, 44238, 47574],
    "Meditations": [6920, 15877, 55317],
    "Art of War": [12407, 23864, 66706],
    "Adventures of Tom Sawyer": [*range(7193, 7201), 18381, 30165, 30890, 45333, 64417],
    "Adventures of Huckleberry Finn": [*range(7100, 7108), 32325, 47095, 66159],
    "Connecticut Yankee in King Arthur's Court": [*range(7242, 7251)],
    "Doll's House": [2542, 17674],
    "Little Princess": [61656],
    "Secret Garden": [64399],
    "Princess of Mars": [64650],
    "Alice's Adventures in Wonderland": [19778, 28885],
    "Anna Karenina": [17552, 44956, 44957],
    "War and Peace": [17949, 17950, 17951],
    "Around the World in Eighty Days": [2154, 32972, 46393],
    "Beyond Good and Evil": [7204],
    "Thus Spake Zarathustra A Book for All and None": [7205, 66444],
    "Crime and Punishment": [45263],
    "Brothers Karamazov": [71662, 71690],
    "Les Misérables": [*range(48731, 48736)],
    "Iliad": [14285, 16452, 51355, 52692],
    "Odyssey": [14286, 52693, 54200],
    "Macbeth": [1129, 47913],
    "Romeo and Juliet": [6996, 7232, 18143, 49880],
    "Robinson Crusoe": [11239, 11511, 11866, 38705, 38706, 41427],
    "Tess of the d'Urbervilles": [45509],
    "Adventures of Sherlock Holmes": [48320],
    "Hound of the Baskervilles": [34079],
    "Sign of the Four": [52099],
    "Lost World": [51818],
    "Count of Monte Cristo": [45448],
    "Three Musketeers": [40169],
    "Phantom of the Opera": [62215],
    "Story of My Life": [62735],
    "Time Machine": [66999],
    "Woman in White": [55416],
    "Treasure Island": [76225],
}
EDITION_TITLES.update({number: title for title, ids in REVIEWED.items() for number in ids})

PARTS = {
    "Leo Tolstoy": ["War and Peace", "Anna Karenina"],
    "Charles Dickens": ["Oliver Twist"],
    "Adam Smith": ["Wealth of Nations"],
    "Victor Hugo": ["Les Misérables", "Misérables"],
}

ALTERNATES = {(normalize(author), normalize(variant)): normalize(primary)
              for author, works in ALIASES.items() for primary, variants in works.items()
              for variant in variants}


def group_key(title, author, fallback):
    author = NAMES.get(author, author)
    if author.casefold() in {"", "anonymous", "various", "unknown"}:
        return fallback
    title = ARTICLE.sub("", VARIANT.sub("", title))
    for primary in PARTS.get(author, ()):
        if re.match(primary + r"[ ,\-]+(band|book|tome|tomo|vol\.?|volume)\s+\w+", title, re.I):
            title = "Les Misérables" if primary == "Misérables" else primary
    if author == "Alexandre Dumas, Auguste Maquet" and title.lower() in ("three musketeers", "count of monte cristo"):
        author = "Alexandre Dumas"
    writer, key = normalize(author), normalize(title)
    if not writer or not key:
        return fallback
    return writer, ALTERNATES.get((writer, key), key)


def rows(source):
    slugs = set()
    with gzip.open(DATA / f"{source}.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if source == "librivox":
                slugs.add(row[0])
            yield row
    # Preserve the original order, IDs and richer narrator credits.
    if source == "librivox":
        for row in json.loads((DATA / "lv-index.json").read_text(encoding="utf-8"))["extra"]:
            if row[0] not in slugs:
                yield row


def works():
    catalog = {}

    def get(key, title, author, langs, tags, subjects, match_title=None):
        identity = group_key(match_title or title, author, key)
        work = catalog.get(identity)
        if not work:
            work = catalog[identity] = dict(
                id=key, title=VARIANT.sub("", title) or title, author=author or "Unknown",
                description="", subjects=[], languages=[], categories=[], editions=[], recordings=[]
            )
        for field, items in (("languages", langs), ("categories", categories(tags, subjects)),
                             ("subjects", subjects)):
            for item in items:
                if item and item not in work[field]:
                    work[field].append(item)
        return work

    for number, title, people, lang, tags, subjects, issued in rows("gutenberg"):
        roles = credits(people)
        title = title.replace(" : $b ", ": ").replace("$b ", "").strip()
        langs = [LANGUAGES.get(code, code) for code in lang.split("; ")]
        work = get(f"pg{number}", title, roles.get("Author", ""), langs,
                   tags.split("; "), subjects.split("; "), EDITION_TITLES.get(number))
        labels = [f"eBook #{number}"]
        for role in ("Editor", "Illustrator"):
            if role in roles:
                labels.append(f"{role} · {roles[role]}")
        if work["title"] != title:
            labels.insert(0, title)
        work["editions"].append(dict(source="Project Gutenberg", language=", ".join(langs),
                                     url=f"https://www.gutenberg.org/ebooks/{number}",
                                     label=" · ".join(labels), issued=issued,
                                     translator=roles.get("Translator", ""), editor=roles.get("Editor", "")))

    for slug, title, writers, lang, tags, seconds, sections, narrators, reader_count in rows("librivox"):
        author = ", ".join(re.sub(r" \([^)]*\)$", "", a.strip()) for a in writers)
        work = get("lv" + slug, title.strip(), author, [lang], tags, tags)
        work["recordings"].append(dict(source="LibriVox", url=f"https://librivox.org/{quote(slug, safe='%')}/",
                                       label=title, narrators=narrators, seconds=seconds, sections=sections,
                                       reader_count=reader_count, language=lang, translator=""))

    for work in catalog.values():
        if not work["categories"]:
            work["categories"] = ["Other"]
        yield work
