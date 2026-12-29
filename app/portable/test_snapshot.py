"""Verify the offline snapshot in new browsers and browsers that previously opted in to updates."""

import argparse
from base64 import b64encode
import gzip
import json
from pathlib import Path
import re
import shutil

from playwright.sync_api import expect, sync_playwright


DOCUMENT = "http://localhost/Library.html"


def legacy_cache():
    # A valid old cache includes both a new title and an extra edition of a bundled book.
    rows = [
        ["pg", 990001, "Zircon Autumn", "Quince, Vera", "en", "", "", "2026-01-01"],
        ["pg", 990002, "Pride and Prejudice", "Austen, Jane", "en", "", "", "2026-01-02"],
    ]
    data = json.dumps({"checked": {"pg": 1}, "failed": {}, "rows": rows}).encode()
    return b64encode(gzip.compress(data)).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="path to the generated Library.html")
    parser.add_argument("--chromium", default=shutil.which("chromium"), help="Chromium executable")
    args = parser.parse_args()
    html = args.html.read_bytes()
    errors = []

    def serve(route):
        # Keep navigator.onLine true while denying every request except the in-memory page.
        request = route.request
        if request.is_navigation_request() and request.url.split("#", 1)[0] == DOCUMENT:
            return route.fulfill(content_type="text/html;charset=utf-8", body=html)
        errors.append(f"Unexpected request {request.method} {request.url[:180]}")
        route.abort()

    def reject_socket(socket):
        errors.append(f"Unexpected socket {socket.url[:180]}")
        socket.close()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(service_workers="block", viewport={"width": 320, "height": 720})
        context.route("**/*", serve)
        context.route_web_socket("**/*", reject_socket)
        page = context.new_page()
        page.clock.install()
        page.set_default_timeout(60_000)
        expect.set_options(timeout=30_000)
        page.on("pageerror", lambda error: errors.append(str(error)[:300]))

        def snapshot():
            # Query the worker as well as the precomputed home page. Neither cached
            # additions nor merged editions should change the downloaded catalog.
            expect(page.locator("footer")).to_be_attached()
            old_controls = re.compile(r"Check weekly|Check now|Keep offline|Check for new books and films|"
                                      r"Browse recent additions|Last checked", re.I)
            expect(page.get_by_text(old_controls)).to_have_count(0)
            result = page.evaluate("""async () => {
                const library = window.portableLibrary
                const work = await library.query('/api/book?id=pg1342')
                const info = await library.query('/api/info')
                const saved = await library.query('/api/books?ids=' +
                    encodeURIComponent(JSON.stringify(['pg1342', 'pg990001'])))
                return {
                    total: info.total, ids: saved.books.map(book => book.id),
                    editions: work.editions.map(item => item.url),
                    updates: 'schedule' in library || 'check' in library,
                }
            }""")
            assert result["ids"] == ["pg1342"] and not result["updates"], result
            assert "https://www.gutenberg.org/ebooks/1342" in result["editions"]
            assert not errors, errors
            return result

        try:
            page.goto(DOCUMENT)
            assert page.evaluate("navigator.onLine")
            baseline = snapshot()
            about = page.get_by_role("button", name="About Library", exact=True)
            about.click()
            dialog = page.get_by_role("dialog", name="About Library")
            edition = page.locator('meta[name="library-edition"]').get_attribute("content")
            expect(dialog).to_contain_text(f"{edition.capitalize()} edition")
            expect(dialog).to_contain_text("Privacy")
            expect(dialog).to_contain_text(re.compile("offline|snapshot", re.I))
            expect(dialog).not_to_contain_text("optional catalog checks")
            dialog.locator("summary").click()
            expect(dialog.locator("pre")).to_contain_text("MIT License")
            if dialog.evaluate("el => el.scrollWidth > el.clientWidth"):
                raise AssertionError("Credits overflowed the dialog on a narrow screen")
            page.keyboard.press("Escape")
            expect(about).to_be_focused()

            # In older releases "no" meant weekly checks were not paused.
            personal = {"ids": ["pg1342", "pg990001"], "lists": [{"name": "My shelf", "ids": ["pg1342"]}],
                        "recent": [{"slug": "moon", "chapter": 2}]}
            page.evaluate("""([cache, personal]) => {
                localStorage.setItem('library.catalog.v1.paused', 'no')
                localStorage.setItem('library.catalog.v1', cache)
                localStorage.setItem('library.saved.v2', JSON.stringify(personal))
            }""", [legacy_cache(), personal])
            page.set_viewport_size({"width": 1280, "height": 800})
            page.reload()
            assert snapshot() == baseline
            page.get_by_role("textbox", name="Search library").fill("Pride and Prejudice")
            expect(page.locator(".browse .card-main h3").first).to_have_text("Pride and Prejudice")
            expect(page.locator('option[value="recent"]')).to_have_count(0)

            context.set_offline(True)
            page.wait_for_function("!navigator.onLine")
            page.locator("nav a[href='#saved']").click()
            items = page.locator(".saved-item h3")
            expect(items).to_have_text(["Pride and Prejudice", "Unavailable item"])
            page.get_by_role("button", name="My shelf", exact=True).click()
            expect(items).to_have_text("Pride and Prejudice")
            context.set_offline(False)
            page.wait_for_function("navigator.onLine")
            page.clock.fast_forward(8 * 86_400_000)
            assert snapshot() == baseline
            assert page.evaluate("JSON.parse(localStorage.getItem('library.saved.v2'))") == personal
            assert not errors, errors
            print("Passed static catalog, legacy cache, local saves, privacy, credits and reconnect checks.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
