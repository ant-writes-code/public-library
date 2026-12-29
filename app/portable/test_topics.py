"""Exercise topic searches and related works in the standalone library offline."""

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
        page.on("websocket", lambda ws: errors.append(ws.url[:160]))
        page.set_default_timeout(60_000)
        expect.set_options(timeout=60_000)
        search = page.get_by_role("textbox", name="Search library")
        guide = page.locator(".topic-guide")
        topic = guide.locator(".topic-title strong")
        books = page.locator("main .card:not(.video-card):not(.dataset-card)")

        def follow(name):
            guide.get_by_role("button", name=name, exact=True).click()
            expect(search).to_have_value(name)
            expect(topic).to_have_text(name)

        try:
            page.goto(target)
            search.fill("WW2")
            expect(topic).to_have_text("World War II")
            pearl_harbor = books.get_by_role("heading", name="Infamous Day: Marines at Pearl Harbor")
            expect(pearl_harbor).to_be_visible()
            expect(books.get_by_role("heading", name="The war against Japan: Pictorial record")).to_be_visible()

            guide.get_by_role("button", name="Search as keywords").click()
            restore = page.get_by_role("button", name="Use topic search")
            expect(restore).to_be_visible()
            expect(search).to_have_value("WW2")
            expect(pearl_harbor).to_have_count(0)
            expect(page.locator("main .empty, main .card").first).to_be_visible()
            restore.click()
            expect(topic).to_have_text("World War II")
            expect(pearl_harbor).to_be_visible()

            search.fill("Obama presidency")
            expect(topic).to_have_text("Barack Obama")
            expect(books.get_by_role("heading", name="State of the Union Addresses of Barack Obama")).to_be_visible()
            follow("Joe Biden")
            expect(page.locator("main .video-card").filter(has_text="James Webb Space Telescope")).to_be_visible()

            search.fill("Impressionism")
            expect(topic).to_have_text("Impressionism")
            follow("Claude Monet")
            expect(books.get_by_role("heading", name="Claude Monet", exact=True)).to_be_visible()

            page.set_viewport_size({"width": 390, "height": 830})
            search.fill("South Korea")
            expect(topic).to_have_text("South Korea")
            gdp = page.locator("main .dataset-card").filter(
                has_text=re.compile(r"Real GDP per capita in (South Korea|Republic of Korea)", re.I)
            )
            expect(gdp.locator(".data-plot svg")).to_be_visible()
            expect(gdp.get_by_role("slider")).to_be_enabled()
            for element in (page.locator("html"), guide):
                if element.evaluate("el => el.scrollWidth > el.clientWidth + 1"):
                    raise AssertionError("Topic results overflow on a phone")
            if errors:
                raise AssertionError(errors)
            print("Passed offline topic searches, keyword override, related topics and mobile chart checks.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
