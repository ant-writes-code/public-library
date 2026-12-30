"""Build a local preview, or a Pages site pointing to a published release."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile

from package_release import ROOT, check, verify
from server import DOCS


def build(repository=None, demo=False):
    # The local preview already contains Library.html. Exercise the browser
    # link here too, without changing what a download-only deployment hosts.
    demo = demo or not repository
    version = json.loads((ROOT / "package.json").read_text())["version"]
    repo = repository or "ant-writes-code/public-library"
    check(re.fullmatch(r"[\w.-]+/[\w.-]+", repo), "Expected GitHub owner/repository")
    link = "https://github.com/" + repo
    assets = f"{link}/releases/download/v{version}/" if repository else ""
    release = ROOT / "release"
    contents = (release / "Library.html").read_bytes()
    info = verify(contents.decode())
    with ZipFile(release / "Library.zip") as z:
        check(z.namelist() == ["Library.html"] and z.read("Library.html") == contents, "Unexpected ZIP contents")
    files = ["Library.html", "Library.zip"]
    expected = "".join(sha256((release / item).read_bytes()).hexdigest() + "  " + item + "\n" for item in files)
    check((release / "SHA256SUMS").read_text() == expected, "Invalid checksums")

    out = ROOT / "dist/site"
    out.mkdir(parents=True, exist_ok=True)
    check(not any(out.iterdir()), "Use a fresh dist/site directory. Run npm run build to reset dist.")
    for asset in (ROOT / "site/style.css", ROOT / "site/tour.js", ROOT / "public/landscape.webp",
                  ROOT / "public/book.svg", DOCS / "library.jpg", DOCS / "collection.jpg",
                  DOCS / "THIRD_PARTY_NOTICES.txt"):
        shutil.copyfile(asset, out / asset.name)
    fonts = ROOT / "node_modules/@fontsource-variable"
    shutil.copyfile(fonts / "dm-sans/files/dm-sans-latin-wght-normal.woff2", out / "dm.woff2")
    shutil.copyfile(fonts / "source-serif-4/files/source-serif-4-latin-standard-normal.woff2", out / "source.woff2")
    if not repository:
        for name in files + ["SHA256SUMS"]:
            shutil.copyfile(release / name, out / name)
    if demo and repository:
        shutil.copyfile(release / "Library.html", out / "Library.html")
    values = {
        "repo": link, "assets": assets, "version": version,
        "works": f"{info['total']:,}", "charts": f"{info['chartTotal']:,}",
        "sources": f"{len(info['sourceCounts']):,}", "collections": f"{len(info['collections']):,}",
        "size": f"{len(contents)/1e6:.1f}",
        "zip": f"{(release / 'Library.zip').stat().st_size/1e6:.1f}",
    }
    template = (ROOT / "site/index.html").read_text(encoding="utf-8")
    template = re.sub(r"{{#demo}}(.*?){{/demo}}", r"\1" if demo else "", template, flags=re.S)
    output = re.sub(r"{{(\w+)}}", lambda m: values[m[1]], template)
    check("{{" not in output, "Unknown template variable")
    (out / "index.html").write_bytes(output.encode())
    print(f"Built {out}. Demo {'enabled' if demo else 'disabled'}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", metavar="OWNER/REPO", help="Link to GitHub Release assets instead of bundling them")
    parser.add_argument("--demo", action="store_true", help="Also offer a live copy of the portable app")
    args = parser.parse_args()
    build(args.published, args.demo)
