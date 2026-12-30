# Releasing Library

[Library.html](../Library.html) at the top level is the snapshot linked in the README. Anyone with access to the repository can download it, including before a GitHub Release exists. The code, build tools and data live in [app/](../app/). Keep the full checkout together because the build embeds the project license and [credits](ATTRIBUTION.md).

## Refresh the README download

1. Open a terminal in `app/`. Install dependencies with `npm ci`.
2. Run `npm run snapshot`. It rebuilds the app, checks the public dataset profile, verifies the HTML and ZIP, then updates the top-level `Library.html`. The standard `npm run portable` command writes to `app/dist/` and leaves that snapshot alone.
3. Verify the new snapshot in a fresh profile. Update the file size, catalog count and examples in the [README](../README.md) if needed. Review credits for any new material. Only include chart values and images with appropriate rights. See the [dataset policy](../app/datasets/PUBLIC.md).
4. Commit the reviewed snapshot with the source changes for that version. Keep local databases, backups, API keys, optional enrichment and personal editions out of the repository. On GitHub, test the README download and compare the file to the reviewed build.

The top-level snapshot is a standalone copy. It can stay fixed while development continues in `app/`. GitHub Releases provide versioned downloads and checksums. Only update the shared snapshot deliberately.

## Review dependency updates

Keep Dependabot alerts and security updates enabled in **Settings → Advanced Security**. Review security alerts and proposed fixes as they arrive. The [monthly schedule](../.github/dependabot.yml) applies to routine version updates only.

Each month, review the grouped GitHub Actions updates and the grouped npm minor and patch updates. Review major npm upgrades individually. Check the release notes for breaking changes, especially for actions used only by the manual release and Pages workflows.

Keep auto-merge off. If a pull request is behind, update its branch and wait for **Library checks** to pass on the latest changes. Squash-merge reviewed updates manually and confirm that checks on `main` pass. These changes leave downloaded copies of Library untouched.

## Before making a repository public

Check earlier commits as well as the latest snapshot. Older versions can still contain withdrawn provider exports, including the previous bulk FRED listings. A new commit that removes a file leaves the earlier copies accessible. Where history includes material that should remain private, publish a clean source export in a fresh repository and keep the original history private.

## First public launch

Changing the repository’s visibility is a separate decision. Review the history and Actions logs before making it public. Once it is public, follow this checklist before sharing the link.

- [ ] Upload [social-preview.jpg](social-preview.jpg) under **Settings → General → Social preview → Edit → Upload an image**. GitHub requires a public repository for the first upload.
- [ ] Prepare and publish the first versioned **GitHub Release** using the [release checks](#review-the-release). Verify the HTML, ZIP and checksums while signed out.
- [ ] Publish the **GitHub Pages** download page from that same release tag. Check the download buttons while signed out and add the page URL to the repository’s About section.

## Test a clean checkout

Use Python 3.12 with SQLite FTS5 and JSON support and Node.js 24 with npm to match CI. Install Playwright in a Python virtual environment if needed. Run these commands from the `app/` folder.

```sh
python3 tools/scan_history.py
npm ci
npm test
python3 -m pip install playwright
python3 -m playwright install chromium firefox webkit
npm run test:browser -- --file
python3 portable/test_browser.py dist/Library.html --engine firefox
python3 portable/test_browser.py dist/Library.html --engine webkit
npm run release
npm run site
python3 tools/check_site.py
```

- The history scan checks common credential patterns and reports the number of non-GitHub commit addresses. Check filenames, commit messages, screenshots and workflow logs for personal information separately.
- `npm test` tests the index, validation and JavaScript search, compiles the UI and rebuilds the HTML. It runs the [685-query benchmark](../app/benchmark/README.md). Review changed first cards and subject counts. Check local links and verify a sample at each provider when network access permits. Tests validate link construction and local destinations. They cannot establish live availability.
- The full browser suite runs in Chromium. The additional Firefox and WebKit checks cover all bundled previews, search, provider links, saves and narrow layouts. If your browser blocks local file navigation, `npm run test:browser` serves the exact HTML bytes from an in-memory route for the smoke test. For the individual engine checks, use the same fallback by adding `--in-memory`. Other suites already use the HTML in memory. Also try a real download, extraction and double-click on a supported desktop before publishing.
- `npm run release` verifies the profile, size, version, work IDs, chart sources, image references and embedded notices. It writes **Library.html**, **Library.zip** and **SHA256SUMS** under `release/`. The ZIP must contain exactly the tested HTML. On Linux, run `(cd release && sha256sum -c SHA256SUMS)`. On macOS use `shasum -a 256 -c SHA256SUMS` in that directory.
- `npm run site` builds a local preview under `dist/site/` with matching downloads. Open `index.html` there. The check starts a temporary loopback server, tests the tour and downloads, and compares every byte. Start from a clean build to regenerate the page. Never publish the whole `dist/` folder.

## Review the release

1. Set the version in `app/package.json` and its lockfile. Update [the release notes](CHANGELOG.md), screenshots and totals. Check every newly included source for redistribution terms, required credits, modifications and attribution. A catalog link is the fallback when permission to include a preview is unclear.
2. Test the HTML offline with a fresh browser profile. Check Home, a collection, a topic, a link-only listing and a chart. Try Tab, Enter, Escape, zoom and arrow keys. Confirm the downloaded file opens and searches without making any external requests. Check that online art thumbnails load only when enabled. Export a sample list and chapter position and restore into another profile. Check **About Library** for the edition, licenses and version.
3. Confirm **Library checks** passed on the commit you intend to release. Tag that commit with the matching version, such as `v1.0.0`. From the repository root, run `gh workflow run release.yml --ref v1.0.0` to start **Draft a release**. Versions containing a hyphen are marked as prereleases. Review the notes and all three attachments. The workflow rebuilds the app, so compare the draft HTML with the top-level `Library.html` at that tag and investigate any differences before publishing. GitHub’s generated source archives are separate from the app ZIP.
4. After the release is published, check the downloads signed out. Set the Pages source to GitHub Actions and allow the release tag in the Pages environment. Run `gh workflow run pages.yml --ref v1.0.0 -f include_demo=true` with the matching published tag. This separate publication step adds **Open Library** alongside the versioned downloads. The hosted HTML is identical to the release file and has separate browser storage. Verify the checksums and try **Open Library** on both a computer and a phone, including Safari on an iPhone. Test search and saves, rotate the phone, and confirm that **Offline downloads** reveals the file links on narrow screens. Opening the HTML file in the iPhone Files app tests the preview fallback.

For a faulty release, flag the issue in its notes, direct readers to the last known good version and publish a corrected version with a new tag. Follow [the security policy](SECURITY.md) for sensitive incidents.
