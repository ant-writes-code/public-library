"""Exercise Saved and list management in the portable library without a network."""

import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright


# Reproduce an older library with a full first page and mixed formats beyond it.
# The old recording and the current edition should resolve to one saved work.
SEED = """
if (!localStorage.getItem('seeded')) {
  const key = 'library.saved.v1'
  const recording = 'lvthe-fireside-chats-by-franklin-d-roosevelt'
  const books = [100, 1259, 5197, 2160, 6761, 16328, 4085, 1080, 1952, 7290,
    3207, 6271, 2591, 36034, 3206, 20228, 7370, 3296, 52205, 27673, 45304,
    72679, 2148, 15399].map(n => 'pg' + n)
  localStorage.setItem(key, JSON.stringify([...books, recording, 'pg5767',
    'course-yale-econ-252', 'fred-cpiaucns', 'met-435844', 'pg1342']))
  localStorage.setItem(key + '.lists', JSON.stringify([{name:'Presidents', ids:[recording]}]))
  localStorage.setItem('library.collections.v1', JSON.stringify({saved:['moon'], recent:[]}))
  localStorage.setItem('seeded', '1')
}
"""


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
        page.add_init_script(SEED)
        page.on("pageerror", lambda err: errors.append(str(err)[:300]))
        page.on("websocket", lambda ws: errors.append(ws.url[:160]))
        page.set_default_timeout(20_000)
        expect.set_options(timeout=20_000)

        def fits():
            for el in page.locator("html, dialog[open]").all():
                assert el.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), page.url

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        items = page.locator(".saved-item")
        dialog = page.get_by_role("dialog")
        name = dialog.get_by_label("List name", exact=True)
        search = page.get_by_label("Search saved items", exact=True)
        media = page.get_by_label("Saved format", exact=True)
        sort = page.get_by_label("Sort saved items", exact=True)
        current = page.locator(".saved-current h2")
        book = "Pride and Prejudice"
        guide = "The Moon before we got there"

        def item(title):
            return items.filter(has=page.get_by_role("heading", name=title, exact=True))

        def organize(title):
            search.fill(title)
            item(title).locator(".organize").click()
            dialog.get_by_role("checkbox", name="Summer picks", exact=True).check()
            button("Done").click()
            expect(dialog).to_have_count(0)
            search.fill("")

        try:
            page.goto(target + "#saved", timeout=60_000)
            expect(page.locator("main h1")).to_have_text("Saved")
            expect(items).to_have_count(24)
            button("Next").click()
            expect(items).to_have_count(6)
            button("Previous").click()
            expect(items).to_have_count(24)

            # Filter the entire set, including works beyond the visible page.
            search.fill("jane austen")
            expect(items).to_have_count(1)
            expect(item(book)).to_be_visible()
            media.select_option("art")
            expect(items).to_have_count(0)
            button("Clear filters").click()
            expect(search).to_have_value("")
            expect(items).to_have_count(24)
            for value, title in [
                ("video", "Financial Markets"), ("dataset", "US consumer prices from 1913 to 1945"),
                ("art", "The Musicians"), ("collection", guide),
            ]:
                media.select_option(value)
                expect(items).to_have_count(1)
                expect(item(title)).to_be_visible()
            media.select_option("audio")
            expect(items).to_have_count(2)
            sort.select_option("title")
            expect(items.locator("h3")).to_have_text(["Fireside Chats", book])
            sort.select_option("oldest")
            expect(items.locator("h3")).to_have_text([book, "Fireside Chats"])
            media.select_option("ebook")
            expect(items).to_have_count(24)
            button("Clear filters").click()

            # The old recording ID was also used inside a list.
            button("Presidents").click()
            expect(items).to_have_count(1)
            expect(item("Fireside Chats")).to_be_visible()
            button("Not in a list").click()
            search.fill("Fireside Chats")
            expect(items).to_have_count(0)
            search.fill(book)
            expect(item(book)).to_be_visible()
            search.fill("")
            button("All saves").click()

            # Create a list before adding anything and verify the empty list survives reload.
            button("New list").click()
            name.fill("   ")
            expect(button("Create list")).to_be_disabled()
            name.fill(" presidents ")
            expect(button("Create list")).to_be_disabled()
            name.fill(" Reading ")
            button("Create list").click()
            expect(current).to_have_text("Reading")
            expect(items).to_have_count(0)
            page.reload(timeout=60_000)
            button("Reading").click()
            button("Rename").click()
            expect(name).to_have_value("Reading")
            page.keyboard.press("Escape")
            expect(button("Rename")).to_be_focused()
            button("Rename").press("Enter")
            name.fill("Presidents")
            expect(button("Save changes")).to_be_disabled()
            name.fill("Summer picks")
            button("Save changes").click()
            expect(current).to_have_text("Summer picks")
            expect(button("Reading")).to_have_count(0)
            button("Add saved items").click()
            dialog.get_by_label("Search saved items").fill("Markets")
            dialog.get_by_role("checkbox", name="Financial Markets").check()
            dialog.get_by_label("Search saved items").fill("Musicians")
            dialog.get_by_role("checkbox", name="The Musicians").check()
            button("Done").click()
            expect(item("Financial Markets")).to_be_visible()
            expect(item("The Musicians")).to_be_visible()
            button("Manage items").click()
            dialog.get_by_role("checkbox", name="Financial Markets").uncheck()
            dialog.get_by_role("checkbox", name="The Musicians").uncheck()
            button("Done").click()
            expect(items).to_have_count(0)
            expect(current).to_have_text("Summer picks")
            button("All saves").click()

            # Organize either kind of save without opening its details.
            organize(book)
            organize(guide)
            button("Summer picks").click()
            expect(items).to_have_count(2)
            expect(item(book)).to_be_visible()
            expect(item(guide)).to_be_visible()
            button("Remove from list · " + book).click()
            expect(items).to_have_count(1)
            expect(item(guide)).to_be_visible()
            button("Undo").click()
            expect(item(book)).to_be_visible()
            button("Remove from saved · " + book).click()
            expect(items).to_have_count(1)
            button("Undo").click()
            expect(item(book)).to_be_visible()
            button("Remove from list · " + book).click()
            button("Not in a list").click()
            search.fill(book)
            expect(item(book)).to_be_visible()
            search.fill("")

            # Deletion is explicit and affects only the list, even on a small screen.
            page.set_viewport_size({"width": 360, "height": 780})
            page.reload(timeout=60_000)
            picker = page.get_by_label("Saved list", exact=True)
            button("Grid view").click()
            expect(page.locator(".saved-grid .saved-item")).to_have_count(24)
            fits()
            picker.select_option("Summer picks")
            expect(current).to_have_text("Summer picks")
            expect(items).to_have_count(1)
            expect(item(guide)).to_be_visible()
            fits()
            button("Delete").click()
            fits()
            button("Cancel").click()
            expect(item(guide)).to_be_visible()
            button("Delete").click()
            button("Delete list").click()
            expect(picker.locator("option[value='Summer picks']")).to_have_count(0)
            button("Undo").click()
            picker.select_option("Summer picks")
            expect(item(guide)).to_be_visible()
            button("Delete").click()
            button("Delete list").click()
            picker.select_option("")
            media.select_option("collection")
            expect(item(guide)).to_be_visible()
            button("Clear filters").click()
            search.fill(book)
            expect(item(book)).to_be_visible()
            button("Remove from saved · " + book).click()
            button("Undo").click()
            expect(item(book)).to_be_visible()
            fits()
            page.reload(timeout=60_000)
            expect(picker).to_be_visible()
            expect(picker.locator("option[value='Summer picks']")).to_have_count(0)
            picker.select_option("Presidents")
            expect(item("Fireside Chats")).to_be_visible()
            picker.select_option("")
            search.fill(book)
            expect(item(book)).to_be_visible()
            fits()

            # A new list created from an unsaved work also bookmarks that work.
            title = "Sense and Sensibility"
            page.get_by_role("link", name="Home", exact=True).click()
            page.get_by_label("Search library", exact=True).fill(title)
            page.locator(".browse").get_by_role("heading", name=title, exact=True).first.click()
            dialog.locator(".save").click()
            button("Add to list").click()
            expect(page.locator(".saves-dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator(".saves-dialog")).to_have_count(0)
            expect(dialog).to_be_visible()
            dialog.locator(".save").click()
            button("My lists").click()
            page.get_by_label("New list name", exact=True).fill("Austen")
            button("Create & add").click()
            expect(page.get_by_role("checkbox", name="Austen", exact=True)).to_be_checked()
            fits()
            button("Done").click()
            expect(dialog.get_by_role("button", name="Remove from saved · " + title, exact=True)).to_be_visible()
            button("Close book").click()
            page.locator("nav a[href='#saved']").click()
            picker.select_option("Austen")
            expect(items).to_have_count(1)
            expect(item(title)).to_be_visible()
            # Retired series survive as external bookmarks, with no provider export in the catalog.
            page.evaluate("""() => localStorage.setItem('library.saved.v2',
                JSON.stringify({ids:['fred-ipmine'], lists:[]}))""")
            page.reload(timeout=60_000)
            media.select_option("dataset")
            legacy = page.locator(".saved-page .dataset-row")
            expect(legacy.get_by_role("link")).to_have_attribute(
                "href", "https://fred.stlouisfed.org/series/IPMINE")
            expect(legacy.get_by_role("button", name="Manage lists")).to_be_visible()
            fits()
            assert not errors, errors
            print("Saved passed offline filtering, list editing, reload and mobile checks.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
