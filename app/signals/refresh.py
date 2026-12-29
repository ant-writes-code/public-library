"""Optionally enrich up to 50 Gutenberg IDs via Wikipedia, Wikidata and Open Library."""
import argparse
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "online.json"
TTL = 30 * 86400
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
OPENLIBRARY = "https://openlibrary.org/search.json"


class Fetch:
    """Polite interactive lookups. A failing host is skipped for the rest of this run."""

    def __init__(self, contact):
        self.agent = f"LibraryDiscovery/1.0 ({contact})"
        self.last = {}
        self.blocked = set()
        self.errors = 0

    def __call__(self, url, **params):
        host = urlsplit(url).hostname
        if host in self.blocked:
            self.errors += 1
            return {}
        if host in self.last:
            time.sleep(max(0, 1.1 - (time.monotonic() - self.last[host])))
        self.last[host] = time.monotonic()
        req = Request(url + "?" + urlencode(params), headers={"User-Agent": self.agent})
        try:
            with urlopen(req, timeout=15) as response:
                data = json.load(response)
            if not isinstance(data, dict) or "error" in data:
                raise ValueError("API returned an error")
            return data
        except (ValueError, OSError) as err:
            print(f"{host}: {err}", file=sys.stderr)
            self.errors += 1
            if not isinstance(err, HTTPError) or err.code != 404:
                self.blocked.add(host)
            return {}


def wikipedia(fetch, source):
    """Resolve only an explicit English article link. Keep revision attribution."""
    link = source.get("wikipedia", "")
    if not link.startswith("https://en.wikipedia.org/wiki/"):
        return {}
    title = unquote(urlsplit(link).path.removeprefix("/wiki/"))
    data = fetch(WIKIPEDIA, action="query", format="json", formatversion=2, redirects=1,
                 titles=title, prop="extracts|pageprops|info", exintro=1, explaintext=1)
    pages = data.get("query", {}).get("pages", [])
    if len(pages) != 1:
        return {}
    page = pages[0]
    props = page.get("pageprops", {})
    if page.get("ns") != 0 or "missing" in page or "disambiguation" in props:
        return {}
    qid = props.get("wikibase_item", "")
    if not re.fullmatch(r"Q[1-9][0-9]*", qid):
        return {}
    if source.get("wikidata") and not source["wikidata"].endswith("/" + qid):
        return {}
    info = {"wikipedia": link, "wikidata": f"https://www.wikidata.org/wiki/{qid}"}
    paragraph = (page.get("extract") or "").strip().split("\n")[0]
    if paragraph and isinstance(page.get("lastrevid"), int):
        info["summary"] = paragraph
        info["revision"] = f"https://en.wikipedia.org/w/index.php?oldid={page['lastrevid']}"
    return info


def work_id(fetch, url):
    if not url:
        return None
    qid = url.rsplit("/", 1)[-1]
    data = fetch(WIKIDATA, action="wbgetentities", ids=qid, props="claims", format="json")
    claims = data.get("entities", {}).get(qid, {}).get("claims", {})
    candidates = set()
    for claim in claims.get("P648", []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value", "")
        if claim.get("rank") != "deprecated" and re.fullmatch(r"OL[0-9]+W", value):
            candidates.add(value)
    return candidates.pop() if len(candidates) == 1 else None


def openlibrary(fetch, pg, olid):
    query = f"key:/works/{olid}" if olid else f"id_project_gutenberg:{pg}"
    data = fetch(OPENLIBRARY, q=query, limit=2,
                 fields="key,id_project_gutenberg,first_publish_year,ratings_average,ratings_count")
    docs = data.get("docs", [])
    if len(docs) != 1:
        return {}
    doc = docs[0]
    key = doc.get("key", "")
    if not re.fullmatch(r"/works/OL[0-9]+W", key):
        return {}
    if olid and key != f"/works/{olid}":
        return {}
    if not olid and pg not in {str(n) for n in doc.get("id_project_gutenberg", [])}:
        return {}
    info = {"openlibrary": "https://openlibrary.org" + key}
    year = doc.get("first_publish_year")
    if isinstance(year, int) and 0 < year <= time.gmtime().tm_year:
        info["year"] = year
    score, count = doc.get("ratings_average"), doc.get("ratings_count")
    if isinstance(score, (float, int)) and 1 <= score <= 5 and isinstance(count, int) and count > 0:
        info.update(rating=round(score, 2), ratingsCount=count)
    return info


def enrich(fetch, pg, source):
    info = wikipedia(fetch, source)
    olid = work_id(fetch, info.get("wikidata", source.get("wikidata")))
    known = source.get("openlibrary", "").rsplit("/", 1)[-1]
    if not (known and olid and known != olid):
        info.update(openlibrary(fetch, pg, known or olid))
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contact", required=True, help="email or project URL for the API user agent")
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--ids", nargs="+", metavar="PG_ID")
    selection.add_argument("--top", type=int, metavar="N")
    parser.add_argument("--force", action="store_true", help="refresh even if cached within 30 days")
    args = parser.parse_args()
    if not re.fullmatch(r"[!-~]+", args.contact):
        parser.error("Use a contact address without spaces")
    base = json.loads((ROOT / "books.json").read_text(encoding="utf-8"))
    ids = args.ids or sorted(base, key=lambda key: -base[key]["downloads"])[:args.top]
    if not 1 <= len(ids) <= 50 or not all(pg in base for pg in ids):
        parser.error("Select 1–50 Gutenberg IDs from the included ranking snapshot")
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    fetch = Fetch(args.contact)
    changed = 0
    for pg in dict.fromkeys(ids):
        previous = cache.get(pg, {})
        if not args.force and time.time() - previous.get("fetched", 0) < TTL:
            continue
        before = fetch.errors
        info = enrich(fetch, pg, base[pg])
        if fetch.errors != before:
            continue  # never replace an earlier response with partial outage data
        cache[pg] = {**info, "fetched": int(time.time())}
        changed += 1
    if changed:
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cache, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(CACHE)
    print(f"Updated {changed} records. {fetch.errors} lookups failed or skipped due to errors.")
    return int(fetch.errors > 0)


if __name__ == "__main__":
    sys.exit(main())
