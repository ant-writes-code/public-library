"""Smoke-test one portable Library.html with no web server or network access."""

import argparse
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit


def check_thumbnails(page):
    """Exercise every offline image, including those outside the visible shelves."""
    return page.evaluate("""async () => {
        const library = window.portableLibrary
        const expected = (await library.query('/api/info')).covers
        const ids = Object.keys(library.covers)
        if (!ids.length || ids.length !== expected) throw Error('Unexpected offline image count')
        for (const id of ids) {
            const image = new Image()
            image.src = library.covers[id]
            try {
                await image.decode()
            } catch {
                throw Error('Could not decode offline image ' + id)
            }
            if (!image.naturalWidth || !image.naturalHeight) throw Error('Empty image ' + id)
        }
        return ids.length
    }""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="path to the generated Library.html")
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium",
                        help="Browser engine to test (install with python3 -m playwright install ENGINE)")
    parser.add_argument("--chromium", default=shutil.which("chromium"), help="Chromium executable")
    parser.add_argument("--in-memory", action="store_true",
                        help="Test only the embedded HTML when browser policy blocks file URLs")
    args = parser.parse_args()
    from playwright.sync_api import expect, sync_playwright

    target = args.html.resolve(strict=True).as_uri()
    with sync_playwright() as playwright:
        engine = getattr(playwright, args.engine)
        browser = engine.launch(executable_path=args.chromium if args.engine == "chromium" else None)
        context = browser.new_context(
            offline=True, service_workers="block", viewport={"width": 1280, "height": 860}
        )
        if args.in_memory:
            target = "http://localhost/Library.html"
            context.route(target, lambda route: route.fulfill(
                status=200, content_type="text/html; charset=utf-8", body=args.html.read_bytes()
            ))
        page = context.new_page()
        page.on("console", lambda msg: print(msg.type, msg.text[:250]) if msg.type == "error" else None)
        page.set_default_timeout(20_000)
        expect.set_options(timeout=20_000)
        errors, unexpected = [], []

        def request_seen(request):
            url = request.url.split("#", 1)[0]
            if url != target and urlsplit(url).scheme not in ("data", "blob"):
                unexpected.append(url[:180])

        context.on("request", request_seen)
        page.on("pageerror", lambda error: errors.append(str(error)[:300]))
        page.on("websocket", lambda ws: unexpected.append(ws.url[:180]))

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def link(href):
            anchor = page.locator(f'dialog a[href="{href}"]')
            expect(anchor).to_be_visible()
            expect(anchor).to_have_attribute("target", "_blank")

        try:
            page.goto(target, timeout=60_000)
            skip = button("Skip to main content")
            expect(skip).to_be_attached(timeout=60_000)
            page.keyboard.press("Tab")
            expect(skip).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.get_by_role("main")).to_be_focused()
            assert page.url == target
            page.evaluate("window.scrollTo(0, 0)")
            home = page.get_by_role("link", name="Home", exact=True)
            expect(home).to_have_attribute("aria-current", "page")
            expect(home).to_have_attribute("href", "#discover")
            first = page.locator(".card-main").first
            expect(first).to_be_visible(timeout=60_000)
            # Verify decoded pixels rather than just checking that image elements exist.
            page.wait_for_function("""() => Array.from(document.querySelectorAll('.cover img'))
                .filter(img => img.complete && img.naturalWidth > 0).length >= 3""")
            images = check_thumbnails(page)
            if page.evaluate("navigator.onLine"):
                raise AssertionError("Test must run offline")

            query = page.get_by_role("textbox", name="Search library")
            query.fill("Pride and Prejudice")
            expect(page.locator(".browse h2")).to_have_text("Search results")
            expect(first.locator("h3")).to_have_text("Pride and Prejudice")
            first.click()
            expect(page.locator("dialog h2")).to_have_text("Pride and Prejudice")
            link("https://www.gutenberg.org/ebooks/1342")
            link("https://www.gutenberg.org/ebooks/42671")
            link("https://standardebooks.org/ebooks/jane-austen/pride-and-prejudice")
            page.get_by_role("button", name=re.compile(r"^Audiobooks \(\d+\)$")).click()
            link("https://librivox.org/pride-and-prejudice-by-jane-austen-2/")
            page.get_by_label("Filter editions by language").select_option("Spanish")
            expect(page.locator("dialog .version")).to_have_count(2)
            expect(page.locator("dialog .version").first).to_contain_text("Spanish")
            page.locator("dialog .save").click()
            button("Close book").click()
            expect(first).to_be_focused()
            first.press("Enter")
            expect(page.locator("dialog h2")).to_have_text("Pride and Prejudice")
            page.evaluate("history.back()")
            expect(page.locator("dialog")).to_have_count(0)
            expect(query).to_have_value("Pride and Prejudice")
            expect(first).to_be_focused()
            page.evaluate("history.forward()")
            expect(page.locator("dialog h2")).to_have_text("Pride and Prejudice")
            page.keyboard.press("Escape")
            expect(first).to_be_focused()
            page.get_by_role("link", name="Saved").click()
            expect(page.locator("main h1")).to_have_text("Saved")
            page.reload(timeout=60_000)
            expect(first.locator("h3")).to_have_text("Pride and Prejudice", timeout=60_000)
            button("Remove from saved · Pride and Prejudice").click()
            expect(page.locator("main")).to_contain_text("Your shelf is empty")

            page.get_by_role("link", name="Categories").click()
            page.locator(".category").filter(has_text="Science Fiction").click()
            expect(page.locator(".browse h2")).to_have_text("Science Fiction")
            page.get_by_label("Language", exact=True).select_option("English")
            page.get_by_label("Source", exact=True).select_option("LibriVox")
            page.get_by_label("Readers", exact=True).select_option("solo")
            button("List view").click()
            expect(page.locator(".list .card")).to_have_count(24)
            button("Next page").click()
            expect(page.locator(".pages")).to_contain_text("25–48")
            first.click()
            expect(page.locator("dialog .versions")).to_contain_text("Solo reader")
            button("Close book").click()

            page.set_viewport_size({"width": 390, "height": 810})
            home.click()
            expect(page.locator(".hero h1")).to_have_text("Explore the library")
            button("Audiobooks").click()
            query.fill("Karen Savage")
            expect(page.locator(".browse h2")).to_have_text("Search results")
            expect(first.locator("h3")).to_have_text("Pride and Prejudice")
            first.click()
            expect(page.locator("dialog .version").first).to_contain_text("Karen Savage")
            if errors or unexpected:
                raise AssertionError(f"Page errors: {errors}. Unexpected requests: {unexpected}")
            print(args.engine, browser.version, "passed", images, "offline images, search, edition, link,"
                  " save, reload, filter and mobile checks.")
        finally:
            if errors or unexpected:
                print("Page errors:", errors, "Unexpected requests:", unexpected)
            browser.close()


if __name__ == "__main__":
    main()
