"""Exercise the embedded Categories directory and explorers entirely offline."""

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
    html = args.html.read_bytes()
    target = "http://localhost/Library.html"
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
        page.set_default_timeout(20_000)
        expect.set_options(timeout=20_000)

        def go(href):
            page.evaluate("hash => location.hash = hash", href)

        def tab(name):
            tabs = page.locator(".category-tabs")
            tabs.get_by_text(name, exact=True).click()
            expect(tabs.locator("[aria-current]")).to_have_text(name)

        def fits():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url

        def shelves(title):
            expect(page.locator(".subject-banner h1")).to_have_text(title)
            rows = page.locator(".subject-shelf")
            expect(rows.first).to_be_visible()
            for row in rows.all():
                expect(row.locator(".card").first).to_be_visible()
            fits()
            return set(rows.evaluate_all("els => els.map(row => row.dataset.format)"))

        try:
            page.goto(target + "#categories", timeout=60_000)
            tiles = page.locator(".subject-tile")
            expect(tiles.first).to_be_visible()
            subjects = tiles.evaluate_all("els => els.map(a => [a.hash, a.querySelector('h2').textContent])")
            assert len(subjects) >= 12
            assert len({href for href, title in subjects}) == len(subjects)
            assert page.locator(".subject-tile img").evaluate_all(
                "imgs => Promise.all(imgs.map(img => img.decode())).then(() => imgs.every(img => img.naturalWidth))"
            )

            # Follow an actual discovery path, including a link out of a work dialog.
            tiles.filter(has_text="History & Civilizations").click()
            media = {"books", "video", "dataset", "art"}
            assert shelves("History & Civilizations") == media
            page.locator(".subject-links").get_by_text("Great Depression", exact=True).click()
            assert shelves("Great Depression") == media
            expect(page.locator(".guided-links")).to_contain_text("The Great Depression")
            expect(page.locator(".subject-shelf .art-card").first).to_be_visible()
            page.locator('[data-format="books"] .card-main').filter(has_text="Fireside Chats").click()
            links = page.locator("dialog .work-links")
            expect(links.locator("h3")).to_have_text("Explore further")
            expect(links.locator('a[href="#collection?list=great-depression"]')).to_be_visible()
            expect(links.locator('a[href="#topic?q=Great+Depression"]')).to_be_visible()
            links.get_by_text("History & Civilizations", exact=True).click()
            expect(page.locator("dialog")).to_have_count(0)
            expect(page.locator(".subject-banner h1")).to_have_text("History & Civilizations")
            page.locator(".subject-links").get_by_text("History", exact=True).click()
            expect(page.locator(".browse .heading h2")).to_have_text("History")
            expect(page.locator(".format-group").first).to_be_visible()
            assert page.locator(".format-group").count() >= 3

            page.set_viewport_size({"width": 360, "height": 780})
            for href, title in subjects:
                go(href)
                assert len(shelves(title)) >= 3, title
            page.locator(".subject-trail").get_by_text("Categories", exact=True).click()
            expect(tiles).to_have_count(len(subjects))
            fits()

            tab("Places")
            page.get_by_role("button", name="Asia", exact=True).click()
            page.get_by_label("Find a place").fill("Japan")
            expect(page.locator(".atlas-list a")).to_have_count(1)
            expect(page.locator(".atlas-readout strong")).to_have_text("Japan")
            fits()
            page.locator('.atlas svg a[href="#topic?q=Japan"]').press("Enter")
            assert "art" in shelves("Japan")
            page.locator(".subject-trail").get_by_text("Categories", exact=True).click()

            tab("Timeline")
            year = page.locator(".year-caption strong")
            slider = page.get_by_label("Highlight a year")
            expect(year).to_have_text("1936")
            expect(page.locator('.year-chart-topic[data-active=true]').filter(has_text="Great Depression")).to_be_visible()
            slider.press("ArrowRight")
            expect(year).to_have_text("1937")
            page.locator(".era-switch").get_by_text("Ancient world").click()
            expect(year).to_have_text("27 BCE")
            page.locator(".year-caption button").last.click()
            expect(year).to_have_text("476")
            fits()

            tab("Art movements")
            expect(year).to_have_text("1886")
            movement = page.locator('.movement-gallery a[href="#topic?q=Impressionism"]')
            expect(movement).to_be_visible()
            assert movement.locator("img").evaluate("img => img.decode().then(() => img.naturalWidth > 0)")
            fits()
            movement.click()
            assert "art" in shelves("Impressionism")
            page.locator(".subject-trail").get_by_text("Categories", exact=True).click()

            tab("Indicators")
            comparisons = page.locator('[aria-label="Choose an indicator"] a')
            expect(comparisons.first).to_be_visible()
            assert comparisons.count() >= 11
            charts = page.locator(".category-explorer .plot-title strong")
            focus = page.get_by_label("Jump charts to")
            for comparison in comparisons.all():
                comparison.click()
                expect(comparison).to_have_attribute("aria-current", "true")
                n = {"Growth": 3, "Prices": 2, "Jobs & wages": 3, "Interest rates": 2, "Housing": 3,
                     "Trade": 2, "Industry": 2, "Public spending": 2, "Financial crises": 1,
                     "Climate": 2, "Health": 2}[comparison.inner_text()]
                expect(page.locator(".category-explorer .dataset-card")).to_have_count(n)
                expect(page.locator(".category-explorer .dataset-row")).to_have_count(3 - n)
                expect(charts).to_have_count(n)
                expect(focus).to_have_count(1)
                expect(charts).to_have_text([re.compile(focus.input_value())] * n)
                fits()
                if comparison.inner_text() == "Jobs & wages":
                    # January precedes the chart’s usual February 2020 reference point.
                    page.locator(".category-explorer .card-main").first.click()
                    expect(page.locator("dialog .comparison")).to_contain_text("Compare from Jan 2020")
                    page.get_by_role("button", name="Close dataset").click()
                    expect(page.get_by_role("dialog")).to_have_count(0)
            comparisons.filter(has_text="Growth").click()
            focus.select_option("1990")
            expect(charts).to_have_text(["1990"] * 3)
            page.locator(".category-explorer .card-main").first.click()
            expect(page.locator("dialog .plot-title strong")).to_have_text("1990")
            page.get_by_role("button", name="Close dataset").click()

            tab("People")
            page.get_by_label("Role", exact=True).select_option("Writer")
            page.get_by_label("Find a person").fill("Samuel Clemens")
            expect(page.locator(".name-list a")).to_have_count(1)
            expect(page.locator(".name-list a")).to_contain_text("Mark Twain")
            page.get_by_label("Role", exact=True).select_option("Artist")
            expect(page.locator(".index-summary")).to_contain_text("0 entries")
            page.get_by_role("button", name="Clear filters").click()
            expect(page.locator(".name-list a").first).to_be_visible()
            fits()

            tab("A–Z")
            page.get_by_label("Find a subject or shelf").fill("WWII")
            expect(page.locator('.name-list a[href="#topic?q=World+War+II"]')).to_be_visible()
            page.get_by_label("Find a subject or shelf").fill("")
            page.get_by_label("Entry type").select_option("Shelf")
            page.locator(".letter-filter").get_by_text("S", exact=True).click()
            expect(page.locator(".name-list")).to_contain_text("Science Fiction")
            expect(page.locator(".name-list")).not_to_contain_text("History")
            fits()

            tab("Formats")
            expect(page.locator(".media-index a")).to_have_count(5)
            fits()
            page.get_by_text("Interactive charts", exact=True).click()
            expect(page.locator(".browse .data-plot").first).to_be_visible()
            expect(page.locator('.dataset-modes').get_by_role("button", name="Interactive charts")).to_have_attribute("aria-pressed", "true")
            go("#categories")
            tab("Sources")
            expect(page.locator(".provider-section")).to_have_count(4)
            fits()
            page.locator(".provider-section").get_by_text("NOAA", exact=True).click()
            expect(page.locator(".browse .source-label").first).to_have_text("NOAA")
            fits()
            assert not errors, errors
            print(f"{len(subjects)} offline subjects passed mobile layout, shelves, explorers, indexes and source checks.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
