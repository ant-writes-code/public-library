"""Exercise the portable catalog update cycle in Chromium using only replayed responses."""

import argparse
from base64 import b64encode
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import shutil


DATA = Path(__file__).resolve().parents[1] / "data"
DOCUMENT = "http://localhost/Library.html"
RAW = "https://raw.githubusercontent.com/"
GUTENBERG = RAW + "datasets/gutenberg-catalogue/main/data/catalogue.csv"
WORDTRAIL = RAW + "rabiul43/wordtrail-data/main/"
FILMS = RAW + "bhwilkoff/Archive-Watch/main/catalog-index.json"
STANDARD = "https://api.github.com/orgs/standardebooks/repos?sort=created&direction=desc&per_page=100"
ADDITIONS = {
    "Zircon Autumn": "https://www.gutenberg.org/ebooks/123456",
    "Zircon Solstice": "https://librivox.org/zircon-solstice-by-vera-quince/",
    "Zircon Nocturne": "https://standardebooks.org/ebooks/vera-quince/zircon-nocturne",
    "Zircon Dawn": "https://archive.org/details/zircon-dawn",
}


def fixtures():
    # Recreate full-sized catalogs to exercise the worker's truncation checks.
    buffer = io.StringIO(newline="")
    output = csv.writer(buffer)
    output.writerow(("id", "type", "issued", "title", "language", "authors", "subjects",
                     "loc_class", "bookshelves"))
    with gzip.open(DATA / "gutenberg.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            number, title, authors, lang, tags, subjects, issued = json.loads(line)
            output.writerow((number, "Text", issued, title, lang, authors, subjects, "", tags))
    output.writerow((123456, "Text", "2027-01-01", "Zircon Autumn", "en", "Quince, Vera",
                     "Stoicism", "", "Category: Novels"))
    output.writerow((123457, "Text", "2027-01-01", "Pride and Prejudice", "en",
                     "Austen, Jane, 1775-1817", "Love stories", "", "Category: Romance"))

    ids = json.loads((DATA / "lv-index.json").read_text(encoding="utf-8"))["ids"]
    rows = [[i, "Existing", "Author", "", "English", "", 60, 1, "archive", "", ""] for i in ids]
    rows.append([98001, "Zircon Solstice", "Vera Quince", "", "English", "", 120, 2,
                 "zircon", "Fiction", ""])
    details = {"98001": {"l": ADDITIONS["Zircon Solstice"], "r": "https://librivox.org/rss/98001"}}
    fields = ["id", "title", "year", "director", "minutes", "votes", "contentType",
              "playable", "noRecommend", "genres"]
    films = [["zircon-dawn", "Zircon Dawn", 1929, "Vera Quince", 75, 339, "silent-film",
              1, 0, "Drama"]] + [["skip", "", 0, "", 0, 0, "commercial", 0, 1, ""]] * 29999
    return {
        FILMS: json.dumps(dict(count=len(films), fields=fields, items=films)),
        GUTENBERG: buffer.getvalue().encode(),
        WORDTRAIL + "catalog.json": json.dumps({"v": 1, "n": len(rows), "b": rows}),
        WORDTRAIL + "details/98.json": json.dumps({"v": 1, "b": details}),
        STANDARD: json.dumps([{
            "owner": {"login": "standardebooks"}, "name": "vera-quince_zircon-nocturne",
            "homepage": ADDITIONS["Zircon Nocturne"],
            "description": "Epub source for the Standard Ebooks edition of Zircon Nocturne, by Vera Quince",
        }]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="path to the generated Library.html")
    parser.add_argument("--chromium", default=shutil.which("chromium"), help="Chromium executable")
    args = parser.parse_args()
    from playwright.sync_api import expect, sync_playwright

    html, feeds = args.html.read_bytes(), fixtures()
    calls, errors = Counter(), []
    fail = False

    def replay(route):
        url = route.request.url.split("#", 1)[0]
        if route.request.method != "GET" or url not in (DOCUMENT, *feeds):
            errors.append(f"Unexpected request {route.request.method} {url[:180]}")
            return route.abort()
        if url == DOCUMENT:
            return route.fulfill(content_type="text/html; charset=utf-8", body=html)
        calls[url] += 1
        route.fulfill(status=503 if fail else 200, headers={"Access-Control-Allow-Origin": "*"},
                      content_type="text/csv" if url == GUTENBERG else "application/json",
                      body="Unavailable" if fail else feeds[url])

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(service_workers="block")
        context.route("**/*", replay)
        page = context.new_page()
        page.set_default_timeout(60_000)
        expect.set_options(timeout=60_000)
        page.on("pageerror", lambda error: errors.append(str(error)[:300]))
        page.on("websocket", lambda ws: errors.append(ws.url[:180]))
        search = page.get_by_role("textbox", name="Search library")
        results = page.locator(".browse")
        weekly = page.get_by_role("checkbox", name="Check weekly for new books and films")
        prompt = page.get_by_role("button", name="Check weekly", exact=True)
        settings = page.locator("footer > details > summary")

        def check_off_by_default():
            # Require a real worker query so this also tests the automatic check after indexing.
            page.evaluate("""async () => {
                window.dispatchEvent(new Event('online'))
                await window.portableLibrary.query('/api/book?id=pg1342')
            }""")
            if calls or errors:
                raise AssertionError(f"Unexpected activity before consent: {calls}, {errors}")

        def check_titles():
            search.fill("Zircon")
            for title in ADDITIONS:
                expect(results.get_by_role("heading", name=title, exact=True)).to_be_visible()

        def check_merge():
            merged = page.evaluate("""async () => {
                const work = await window.portableLibrary.query('/api/book?id=pg1342')
                const urls = work.editions.map(edition => edition.url)
                return work.id === 'pg1342' && urls.includes('https://www.gutenberg.org/ebooks/1342')
                    && urls.filter(url => url === 'https://www.gutenberg.org/ebooks/123457').length === 1
            }""")
            # Both fresh listings and a merged edition participate in Categories.
            synced = page.evaluate("""async () => {
                const query = window.portableLibrary.query
                const info = await query('/api/info')
                const seen = async (filters, total, title) => {
                    const r = await query('/api/books?' + filters + '&sort=recent')
                    return r.total === total && r.books.some(b => b.title === title)
                }
                const area = slug => info.areas.find(a => a.slug === slug).total
                const topic = name => info.profiles.find(p => p.name === name).total
                return await seen('area=performing', area('performing'), 'Zircon Dawn')
                    && await seen('area=philosophy', area('philosophy'), 'Zircon Autumn')
                    && await seen('q=Stoicism', topic('Stoicism'), 'Zircon Autumn')
                    && await seen('q=Jane+Austen', topic('Jane Austen'), 'Pride and Prejudice')
                    && await seen('source=LibriVox', info.sourceCounts.LibriVox, 'Zircon Solstice')
                    && await seen('format=ebook', info.formatCounts.ebook, 'Zircon Nocturne')
            }""")
            if not synced:
                raise AssertionError("Updated category, topic, format or source counts disagree with the results")
            if not merged:
                raise AssertionError("New Pride and Prejudice edition did not merge into pg1342")

        try:
            page.set_viewport_size({"width": 320, "height": 720})
            page.goto(DOCUMENT)
            expect(prompt).to_be_visible()
            about = page.get_by_role("button", name="About Library", exact=True)
            about.click()
            dialog = page.get_by_role("dialog", name="About Library")
            edition = page.locator('meta[name="library-edition"]').get_attribute("content")
            expect(dialog).to_contain_text(f"{edition.capitalize()} edition")
            dialog.locator("summary").click()
            expect(dialog.locator("pre")).to_contain_text("MIT License")
            if dialog.evaluate("el => el.scrollWidth > el.clientWidth"):
                raise AssertionError("Credits overflowed the dialog on a narrow screen")
            page.keyboard.press("Escape")
            expect(about).to_be_focused()
            check_off_by_default()

            page.get_by_role("button", name="Keep offline").click()
            page.set_viewport_size({"width": 1280, "height": 800})
            page.reload()
            settings.click()
            expect(weekly).not_to_be_checked()
            expect(prompt).to_have_count(0)
            check_off_by_default()

            # A cache from the old default-on version must not imply consent.
            legacy = b64encode(gzip.compress(b'{"checked":{"pg":1},"failed":{},"rows":[]}')).decode()
            page.evaluate("""snapshot => {
                localStorage.removeItem('library.catalog.v1.paused')
                localStorage.setItem('library.catalog.v1', snapshot)
            }""", legacy)
            page.reload()
            expect(prompt).to_be_visible()
            check_off_by_default()
            prompt.click()
            expect(prompt).to_have_count(0)
            expect(page.locator("footer")).to_contain_text("Browse recent additions")
            expect(page.locator("footer")).to_contain_text("Last checked")
            check_merge()
            check_titles()
            for title, url in ADDITIONS.items():
                results.get_by_role("heading", name=title, exact=True).click()
                expect(page.locator(f'dialog a[href="{url}"]')).to_be_visible()
                page.get_by_role("button", name="Close video" if title == "Zircon Dawn" else "Close book").click()

            page.reload()
            check_titles()
            check_merge()
            if calls != Counter(feeds.keys()):
                raise AssertionError(f"Expected each feed exactly once through online reload: {calls}")

            fail = True
            settings.click()
            expect(weekly).to_be_checked()
            weekly.uncheck()
            button = page.get_by_role("button", name="Check now", exact=True)
            button.click()
            expect(page.locator("footer")).to_contain_text("Previous listings are still available")
            expect(button).to_be_enabled()
            expect(weekly).not_to_be_checked()
            after_failure = calls.copy()
            context.set_offline(True)
            page.reload()
            check_titles()
            check_merge()
            settings.click()
            expect(weekly).not_to_be_checked()
            expect(button).to_be_disabled()
            if calls != after_failure or errors:
                raise AssertionError(f"Offline requests {calls - after_failure}, errors {errors}")
            print("Passed offline credits, update consent, weekly checks, edition grouping, failed refresh and offline reuse.")
        finally:
            if errors:
                print("Browser errors:", errors)
            browser.close()


if __name__ == "__main__":
    main()
