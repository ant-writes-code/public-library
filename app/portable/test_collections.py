"""Check the embedded collections in an offline browser with no local server."""

import argparse
from pathlib import Path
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

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def go(href):
            page.evaluate("hash => location.hash = hash", href)

        def fits():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url

        try:
            page.goto(target + "#collections", timeout=60_000)
            feature = page.locator(".spotlight h2")
            expect(feature).to_have_text("The Moon before we got there")
            button("Next collection").click()
            expect(feature).to_have_text("How to live a good life")
            button("Previous collection").click()
            expect(feature).to_have_text("The Moon before we got there")
            tiles = page.locator(".guide-grid a")
            expect(tiles).to_have_count(4)
            old = tiles.all_text_contents()
            button("Shuffle").click()
            expect(tiles).not_to_have_text(old)

            page.locator(".guide-tabs").get_by_text("Discover").click()
            expect(tiles).to_have_count(20)
            page.get_by_label("Time to explore").select_option("short")
            expect(tiles).to_have_count(5)
            page.get_by_text("Learn", exact=True).click()
            expect(tiles).to_have_count(20)
            page.get_by_label("Collection subject").select_option("History")
            expect(tiles).to_have_count(6)
            tiles.filter(has_text="The Great Depression").click()
            expect(page.locator(".chapter")).to_have_count(5)
            expect(page.locator(".guide-chart")).to_have_count(4)
            expect(page.locator(".guide-link")).to_have_count(2)
            button("Save collection").click()
            button("Start here").click()
            page.locator("#nber-m11025a .dataset-info").click()
            expect(page.locator("dialog .data-plot")).to_have_count(0)
            expect(page.locator('dialog a[href$="/m11025a.db"]')).to_be_visible()
            button("Close dataset").click()
            first = page.locator("#noaa-pcp-ok-ks-tx")
            expect(first.locator(".plot-title strong")).to_have_text("1936")
            first.get_by_role("slider").press("ArrowRight")
            first.get_by_text("Explore chart").click()
            expect(page.locator("dialog .plot-title strong")).to_have_text("1937")
            button("Close dataset").click()
            page.locator("aside li button").nth(2).click()
            expect(page.locator("aside [aria-current]")).to_contain_text("A voice")
            page.locator("#pg5767 .view").click()
            expect(page.locator("dialog h2")).to_have_text("Fireside Chats")
            button("Audiobooks (1)").click()
            expect(page.locator('dialog a[href*="librivox.org/"]')).to_be_visible()
            button("Close book").click()
            page.locator("nav a[href='#saved']").click()
            expect(page.locator("main h1")).to_have_text("Saved")
            page.reload(timeout=60_000)
            expect(page.locator(".saved-guides")).to_contain_text("The Great Depression")
            page.locator("nav a[href='#collections']").click()
            expect(page.locator(".guide-recent")).to_contain_text("Chapter 3 of 5")
            page.locator(".guide-recent a").first.click()
            expect(page.locator(".chapter").nth(2).locator("h2")).to_be_in_viewport()
            page.locator("aside a.view").click()
            expect(page.locator(".matching-guide")).to_contain_text("The Great Depression")
            page.locator(".matching-guide").click()
            button("Collection saved").click()
            page.locator(".back").click()
            button("Surprise me").click()
            expect(page.locator(".guide h1")).not_to_have_text("The Great Depression")
            page.locator(".back").click()
            button("Clear history").click()
            expect(page.locator(".guide-recent")).to_have_count(0)

            page.set_viewport_size({"width": 360, "height": 780})
            page.locator(".guide-tabs").get_by_text("All 40").click()
            expect(tiles).to_have_count(40)
            fits()
            entries = tiles.evaluate_all("els => els.map(a => [a.hash, a.querySelector('h3').textContent])")
            for href, title in entries:
                go(href)
                expect(page.locator(".guide h1")).to_have_text(title)
                expect(page.locator(".guide-image img")).to_be_visible()
                assert page.locator(".guide-image img").evaluate("img => img.decode().then(() => img.naturalWidth>0)")
                fits()
                expect(page.locator(".guide-recommendation")).to_be_visible()
                chapters = page.locator(".guide-story .chapter")
                count = chapters.count()
                assert count >= 2
                labels = chapters.locator(":scope > .guide-label").all_text_contents()
                assert len(labels) == count
                for n, label in enumerate(labels, 1):
                    assert label.split(" · ")[0] == f"Chapter {n} of {count}", (title, label)
                expect(chapters.last.locator(".guide-prompt")).to_be_visible()
                assert page.locator(".guide > .shelf a").count() >= 2
            go("#collection?list=cold-war")
            page.locator(".guide-recommendation").click()
            expect(page.locator("#ia-1962-10-25_The_Cuban_Crisis")).to_be_in_viewport()
            expect(page.locator("#owid-5534")).to_contain_text("1962")
            expect(page.locator("#owid-5534 .dataset-info")).to_be_visible()
            page.locator(".guide > .shelf .guide-tile").first.click()
            expect(page.locator(".guide h1")).to_have_text("The Space Race")
            expect(page.locator(".guide h1")).to_be_in_viewport()
            assert not errors, errors
            print("40 offline guides passed mobile layout, covers, filters, chart, recommendation, search and resume checks.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
