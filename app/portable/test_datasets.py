"""Exercise the standalone dataset UI without making external requests."""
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
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(offline=True, service_workers="block")
        page.on("pageerror", lambda err: errors.append(str(err)[:200]))
        page.on("request", lambda r: errors.append(r.url[:100]) if r.url.split('#')[0] != target
                and not r.url.startswith(("data:", "blob:")) else None)
        page.route(target, lambda r: r.fulfill(content_type="text/html;charset=utf-8", body=html))
        page.set_default_timeout(60_000)
        expect.set_options(timeout=60_000)
        page.goto(target)
        search = page.get_by_role("textbox", name="Search library")
        dialog = page.get_by_role("dialog")
        cards = page.locator("main .dataset-card")
        try:
            page.get_by_role("button", name="Datasets", exact=True).click()
            rows = page.locator("main .dataset-row")
            modes = page.locator(".dataset-modes")
            expect(cards).to_have_count(6)
            expect(rows).to_have_count(6)
            expect(cards.locator(".data-plot")).to_have_count(6)
            year = page.get_by_label("Coverage year")
            year.press_sequentially("2020", delay=80)
            expect(year).to_have_value("2020")
            page.evaluate("history.back()")
            expect(year).to_have_value("")
            expect(cards).to_have_count(6)
            page.locator(".dataset-heading").first.get_by_role("button", name="View all 416").click()
            expect(cards).to_have_count(24)
            expect(rows).to_have_count(0)
            modes.get_by_text("More datasets").click()
            expect(rows).to_have_count(24)
            expect(cards).to_have_count(0)
            page.get_by_role("button", name="Next page").click()
            expect(page.locator(".pages")).to_contain_text("25–48")
            # Change both controls in one browser task, before the first hashchange.
            modes.get_by_text("Overview").evaluate("""button => {
                button.click()
                const source = document.querySelector('select[aria-label="Source"]')
                source.value = 'NBER Macrohistory'
                source.dispatchEvent(new Event('change', {bubbles:true}))
            }""")
            expect(modes.get_by_text("Overview")).to_have_attribute("aria-pressed", "true")
            expect(page.get_by_label("Source", exact=True)).to_have_value("NBER Macrohistory")
            expect(rows).to_have_count(6)
            expect(cards).to_have_count(0)
            modes.get_by_text("Interactive charts").click()
            expect(page.get_by_text("No matching charts")).to_be_visible()
            page.get_by_role("button", name="Search all datasets").click()
            expect(rows).to_have_count(6)
            page.get_by_label("Source", exact=True).select_option("")
            expect(cards).to_have_count(6)
            page.get_by_role("button", name="Great Depression", exact=True).click()
            expect(page.locator(".format-group")).to_have_count(4)
            expect(cards).to_have_count(3)
            expect(rows).to_have_count(3)
            stocks = rows.filter(has_text="stock prices")
            expect(stocks.get_by_role("link")).to_have_attribute("href", re.compile(r"/m11025a\.db$"))
            stocks.locator(".save").click()
            stocks.locator(".dataset-info").click()
            expect(dialog.locator(".data-plot")).to_have_count(0)
            expect(dialog.locator("a.primary")).to_have_attribute("href", re.compile(r"/m11025a\.db$"))
            expect(dialog.locator(".data-context")).to_contain_text("Great Depression")
            expect(dialog.get_by_role("link", name="Open dataset")).to_have_attribute("target", "_blank")
            dialog.get_by_role("button", name="Close dataset").click()

            gdp = cards.filter(has_text="Who recovered first")
            gdp.get_by_role("slider").press("ArrowRight")
            expect(gdp.locator(".plot-title")).to_contain_text("1934")
            gdp.locator(".view-data").click()
            expect(dialog.locator(".plot-title")).to_contain_text("1934")
            expect(dialog.locator(".observations")).to_contain_text("1.9%")
            dialog.get_by_role("button", name="Clear comparison").click()
            dialog.get_by_role("button", name="Compare from 1934").click()
            dialog.get_by_role("slider").press("End")
            expect(dialog.locator(".comparison")).to_contain_text("1934")
            expect(dialog.locator(".plot-title")).to_contain_text("1939")
            expect(dialog.get_by_role("slider")).to_have_attribute("aria-valuetext", re.compile("1939"))
            dialog.get_by_role("slider").press("Home")
            expect(dialog.locator(".comparison")).to_contain_text("Compared with 1934")
            dialog.get_by_role("slider").press("End")
            dialog.locator(".data-table summary").press("Enter")
            page.keyboard.press("Tab")
            expect(dialog.get_by_role("region", name="Scrollable observations")).to_be_focused()
            expect(dialog.get_by_role("table")).to_have_accessible_name(re.compile("Values in "))
            expect(dialog.get_by_role("rowheader")).to_have_count(11)
            expect(dialog.locator("tbody tr")).to_have_count(11)
            dialog.get_by_role("button", name="Save dataset", exact=False).click()
            dialog.get_by_role("button", name="Close dataset").click()

            page.get_by_role("button", name="Datasets", exact=True).click()
            page.get_by_label("Source", exact=True).select_option("NOAA")
            page.get_by_label("Geography").select_option("Oklahoma")
            page.get_by_label("Frequency").select_option("Annual")
            page.get_by_label("Coverage year").fill("1936")
            modes.get_by_text("Interactive charts").click()
            search.fill("Oklahoma rainfall 1936")
            expect(cards).to_have_count(1)
            expect(cards.locator(".observations")).to_contain_text("22.77")
            page.set_viewport_size(dict(width=390, height=830))
            cards.locator(".card-main").click()
            expect(dialog.locator(".plot-title")).to_contain_text("1936")
            expect(dialog.locator("a.primary")).to_have_attribute("target", "_blank")
            if page.evaluate("""() => [document.documentElement,document.querySelector('dialog')]
                               .some(el => el.scrollWidth > el.clientWidth+1)"""):
                raise AssertionError("Dataset results overflow on a phone")
            dialog.get_by_role("button", name="Close dataset").click()
            page.get_by_role("link", name="Saved").click()
            page.reload()
            expect(stocks).to_have_count(1)
            expect(stocks.get_by_role("button", name="Manage lists")).to_be_visible()
            expect(gdp).to_have_count(1)
            expect(gdp.get_by_role("button", name="Remove from saved")).to_be_visible()
            assert not errors, errors
            print("Passed offline dataset previews, comparisons, grouping, filters, external links, mobile and saves.")
        finally:
            if errors:
                print(errors)
            browser.close()


if __name__ == "__main__":
    main()
