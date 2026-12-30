"""Check a locally packaged landing page offline, including download bytes."""
from argparse import ArgumentParser
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
from playwright.sync_api import expect, sync_playwright

def check_site(site, shots=None):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=site)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            run(site, shots, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
            thread.join()


def run(site, shots, host):
    bad = []
    catalog_requests = []

    def request(route):
        if route.request.url.startswith(host):
            if route.request.url == host + "Library.html":
                catalog_requests.append(route.request.url)
            return route.continue_()
        bad.append(route.request.url)
        route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(accept_downloads=True, service_workers="block", has_touch=True,
                                viewport={"width":1440,"height":948})
        page.route("**/*", request)
        page.on("pageerror", lambda error: bad.append(str(error)[:120]))
        page.goto(host + "index.html")
        page.evaluate("document.fonts.ready")
        launch = page.locator(".hero").get_by_role("link", name="Open Library", exact=True)
        expect(launch).to_have_attribute("href", "Library.html")
        assert launch.get_attribute("download") is None
        expect(page.locator(".hero")).not_to_contain_text("Safari")
        toggle = page.locator(".download-toggle")
        downloads = page.locator("#downloads")
        for width in (1440, 960, 810, 800, 540, 390, 320):
            page.set_viewport_size({"width":width,"height":948})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            expect(launch).to_be_in_viewport()
            expect(toggle).to_be_visible(visible=width <= 800)
            expect(downloads).to_be_visible(visible=width > 800)
            if shots and width in (1440, 390):
                page.screenshot(path=shots / f"site-{width}.jpg", full_page=True, quality=90)
        assert not catalog_requests, "The landing page should not preload the catalog"
        toggle.tap()
        expect(toggle).to_have_attribute("aria-expanded", "true")
        expect(downloads).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        toggle.press("Enter")
        expect(downloads).to_be_hidden()
        page.set_viewport_size({"width":1280,"height":850})
        expect(downloads).to_be_visible()
        topics = page.locator("#tour").get_by_role("heading", level=3)
        expect(topics).to_have_count(2)
        for choice, image, other in (("Collections", "moon", "home"), ("Home", "home", "moon")):
            button = page.get_by_role("button", name=choice)
            button.press("Enter")
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator(f"#{image} img")).to_be_visible()
            expect(page.locator(f"#{other}")).to_be_hidden()
            expect(topics).to_have_count(2)
        expect(page.locator("#faq details[open] summary")).to_have_text("What sources are included?")
        browser_help = page.locator("#faq details").filter(has_text="Do I need to download")
        expect(browser_help).to_contain_text("phone, tablet or computer")
        expect(browser_help.locator('a[href="Library.html"]')).to_have_count(1)
        for item in page.locator("#faq details").all():
            question = item.locator("summary")
            answer = item.locator("p").first
            if not item.evaluate("el => el.open"):
                question.press("Space")
            expect(answer).to_be_visible()
            question.press("Space")
            expect(answer).to_be_hidden()
        for link in page.locator("a[href]").all():
            dest = link.get_attribute("href")
            if dest.startswith("#"):
                expect(page.locator(dest)).to_have_count(1)
            elif not dest.startswith("https://"):
                assert (site / dest).is_file(), dest
        for name in ("Library.html", "Library.zip", "SHA256SUMS"):
            with page.expect_download() as event:
                page.locator(f'a[download][href="{name}"]').click()
            item = event.value
            assert item.suggested_filename == name
            assert item.path().read_bytes() == (site / name).read_bytes()
        page.set_viewport_size({"width":390,"height":844})
        expect(downloads).to_be_hidden()
        launch.tap()
        expect(page).to_have_url(host + "Library.html", timeout=30_000)
        expect(page.locator(".card-main").first).to_be_visible(timeout=30_000)
        page.get_by_role("textbox", name="Search library").fill("Pride and Prejudice")
        expect(page.locator(".browse .card-main h3").first).to_have_text("Pride and Prejudice", timeout=30_000)
        page.set_viewport_size({"width":1280,"height":850})
        expect(page.locator(".browse .card-main h3").first).to_have_text("Pride and Prejudice")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
    assert not bad, bad
    print("Local tour, narrow layouts, FAQ, three downloads and phone browser search passed.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=Path)
    check_site(Path(__file__).resolve().parents[1] / "dist/site", parser.parse_args().shots)
