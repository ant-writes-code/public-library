"""Exercise file preview, progress and recovery using the standalone HTML."""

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
    url = 'http://localhost/Library.html'
    errors = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        expect.set_options(timeout=30_000)

        def open_page(*, scripts=True, policy='', init=''):
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                    offline=True, service_workers="block", java_script_enabled=scripts)
            headers = {"Content-Security-Policy": policy} if policy else {}
            page.route(url, lambda route: route.fulfill(body=html, headers=headers,
                                                        content_type='text/html;charset=utf-8'))
            page.on('pageerror', lambda error: errors.append(str(error)[:160]))
            page.on('request', lambda r: errors.append(r.url[:120])
                    if r.url != url and not r.url.startswith(('blob:', 'data:')) else None)
            if init:
                page.clock.install()
                page.add_init_script(init)
            page.goto(url, timeout=60_000)
            return page

        # Previewers may block scripts while also suppressing <noscript>.
        for page in (open_page(scripts=False), open_page(policy="script-src 'none'")):
            help_text = page.locator('#preview-help')
            expect(help_text).to_be_visible()
            expect(help_text).to_contain_text("phone, tablet or computer")
            expect(help_text).to_contain_text("Open Library")
            expect(help_text.get_by_role('link')).to_have_attribute(
                'href', 'https://ant-writes-code.github.io/public-library/')
            expect(page.get_by_role('progressbar')).to_have_count(0)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.close()

        # Hold the worker at known stages, then simulate a silent failure.
        page = open_page(init="""window.Worker = class {
          postMessage({total}) { window.report = n => this.onmessage({data:{progress: total*n}}) }
          terminate() {}
        }""")
        expect(page.locator('.card-main').first).to_be_visible()
        panel = page.locator('#catalog-progress')
        page.evaluate("report(0.5)")
        expect(panel).to_contain_text("50%")
        assert panel.locator('progress').evaluate('el => el.position') == .5
        page.clock.fast_forward(20_000)
        page.evaluate("report(1)")
        page.clock.fast_forward(15_000)
        expect(panel).to_be_visible()
        expect(panel).to_contain_text("Preparing search")
        page.clock.fast_forward(16_000)
        expect(panel).to_be_hidden()
        expect(page.locator('#catalog-error a')).to_be_visible()
        page.close()

        page = open_page(policy="worker-src 'none'")
        expect(page.locator('#catalog-error')).to_be_visible()
        expect(page.locator('#catalog-progress')).to_be_hidden()
        page.close()
        browser.close()

    assert not errors, errors
    print("Script-free preview, startup progress, timeout and blocked worker recovery passed.")


if __name__ == '__main__':
    main()
