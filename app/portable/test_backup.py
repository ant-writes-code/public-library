"""Round-trip a backup between two browser profiles with the network disabled."""

import argparse
import json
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

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        expect.set_options(timeout=20_000)

        def new_profile(seed, width):
            context = browser.new_context(offline=True, service_workers="block",
                                          viewport={"width": width, "height": 795})
            context.route(target, lambda r: r.fulfill(content_type="text/html;charset=utf-8", body=html))
            context.on("request", lambda r: errors.append(r.url[:150])
                       if not r.url.startswith((target, "data:", "blob:")) else None)
            page = context.new_page()
            page.set_default_timeout(20_000)
            page.on("pageerror", lambda e: errors.append(str(e)[:200]))
            page.add_init_script(f"""if (!localStorage.getItem('seeded')) {{
              for (const [k,v] of Object.entries({json.dumps(seed)}))
                localStorage.setItem(k, typeof v === 'string' ? v : JSON.stringify(v))
              localStorage.setItem('seeded', 'yes')
            }}""")
            page.goto(target + "#saved", timeout=60_000)
            return page

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def choose(content):
            with page.expect_file_chooser() as fc:
                button("Choose backup").click()
            fc.value.set_files({"name": "Library-backup.json", "mimeType": "application/json",
                                "buffer": content if isinstance(content, bytes) else json.dumps(content).encode()})

        def fits():
            for element in page.locator("html, dialog[open]").all():
                assert element.evaluate("el => el.scrollWidth <= el.clientWidth + 1")

        try:
            old = "lvthe-fireside-chats-by-franklin-d-roosevelt"
            progress = [{"slug": "moon", "chapter": 2}]
            names = ("History", "history", "All saves", "x" * 39 + "📚 one", "x" * 39 + "📚 two")
            page = new_profile({
                "library.saved.v1": [old, "pg5767"],
                "library.saved.v1.lists": [{"name": name, "ids": [old]} for name in names],
                "library.collections.v1": {"saved": ["moon"], "recent": progress},
                "unrelated": "private",
            }, 1280)
            button("New list").click()
            page.get_by_label("List name", exact=True).fill("Empty shelf")
            button("Create list").click()
            button("Backup & restore").click()
            with page.expect_download() as download:
                button("Download backup").click()
            assert download.value.suggested_filename.startswith("Library-backup-")
            backup = json.loads(download.value.path().read_bytes())
            assert set(backup) == {"format", "version", "created", "ids", "lists", "recent"}
            assert backup["ids"] == ["pg5767", "collection:moon"]
            assert backup["lists"] == [
                {"name": "History", "ids": ["pg5767"]}, {"name": "history (2)", "ids": ["pg5767"]},
                {"name": "All saves (2)", "ids": ["pg5767"]}, {"name": "x" * 39, "ids": ["pg5767"]},
                {"name": "x" * 36 + " (2)", "ids": ["pg5767"]}, {"name": "Empty shelf", "ids": []},
            ]
            assert backup["recent"] == progress
            page.context.close()

            key = "library.saved.v2"
            original = {"ids": ["pg1342"], "lists": []}
            page = new_profile({key: original, "unrelated": "keep me"}, 320)
            expect(page.locator(".saved-item h3")).to_have_text("Pride and Prejudice")
            button("Backup & restore").click()
            fits()
            dialog = page.get_by_role("dialog")
            for bad in (
                b"{unreadable", {}, dict(backup, version=999), dict(backup, ids=["bad id"]),
                dict(backup, lists=[{"name": "Missing", "ids": ["pg11"]}]),
                dict(backup, lists=[{"name": "A", "ids": []}, {"name": "a", "ids": []}]),
                dict(backup, recent=[{"slug": "moon", "chapter": -1}]),
            ):
                choose(bad)
                expect(dialog.get_by_role("alert")).to_be_visible()
                expect(button("Restore backup")).to_have_count(0)
            choose(backup)
            expect(dialog).to_contain_text("2 items · 6 lists · 1 collection visited")
            fits()
            button("Cancel").click()
            assert page.evaluate("k => JSON.parse(localStorage.getItem(k))", key) == original

            # Reject a failed storage write without applying a partial restore.
            button("Backup & restore").click()
            choose(backup)
            page.evaluate("""() => {
              const save = Storage.prototype.setItem
              window.unblock = () => {Storage.prototype.setItem = save}
              Storage.prototype.setItem = () => {throw new Error('Quota exceeded')}
            }""")
            button("Restore backup").click()
            expect(dialog.get_by_role("alert")).to_contain_text("unchanged")
            assert page.evaluate("k => JSON.parse(localStorage.getItem(k))", key) == original
            expect(page.locator(".saved-item h3")).to_have_text("Pride and Prejudice")
            page.evaluate("window.unblock()")
            button("Restore backup").click()
            expect(dialog).to_have_count(0)
            expect(page.locator(".saved-item h3")).to_have_text(["Fireside Chats", "The Moon before we got there"])
            assert page.evaluate("localStorage.getItem('unrelated')") == "keep me"
            page.reload(timeout=60_000)
            picker = page.get_by_label("Saved list", exact=True)
            picker.select_option("Empty shelf")
            expect(page.locator(".saved-content")).to_contain_text("This list is empty")
            picker.select_option("History")
            expect(page.locator(".saved-item h3")).to_have_text("Fireside Chats")
            page.locator("nav a[href='#collections']").click()
            expect(page.locator(".guide-recent")).to_contain_text("Chapter 3 of 4")
            page.locator(".guide-recent a").click()
            expect(page.locator(".chapter").nth(2).locator("h2")).to_be_in_viewport()
            assert not errors, errors
            print("Offline backup, validation, failure recovery, progress and mobile checks passed.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
