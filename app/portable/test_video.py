"""Check cross-format discovery, video links and saved works offline in Chromium."""

import argparse
import shutil
from pathlib import Path
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="path to the generated Library.html")
    parser.add_argument("--chromium", default=shutil.which("chromium"), help="Chromium executable")
    args = parser.parse_args()
    from playwright.sync_api import expect, sync_playwright

    target = "http://localhost/Library.html"
    html = args.html.read_bytes()
    errors = []

    def check_request(request):
        url = request.url.split("#", 1)[0]
        if url != target and urlsplit(url).scheme not in ("blob", "data"):
            errors.append(f"Unexpected request {url[:160]}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        context = browser.new_context(
            offline=True, service_workers="block", viewport={"width": 1280, "height": 860}
        )
        context.route(target, lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=html))
        context.on("request", check_request)
        page = context.new_page()
        page.set_default_timeout(60_000)
        expect.set_options(timeout=60_000)
        page.on("pageerror", lambda err: errors.append(str(err)[:300]))
        page.on("websocket", lambda ws: errors.append(ws.url[:160]))
        dialog = page.get_by_role("dialog")
        search = page.get_by_role("textbox", name="Search library")
        video = page.get_by_role("button", name="Video", exact=True)

        def card(title):
            return page.locator("main .video-card .card-main").filter(
                has=page.get_by_role("heading", name=title, exact=True)
            )

        def check_link(href):
            link = dialog.locator(f'a[href="{href}"]')
            expect(link).to_be_visible()
            expect(link).to_have_attribute("target", "_blank")

        def fits_mobile():
            for selector in ("html", "dialog[open]"):
                for element in page.locator(selector).all():
                    overflow = element.evaluate("(el) => el.scrollWidth - el.clientWidth")
                    if overflow > 1:
                        raise AssertionError(f"{selector} overflows by {overflow} pixels")

        try:
            page.goto(target)
            if page.evaluate("navigator.onLine"):
                raise AssertionError("Expected offline mode")
            video.click()
            expect(video).to_have_attribute("aria-pressed", "true")
            expect(page.locator(".browse .video-card").first).to_be_visible()

            # The cross-format shortcut should reset the current Video filter.
            page.get_by_role("button", name="Great Depression", exact=True).click()
            expect(search).to_have_value("Great Depression")
            groups = page.locator(".format-group")
            expect(groups).to_have_count(4)
            for title, selector in (("Video", ".video-card"), ("Books & audiobooks", ".card:not(.video-card)")):
                group = groups.filter(has=page.get_by_role("heading", name=title, exact=True))
                expect(group.locator(selector).first).to_be_visible()

            for title in ("Financial Markets", "My Man Godfrey", "The Plow That Broke the Plains"):
                expect(card(title)).to_be_visible()
            expect(groups.get_by_role("heading", name="Fireside Chats", exact=True)).to_have_count(1)
            video.click()
            page.get_by_label("Video type", exact=True).select_option("Course")
            expect(page.get_by_label("Readers", exact=True)).to_have_count(0)
            expect(card("Financial Markets")).to_be_visible()
            expect(card("The River")).to_have_count(0)
            card("Financial Markets").click()
            expect(dialog.locator("h2")).to_have_text("Financial Markets")
            first = dialog.locator(".version").first
            expect(first).to_contain_text("Open Yale Courses")
            expect(first).to_contain_text("Great Depression")
            lecture = "https://www.youtube.com/watch?v=0ZLNbxWH8Lc"
            expect(first.locator("a")).to_have_attribute("href", lecture)
            expect(first.locator("a")).to_have_text("YouTube")
            check_link(lecture)
            dialog.get_by_role("button", name="Save video · Financial Markets").click()
            dialog.get_by_role("button", name="Close video").click()
            page.get_by_role("link", name="Saved").click()
            expect(page.locator("main h1")).to_have_text("Saved")
            page.reload()
            expect(card("Financial Markets")).to_be_visible()
            expect(page.get_by_role("button", name="Remove from saved · Financial Markets")).to_be_visible()

            # A saved recording from a previous version should follow the merged work.
            page.evaluate("""() => {
                localStorage.removeItem("library.saved.v2")
                const key = "library.saved.v1"
                const old = "lvthe-fireside-chats-by-franklin-d-roosevelt"
                localStorage.setItem(key, JSON.stringify([old, "pg5767"]))
                localStorage.setItem(key+".lists", JSON.stringify([{name:"FDR", ids:[old]}]))
            }""")
            page.reload()
            expect(page.locator("main .card")).to_have_count(1)
            page.get_by_role("button", name="FDR", exact=True).click()
            page.get_by_role("heading", name="Fireside Chats", exact=True).click()
            check_link("https://www.gutenberg.org/ebooks/5767")
            dialog.get_by_role("button", name="Audiobooks (1)").click()
            check_link("https://librivox.org/the-fireside-chats-by-franklin-d-roosevelt/")
            dialog.get_by_role("button", name="Close book").click()
            page.set_viewport_size({"width": 390, "height": 810})
            page.get_by_role("link", name="Home", exact=True).click()
            video.click()
            search.fill("The River")
            page.get_by_label("Source", exact=True).select_option("Library of Congress")
            expect(card("The River")).to_have_count(1)
            fits_mobile()
            card("The River").click()
            expect(dialog.locator("h2")).to_have_text("The River")
            expect(dialog.locator(".version").first).to_contain_text("Library of Congress")
            check_link("https://www.loc.gov/item/2007640253/")
            check_link("https://archive.org/details/79074TheRiver_201601")
            expect(page.locator("iframe, video, audio")).to_have_count(0)
            fits_mobile()

            # Exercise untrusted metadata in memory, without following any links.
            dialog.get_by_role("button", name="Close video").click()
            expect(dialog).to_have_count(0)
            page.evaluate("""() => {
                const library = window.portableLibrary
                const query = library.query
                library.query = async (path, signal) => {
                    const work = await query(path, signal)
                    if (!path.startsWith('/api/book?')) return work
                    const urls = [
                        'https://archive.org/details/youtube.com',
                        'https://youtube.com.example.org/',
                        'https://user@www.youtube.com/', 'https://archive.org:8443/',
                        'http://www.youtube.com/', 'invalid'
                    ]
                    return {...work, wikipedia: 'data:,invalid',
                        videos: urls.map(url => ({...work.videos[0], url}))}
                }
            }""")
            card("The River").click()
            expect(dialog.locator(".version")).to_have_count(6)
            links = dialog.locator(".version a")
            expect(links).to_have_text(["View source", "View source"])
            expect(links.first).to_have_attribute("href", "https://archive.org/details/youtube.com")
            expect(links.last).to_have_attribute("href", "https://youtube.com.example.org/")
            expect(dialog.get_by_role("link", name="Wikipedia")).to_have_count(0)
            if errors:
                raise AssertionError(errors)
            print("Passed offline mixed search, course filtering, lecture, save/reload, provider and mobile checks.")
        finally:
            if errors:
                print("Browser errors:", errors)
            browser.close()


if __name__ == "__main__":
    main()
