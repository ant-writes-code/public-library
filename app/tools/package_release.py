"""Verify and package a public build. Never upload files or modify Git."""
import argparse
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server import REPO, source_notices
from tools.packing import unpack_bytes, zstd
import dataset_catalog

# Review changes to provider destinations alongside the relevant source notes.
PROVIDERS = {
    "editions": {"www.gutenberg.org", "standardebooks.org"},
    "recordings": {"librivox.org"},
    "videos": {"archive.org", "images.nasa.gov", "www.youtube.com", "www.loc.gov", "oyc.yale.edu", "commons.wikimedia.org"},
    "art": {"www.nga.gov", "www.clevelandart.org", "www.metmuseum.org", "www.moma.org", "americanart.si.edu", "www.artic.edu"},
    "dataset": {host for hosts in dataset_catalog.HOSTS.values() for host in hosts},
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def script(doc, name):
    start = doc.index('<script id="library-' + name + '"')
    return doc[doc.index(">", start) + 1:doc.index("</script>", start)]


def verify_cached_charts(value, reviewed):
    """Home, collections and other preloaded results can include extra chart copies."""
    if isinstance(value, list):
        for child in value:
            verify_cached_charts(child, reviewed)
    elif isinstance(value, dict):
        if isinstance(value.get("dataset"), dict):
            dataset_catalog.check_review(value.get("id"), value["dataset"], reviewed)
        for child in value.values():
            verify_cached_charts(child, reviewed)


def verify(doc):
    version = json.loads((ROOT / "package.json").read_text())["version"]
    check((ROOT / "datasets/PUBLIC.md").is_file() and
          '<meta name="library-edition" content="public">' in doc,
          "Personal build. Use the public source export to prepare releases.")
    check(f'<meta name="library-version" content="{version}">' in doc, "Stale application version")
    check("connect-src 'none';" in doc.partition("</head>")[0],
          "Public snapshots must block network connections from scripts")
    check(not (ROOT / "signals/online.json").exists(), "Remove local enrichment from the build environment")
    check(len(doc.encode()) <= 25_000_000, "Review changes to the portable file size budget")
    check(escape(source_notices()) in doc, "Missing or outdated license or privacy text")
    assets = json.loads(script(doc, 'assets'))
    info = assets["cache"]["/api/info"]
    charts, ids, images = Counter(), set(), set()
    reviewed = dataset_catalog.reviewed_charts()
    chart_ids = set()
    links = 0
    for raw in zstd("decompress", unpack_bytes(script(doc, "books"))).splitlines():
        book = json.loads(raw)
        ident = book["id"]
        check(ident not in ids and not book.get('revision') and not book.get('summary'),
              f"Duplicate ID or private enrichment for {ident}")
        ids.add(ident)
        before = links
        for field, hosts in PROVIDERS.items():
            items = book.get(field) or []
            for item in items if isinstance(items, list) else [items]:
                address = urlsplit(item["url"])
                check(item.get("source") and address.scheme == "https" and address.netloc in hosts,
                      f"Review provider link or credit for {ident}")
                links += 1
        check(links > before, f"No provider link for {ident}")
        if book.get("cover"):
            images.add(ident)
            if book.get("art"):
                check(book["art"].get("publicDomain") is True, f"Review art rights for {ident}")
        dataset = book.get("dataset")
        if dataset and dataset.get("chart"):
            check(dataset.get("url", "").startswith("https://") and book.get("author"), f"Missing credit for {ident}")
            dataset_catalog.check_review(ident, dataset, reviewed)
            chart_ids.add(ident)
            charts[dataset["source"]] += 1
    check(chart_ids == set(reviewed), "Reviewed chart missing from the public download")
    check(info["chartTotal"] == sum(charts.values()), "Wrong chart count in navigation")
    check(len(images) == 393, "Review the source and terms for new covers")
    check(images == set(assets["covers"]), "Unexpected embedded images")
    size = 0
    for ident, packed in assets["covers"].items():
        data = unpack_bytes(packed)
        check(data[:4] == b"RIFF" and data[8:12] == b"WEBP" and
              int.from_bytes(data[4:8], "little") + 8 == len(data), f"Invalid preview for {ident}")
        size += len(data)
    check(size == info["coverBytes"], "Incorrect size for bundled previews")
    check(len(ids) == info["total"], "Catalog size mismatch")
    verify_cached_charts(assets["cache"], reviewed)
    print(f'Checked {version}, {len(ids):,} works, {links:,} provider links, {sum(charts.values())} chart previews and {len(images)} covers.')
    return info


def write_zip(path, entries):
    with ZipFile(path, 'w') as output:
        for name, data in entries:
            meta = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            meta.external_attr = 0o100644 << 16
            meta.create_system = 3
            output.writestr(meta, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", action="store_true", help="Refresh the README download after verification")
    args = parser.parse_args()
    data = (ROOT / "dist/Library.html").read_bytes()
    verify(data.decode("utf-8"))
    directory = ROOT / "release"
    directory.mkdir(exist_ok=True)
    html = directory / 'Library.html'
    archive = directory / 'Library.zip'
    html.write_bytes(data)
    write_zip(archive, [(html.name, data)])
    with ZipFile(archive) as z:
        check(z.namelist() == [html.name] and z.read(html.name) == data, 'Bad ZIP')
    sums = ''.join(f'{sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in (html, archive))
    (directory / "SHA256SUMS").write_bytes(sums.encode())
    if args.snapshot:
        (REPO / "Library.html").write_bytes(data)
        print("Updated the public Library.html snapshot at the repository root.")
    print(sums)


if __name__ == '__main__':
    main()
