"""Export the compiled UI and catalog as a standalone, offline HTML file."""

import argparse
from base64 import b64encode
from contextlib import closing
import gzip
import html
import io
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl

import art_catalog
import catalog
import discovery
from indexer import ROOT, prepare, json_file
from server import DIST, connect, find, info, source_notices

SCRIPTS = ROOT / "portable"


def read(path):
    return path.read_text(encoding="utf-8")


def data_uri(path):
    mime = {".webp": "image/webp", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
    return f"data:{mime[path.suffix]};base64," + b64encode(path.read_bytes()).decode("ascii")


def pack(db):
    # Avoid repeating the search index, SQL schema or a database runtime.
    # JSON Lines allows streaming decompression and parsing in the browser.
    buffer = io.BytesIO()
    covers = {}
    hits = {}
    for n, work, score, reason in db.execute("SELECT * FROM topic_hits ORDER BY topic,work"):
        hits.setdefault(work, []).append((n, score, reason))
    with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=6, mtime=0) as out:
        for row in db.execute("SELECT rowid,details,downloads,cover,pick FROM works ORDER BY rowid"):
            work = json.loads(row["details"])
            if row["rowid"] in hits:
                work["_topics"] = hits[row["rowid"]]
            if row["cover"]:
                covers[work["id"]] = data_uri(ROOT / row["cover"])
            work.update(downloads=row["downloads"], pick=row["pick"], cover=bool(row["cover"]),
                        ebook=len(work["editions"]), audio=len(work["recordings"]))
            out.write(json.dumps(work, ensure_ascii=False, separators=(",", ":")).encode("utf8"))
            out.write(b"\n")
    # Let the home screen render before the background worker finishes indexing.
    cache = {"/api/info": info(db)}
    for query in ("picks=1", "format=audio&sort=audio&skipPicks=1", "format=video&sort=featured", "format=dataset&sort=featured&preview=1",
                  "format=art&sort=featured"):
        cache["/api/books?" + query] = find(db, dict(parse_qsl(query)))
    rules = dict(discovery=discovery.client_rules(db), languages=catalog.LANGUAGES, names=catalog.NAMES, categories=catalog.CATEGORY,
                 aliases={a + "|" + t: key for (a, t), key in catalog.ALTERNATES.items()},
                 lv=json_file("data/lv-index.json")["ids"])
    assets = dict(cache=cache, covers=covers, logo=data_uri(DIST / "book.svg"), rules=rules)
    return b64encode(buffer.getvalue()).decode("ascii"), assets


def script(code):
    # Literal HTML closing tags must never terminate an inline script.
    return re.sub(r"</script", r"<\\/script", code, flags=re.I)


def export(destination):
    prepare()
    with closing(connect()) as db:
        books, assets = pack(db)
    css_path, = (DIST / "assets").glob("*.css")
    js_path, = (DIST / "assets").glob("*.js")
    css = re.sub(r'url\(/([^)]+)\)', lambda m: 'url(' + data_uri(DIST / m[1]) + ')', read(css_path))
    worker = "\n".join(read(SCRIPTS / name) for name in (
        "search.js", "feeds.js", "updates.js", "worker.js"))
    notices = source_notices()
    if not (ROOT / "datasets/PUBLIC.md").is_file():
        raise ValueError("Missing public dataset review notes")
    edition = "public"
    version = json_file("package.json")["version"]
    image_hosts = " ".join("https://" + domain for domain in sorted(art_catalog.IMAGE_HOSTS))
    metadata = json.dumps(assets, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="library-edition" content="{edition}">
<meta name="library-version" content="{html.escape(version)}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; worker-src blob:; connect-src https://raw.githubusercontent.com/bhwilkoff/Archive-Watch/main/catalog-index.json https://raw.githubusercontent.com/datasets/gutenberg-catalogue/ https://raw.githubusercontent.com/rabiul43/wordtrail-data/ https://api.github.com/orgs/standardebooks/repos; img-src data: {image_hosts}; font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Library — Discover books, audio, video, datasets &amp; art</title>
<link rel="icon" href="{assets['logo']}">
<style>{css}</style>
</head>
<body>
<div id="root"><main style="padding:8vh;text-align:center">
<h1>Library</h1><p>Opening your local catalog…</p>
<noscript>Enable JavaScript in your browser to use Library.</noscript>
</main></div>
<template id="notices"><pre>{html.escape(notices)}</pre></template>
<script id="library-books" type="application/octet-stream">{books}</script>
<script id="library-assets" type="application/json">{metadata}</script>
<script id="library-worker" type="text/plain">{script(worker)}</script>
<script>{script(read(SCRIPTS / 'bridge.js'))}</script>
<script type="module">{script(read(js_path))}</script>
</body>
</html>"""
    destination.write_text(document, encoding="utf-8")
    print(f"{destination} ({destination.stat().st_size/1e6:.1f} MB, {assets['cache']['/api/info']['total']:,} works)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DIST / "Library.html")
    export(parser.parse_args().output)
