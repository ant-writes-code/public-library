"""Single-user discovery server. Only catalog reads and built UI files are exposed."""

import argparse
from difflib import get_close_matches
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import sqlite3
from urllib.parse import urlsplit, parse_qsl, unquote

import discovery
from indexer import DB, ROOT, json_file, prepare

CARD = """w.id,w.title,w.author,w.year,w.downloads,w.ebook,w.audio,w.cover,w.kind,
    CASE WHEN w.artwork THEN json_extract(w.details,'$.art') END AS art,
    CASE WHEN w.data_start IS NOT NULL THEN json_extract(w.details,'$.dataset') END AS dataset,
    CASE WHEN w.kind IS NOT NULL THEN json_extract(w.details,'$.videos[0].source') END AS provider,
    CASE WHEN w.kind IS NOT NULL THEN json_array_length(w.details,'$.videos') END AS videoCount,
    CASE WHEN w.kind IS NOT NULL THEN json_extract(w.details,'$.videos[0].seconds') END AS seconds"""
FEATURED = "w.priority IS NULL, w.priority, w.title"
POPULAR = "w.downloads DESC, w.audio DESC, w.title"
DIST = ROOT / "dist"
REPO = ROOT.parent
DOCS = REPO / "docs"


def source_notices():
    """Keep the same credits in the offline document and on the local server."""
    files = (
        REPO / "LICENSE", DOCS / "LICENSE-CONTENT.md", DOCS / "ATTRIBUTION.md",
        DOCS / "PRIVACY.md", DOCS / "THIRD_PARTY_NOTICES.txt", DOCS / "atlas.md",
        ROOT / "data/SOURCES.md", ROOT / "enrich/SOURCES.md", ROOT / "signals/README.md",
        *sorted((ROOT / "datasets").glob("*.md")),
        *sorted((ROOT / "museums").rglob("*.md")),
        *sorted((ROOT / "video").glob("*.md")),
    )
    return "\n\n".join(path.read_text(encoding="utf-8") for path in files)


def connect():
    db = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def card(row):
    result = dict(row)
    result["cover"] = bool(result.get("cover"))
    if result.get("art"):
        result["art"] = json.loads(result["art"])
    if result.get("dataset"):
        result["dataset"] = json.loads(result["dataset"])
    return result


def collections(db):
    """Resolve editorial picks once by work, independent of edition or format."""
    groups = [group for path in sorted((ROOT / "enrich/collections").glob("*.json"))
              for group in json_file(path)]
    slugs = {g["slug"] for g in groups}
    if not groups or len(slugs) != len(groups):
        raise ValueError("Missing collections or duplicate collection slug")
    ids = {group["hero"] for group in groups}
    for group in groups:
        ids.update(item["id"] for chapter in group["chapters"] for item in chapter["items"])
    rows = db.execute(f"SELECT {CARD} FROM works w WHERE w.id IN (SELECT value FROM json_each(?))",
                      (json.dumps(sorted(ids)),))
    works = {row["id"]: card(row) for row in rows}

    # Fail the release build with actionable IDs if a snapshot loses a pick.
    for group in groups:
        slug = group["slug"]
        items = [i for c in group["chapters"] for i in c["items"]]
        picks = [item["id"] for item in items]
        missing = set(picks + [group["hero"]]) - works.keys()
        links = set(group["next"]) - (slugs - {slug})
        if missing or links:
            raise ValueError(f"{slug}: missing works {missing}, broken links {links}")
        if len(picks) != len(set(picks)) or group["pick"] not in picks:
            raise ValueError(f"{slug}: duplicate works or invalid recommendation {group['pick']}")
        hero = works[group["hero"]]
        if not hero["cover"]:
            raise ValueError(f"{slug}: missing local illustration {hero['id']}")
        group["hero"] = {k: hero[k] for k in ("id", "title", "author", "year")}
        group["books"] = [works[wid] for wid in picks]
    return groups


def info(db):
    meta = json.loads(
        db.execute("SELECT value FROM meta WHERE name='info'").fetchone()[0]
    )
    meta["collections"] = collections(db)
    return meta


def details(db, wid):
    row = db.execute(
        f"SELECT {CARD},details FROM works w WHERE id=?", (wid,)
    ).fetchone()
    if row is None:
        return None
    result = card(row)
    result.update(json.loads(result.pop("details")))
    result["_topics"] = [list(r) for r in db.execute(
        "SELECT topic,score,reason FROM topic_hits WHERE work=(SELECT rowid FROM works WHERE id=?) ORDER BY topic",
        (wid,))]
    return result


def suggestion(db, words):
    """Try one spelling change against local index terms, verifying the whole query."""
    if len(words) > 6:
        return
    for n, token in enumerate(words):
        word = token.lower()
        if not 4 <= len(word) <= 36 or not word.isascii():
            continue
        prefix = word[:2]
        candidates = db.execute(
            "SELECT term FROM terms WHERE term>=? AND term<? AND length(term) BETWEEN ? AND ? "
            "ORDER BY doc DESC LIMIT 1500",
            (prefix, prefix + "{", len(word) - 2, len(word) + 2),
        )
        for replacement in get_close_matches(
            word, [r[0] for r in candidates], n=4, cutoff=0.75
        ):
            if replacement == word:
                continue
            amended = [*words[:n], replacement, *words[n + 1 :]]
            match = " ".join(f'"{w}"*' for w in amended)
            if db.execute(
                "SELECT 1 FROM search WHERE search MATCH ? LIMIT 1", (match,)
            ).fetchone():
                return " ".join(amended)


def video_preview(db, books, query):
    """Choose up to one featured match per video type, then fill by relevance."""
    topic = query.lower().removeprefix("the ")
    featured = {}
    for wid, priority, subjects in db.execute(
        "SELECT id,priority,json_extract(details,'$.subjects') FROM works "
        "WHERE priority IS NOT NULL AND id IN (SELECT value FROM json_each(?))",
        (json.dumps([b["id"] for b in books]),),
    ):
        if any(s.lower().removeprefix("the ") == topic for s in json.loads(subjects)):
            featured[wid] = priority
    picks = {}
    for book in sorted(books, key=lambda b: featured.get(b["id"], 100)):
        if book["id"] in featured:
            picks.setdefault(book["kind"], book)
    return [*picks.values(), *(b for b in books if b not in picks.values())][:4]


def find(db, params):
    if params.get("split") and params.get("format") == "dataset" and not params.get("preview"):
        charts = find(db, {**params, "offset": 0, "preview": "1"})
        links = find(db, {**params, "offset": 0, "preview": "links"})
        return {**charts, "chartTotal": charts["total"], "total": charts["total"] + links["total"],
                "books": charts["books"] + links["books"]}
    limit = min(100, max(1, int(params.get("limit", 24))))
    offset = max(0, min(10_000_000, int(params.get("offset", 0))))
    source = "works w"
    clauses, args = [], []
    order = FEATURED if params.get("format") in ("video", "dataset", "art") else POPULAR
    q = params.get("q", "").strip()[:200]
    words = re.findall(r"[^\W_]+", q)[:12]
    if q and not words:
        return dict(total=0, books=[])
    topic, residual = discovery.dictionary().resolve(q) if q and not params.get("keywords") else (None, [])
    metadata = {}
    columns = CARD
    if topic is not None:
        t = discovery.dictionary().topics[topic]
        metadata = {"topic": {k: v for k, v in t.items() if k not in ("phrases", "exclude")}}
        metadata["topic"]["related"] = json.loads(db.execute(
            "SELECT links FROM navigation WHERE topic=?", (topic,)).fetchone()[0])
        source = "topic_hits h JOIN works w ON w.rowid=h.work"
        columns += ",h.reason AS connection"
        clauses.append("h.topic=?")
        args.append(topic)
        order = "h.score DESC, " + POPULAR
        if params.get("format") == "video":
            order = "(w.title=? COLLATE NOCASE) DESC, " + order
        words = residual
        if words:
            source += " JOIN search ON search.rowid=w.rowid"
            if "history" in words and t["kind"] == "Place":
                clauses.append("w.data_start IS NULL")
            clauses.append("search MATCH ?")
            args.append(" ".join(f'"{word}"*' for word in words))
    elif words:
        source = "search JOIN works w ON w.rowid=search.rowid"
        clauses.append("search MATCH ?")
        args.append(" ".join(f'"{word}"*' for word in words))
        # Keep prefix recall, but rank complete phrases and matching attributions
        # ahead of word fragments scattered across unrelated fields.
        order = (
            """(w.title=? COLLATE NOCASE) DESC, (w.author=? COLLATE NOCASE) DESC,
               (instr(' '||lower(w.title)||' ',?)>0 OR instr(' '||lower(w.author)||' ',?)>0) DESC,
               bm25(search,10,7,2,5,2,1) * (1.0+min(coalesce(w.downloads,0),50000)/20000.0), """
            + POPULAR
        )
    if "ids" in params:
        ids = json.loads(params["ids"])
        if (
            not isinstance(ids, list)
            or len(ids) > 10000
            or not all(isinstance(i, str) for i in ids)
        ):
            raise ValueError()
        clauses.append("w.id IN (SELECT value FROM json_each(?))")
        args.append(params["ids"])
    if params.get("picks"):
        clauses.append("w.pick IS NOT NULL")
        order = "w.pick"
    if params.get("area"):
        clauses.append("w.rowid IN (SELECT work FROM area_hits WHERE area=?)")
        args.append(params["area"])
    if params.get("category"):
        clauses.append("w.id IN (SELECT work FROM categories WHERE name=?)")
        args.append(params["category"])
    if params.get("format") == "video":
        clauses.append("w.kind IS NOT NULL")
    if params.get("format") == "books":
        clauses.append("w.kind IS NULL AND w.data_start IS NULL AND NOT w.artwork")
    if params.get("format") == "art" or any(params.get(k) for k in
            ("artist", "country", "medium", "movement", "rights", "period", "illustrated")):
        clauses.append("w.artwork")
    if params.get("artist"):
        clauses.append("w.author=? COLLATE BINARY")
        args.append(params["artist"])
    for field in ("medium", "country"):
        if params.get(field):
            clauses.append(f"json_extract(w.details,'$.art.{field}')=?")
            args.append(params[field])
    if params.get("movement"):
        clauses.append("EXISTS (SELECT 1 FROM json_each(w.details,'$.art.movements') WHERE value=?)")
        args.append(params["movement"])
    if params.get("rights") == "public":
        clauses.append("json_extract(w.details,'$.art.publicDomain')=1")
    if params.get("illustrated"):
        clauses.append("w.cover IS NOT NULL")
    if params.get("period"):
        period = re.fullmatch(r"(-?[0-9]{1,4})-([0-9]{1,4})", params["period"])
        if not period:
            return dict(total=0, books=[])
        clauses.append("w.year BETWEEN ? AND ?")
        args.extend(map(int, period.groups()))
    if params.get("format") == "dataset" or any(params.get(k) for k in ("place", "frequency", "preview", "year")):
        clauses.append("w.data_start IS NOT NULL")
    if params.get("place"):
        clauses.append("EXISTS (SELECT 1 FROM json_each(w.details,'$.dataset.places') WHERE value=?)")
        args.append(params["place"])
    if params.get("frequency"):
        clauses.append("json_extract(w.details,'$.dataset.frequency')=?")
        args.append(params["frequency"])
    if params.get("preview") == "links":
        clauses.append("json_type(w.details,'$.dataset.chart') IS NULL")
    elif params.get("preview"):
        clauses.append("json_type(w.details,'$.dataset.chart')='object'")
    if params.get("year"):
        clauses.append("""? BETWEEN w.data_start AND w.data_end AND (
          json_type(w.details,'$.dataset.observationYears') IS NULL OR
          ? IN (SELECT value FROM json_each(w.details,'$.dataset.observationYears')))""")
        args.extend([int(params["year"])] * 2)
    if params.get("kind"):
        clauses.append("w.kind=?")
        args.append(params["kind"])
    if params.get("format") == "ebook":
        clauses.append("w.ebook>0")
    if params.get("format") == "audio":
        clauses.append("w.audio>0")
    if params.get("format") == "both":
        clauses.append("w.ebook>0 AND w.audio>0")
    filters = []
    for key in ("source", "language", "voice"):
        if params.get(key):
            filters.append(f"v.{key}=?")
            args.append(params[key])
    if filters:
        if params.get("format") == "audio":
            filters.append("v.source='LibriVox'")
        if params.get("format") == "ebook":
            filters.append("v.source!='LibriVox'")
        clauses.append(
            "w.id IN (SELECT v.work FROM versions v WHERE "
            + " AND ".join(filters)
            + ")"
        )
    if params.get("skipPicks"):
        clauses.append("w.pick IS NULL")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = db.execute(f"SELECT count(*) FROM {source}" + where, args).fetchone()[0]
    if not total and words and topic is None and len(clauses) == 1:
        return dict(total=0, books=[], suggestion=suggestion(db, words))
    order = {
        "popular": POPULAR,
        "featured": FEATURED,
        "newest": "coalesce(w.data_end,w.year) DESC, w.title",
        "oldest": "coalesce(w.data_start,w.year) IS NULL, coalesce(w.data_start,w.year), w.title",
        "title": "w.title",
        "author": "w.author,w.title",
        "audio": "w.audio DESC," + POPULAR,
        "editions": "w.ebook DESC," + POPULAR,
        "random": "random()",
    }.get(params.get("sort"), order)
    if "h.score" in order and "w.title=?" in order:
        args.append(q)
    if "bm25(" in order:
        phrase = " " + q.lower() + " "
        args.extend([q, q, phrase, phrase])
    rows = db.execute(
        f"SELECT {columns} FROM {source}{where} ORDER BY {order}, w.rowid LIMIT ? OFFSET ?",
        (*args, limit, offset),
    )
    result = dict(total=total, books=[card(row) for row in rows], **metadata)
    if total and (q or params.get("category") or params.get("area")) and params.get("group") and not params.get("format"):
        videos = find(db, {**params, "format": "video", "offset": 0, "limit": 24})
        datasets = find(db, {**params, "format": "dataset", "offset": 0, "limit": 3, "split": "1"})
        artworks = find(db, {**params, "format": "art", "offset": 0, "limit": 4})
        if any(0 < group["total"] < total for group in (videos, datasets, artworks)):
            videos["books"] = (videos["books"][:4] if topic is not None else
                               video_preview(db, videos["books"], q))
            books = find(db, {**params, "format": "books", "offset": 0, "limit": 6})
            result["groups"] = {name: group for name, group in
                                (("video", videos), ("books", books), ("dataset", datasets),
                                 ("art", artworks)) if group["total"]}
    return result


class LibraryServer(ThreadingHTTPServer):
    """Serve a fixed snapshot of the UI. Request paths are only lookup keys."""

    def __init__(self, address, dist=DIST):
        types = {
            ".html": "text/html", ".css": "text/css", ".js": "text/javascript",
            ".woff2": "font/woff2", ".webp": "image/webp", ".svg": "image/svg+xml",
            ".jpg": "image/jpeg", ".txt": "text/plain", ".zip": "application/zip",
        }
        self.assets = {}
        for file in dist.rglob("*"):
            if file.is_symlink() or not file.is_file():
                continue
            name = "/" + file.relative_to(dist).as_posix()
            mime = types.get(file.suffix.lower(), "application/octet-stream")
            self.assets[name] = (file.read_bytes(), mime)
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        # Search terms and saved-book IDs are personal, even in a local terminal.
        pass

    def handle(self):
        # A new keystroke cancels the previous search in the browser.
        with contextlib.suppress(BrokenPipeError, ConnectionResetError):
            super().handle()

    def send(self, body, mime="application/json", cache="no-cache"):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        path = unquote(url.path)
        if not path.startswith("/api/"):
            asset = self.server.assets.get("/index.html" if path == "/" else path)
            if asset is None:
                return self.send_error(404)
            return self.send(*asset)
        if path == "/api/notices":
            return self.send(source_notices().encode("utf-8"), "text/plain; charset=utf-8")
        params = dict(parse_qsl(url.query))
        with contextlib.closing(connect()) as db:
            if path == "/api/info":
                result = info(db)
            elif path == "/api/book":
                result = details(db, params.get("id", ""))
            elif path == "/api/books":
                try:
                    result = find(db, params)
                except ValueError:
                    return self.send_error(400)
            elif path == "/api/cover":
                row = db.execute(
                    "SELECT cover FROM works WHERE id=?", (params.get("id", ""),)
                ).fetchone()
                if not row or not row[0]:
                    return self.send_error(404)
                return self.send(
                    (ROOT / row[0]).read_bytes(), "image/webp", "public,max-age=86400"
                )
            else:
                return self.send_error(404)
        if result is None:
            return self.send_error(404)
        self.send(json.dumps(result, ensure_ascii=False).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--host", default="127.0.0.1")
    config = parser.parse_args()
    if not (DIST / "index.html").is_file():
        parser.error("Build the interface with npm ci and npm run build first.")
    prepare()
    with LibraryServer((config.host, config.port)) as server:
        host = "127.0.0.1" if config.host == "0.0.0.0" else config.host
        print(f"Open http://{host}:{server.server_port} in your browser. Press Ctrl+C to stop.", flush=True)
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
