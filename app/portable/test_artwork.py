"""Exercise the standalone artwork catalog with all external requests blocked."""

import argparse
from pathlib import Path
import re
import shutil

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    target = "http://localhost/Library.html"
    html = args.html.read_bytes()
    errors = []

    def check_request(request):
        url = request.url.split("#", 1)[0]
        if url != target and not url.startswith(("data:", "blob:")):
            errors.append(f"Unexpected request {url[:160]}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(offline=True, service_workers="block")
        context.on("request", check_request)
        context.route(target, lambda route: route.fulfill(content_type="text/html;charset=utf-8", body=html))
        page = context.new_page()
        page.on("pageerror", lambda err: errors.append(str(err)[:300]))
        page.on("websocket", lambda ws: errors.append(ws.url[:160]))
        page.set_default_timeout(60_000)
        expect.set_options(timeout=60_000)
        search = page.get_by_role("textbox", name="Search library")
        cards = page.locator("main .art-card")
        parasol = cards.filter(has_text="Woman with a Parasol - Madame Monet and Her Son")
        dialog = page.get_by_role("dialog")

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def select(label, value):
            field = page.get_by_label(label, exact=True)
            field.select_option(value)
            expect(field).to_have_value(value)

        def fits():
            for element in page.locator("html, dialog[open]").all():
                if element.evaluate("el => el.scrollWidth > el.clientWidth + 1"):
                    raise AssertionError("Artwork results overflow on a phone")

        try:
            page.goto(target)
            expect(page.locator(".rail.gallery .art-card").first).to_be_visible()
            button("Artwork").click()
            expect(page.locator(".browse .art-card")).to_have_count(24)
            expect(page.get_by_label("Source", exact=True).locator("option")).to_have_count(7)
            expect(page.get_by_label("Load online thumbnails")).not_to_be_checked()
            expect(page.get_by_label("Sort by", exact=True)).to_have_value("featured")

            button("Great Depression").click()
            groups = page.locator(".format-group")
            expect(groups).to_have_count(4)
            expect(groups.locator(".art-card").first).to_be_visible()
            expect(groups.locator(".dataset-card .data-plot").first).to_be_visible()

            search.fill("Impressionism")
            expect(page.locator(".topic-title strong")).to_have_text("Impressionism")
            expect(parasol).to_be_visible()
            expect(parasol).to_contain_text("Claude Monet")
            image = parasol.locator(".art-plate img")
            image.scroll_into_view_if_needed()
            expect(image).to_have_class("visible")
            assert image.evaluate("img => img.naturalWidth > 0 && img.src.startsWith('data:image/')")
            button("Artwork").click()
            select("Source", "National Gallery of Art")
            select("Artist", "Claude Monet")
            select("Movement", "Impressionism")
            select("Medium", "Painting")
            select("Period", "1800-1899")
            # The URL change can reach React after Playwright finishes the click.
            filters = (page.get_by_label("Public domain only", exact=True),
                       page.get_by_label("Offline previews only", exact=True))
            for field in filters:
                expect(field).not_to_be_checked()
                field.click()
                expect(field).to_be_checked()
            select("Sort by", "oldest")
            expect(cards).to_have_count(1)
            for field in filters:
                expect(field).to_be_checked()
            expect(parasol).to_contain_text("1875")
            page.set_viewport_size({"width": 390, "height": 830})
            button("List view").click()
            expect(page.locator(".list .art-card")).to_have_count(1)
            fits()
            parasol.locator(".card-main").click()
            museum = dialog.get_by_role("link", name="View at museum")
            expect(museum).to_have_attribute("target", "_blank")
            expect(museum).to_have_attribute("href", re.compile(r"^https://www\.nga\.gov/.*61379"))
            expect(dialog.get_by_role("link", name="Work on Wikidata")).to_have_attribute(
                "href", "https://www.wikidata.org/wiki/Q2395218")
            expect(dialog.locator(".art-plate img")).to_have_class("visible")
            expect(dialog).to_contain_text("Public domain")
            fits()
            dialog.get_by_role("button", name="Save artwork").click()
            button("Close artwork").click()

            # Switching format must clear all museum-specific filters.
            button("All formats").click()
            button("Grid view").click()
            search.fill("Pop Art")
            expect(page.locator(".topic-title strong")).to_have_text("Pop Art")
            expect(cards.first).to_be_visible()
            expect(cards.first.locator(".art-label")).to_be_visible()
            fits()
            page.get_by_role("link", name="Saved").click()
            expect(page.get_by_role("heading", name="Saved")).to_be_visible()
            page.reload()
            expect(parasol).to_be_visible()
            parasol.get_by_role("button", name="Remove from saved").click()
            expect(page.get_by_role("heading", name="Your shelf is empty")).to_be_visible()
            if errors:
                raise AssertionError(errors)
            print("Passed offline artwork previews, groups, filters, links, saves and mobile checks.")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
