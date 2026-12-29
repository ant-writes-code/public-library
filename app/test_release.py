"""Offline checks for the download, documentation and public source tree."""
import re
import unittest
from urllib.parse import unquote, urlsplit
from server import REPO, ROOT, source_notices


class ReleaseChecks(unittest.TestCase):
    def test_packed_bytes(self):
        from tools.packing import pack_bytes, unpack_bytes
        # A full range of byte values and every possible final bit count.
        for n in range(13):
            data = bytes(range(256)) + b'\xff' * n
            text = pack_bytes(data)
            self.assertNotRegex(text, r'["<\\\s]')
            self.assertEqual(data, unpack_bytes(text))
        for invalid in ['<', '!', '~~', '!!~', '!\\']:
            with self.assertRaises(ValueError):
                unpack_bytes(invalid)

    def test_cached_previews_require_review(self):
        from tools.package_release import verify_cached_charts
        from dataset_catalog import chart_digest
        row = {"chart": {"labels": ["2001", "2002"]}, "credits": ["Agency"]}
        reviewed = {"test-series": chart_digest(row)}
        cache = {"/api/books?format=dataset": {"books": [{"id": "test-series", "dataset": row}]}}
        verify_cached_charts(cache, reviewed)
        row["credits"] = []
        with self.assertRaisesRegex(ValueError, "test-series"):
            verify_cached_charts(cache, reviewed)

    def test_local_documentation_links(self):
        folders = ("docs", ".github", "app/benchmark", "app/data", "app/datasets", "app/enrich",
                   "app/museums", "app/signals", "app/video")
        paths = [*REPO.glob("*.md"), *(p for folder in folders for p in (REPO / folder).rglob("*.md"))]
        for path in paths:
            for target in re.findall(r"\]\(([^()\n ]+)\)", path.read_text(encoding="utf-8")):
                url = urlsplit(target)
                if url.scheme:
                    continue
                file = (path.parent / unquote(url.path)).resolve() if url.path else path
                with self.subTest(page=path.relative_to(REPO), target=target):
                    self.assertTrue(file.is_relative_to(REPO) and file.exists(), target)
                    if url.fragment and file.suffix == ".md":
                        headings = re.findall(r"^#+ (.+)$", file.read_text(encoding="utf-8"), re.M)
                        self.assertIn(unquote(url.fragment), {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                                                              for h in headings})

    def test_reader_download(self):
        link = "https://github.com/ant-writes-code/public-library/blob/main/Library.html"
        for guide in ("README.md", "docs/user-guide.md"):
            with self.subTest(guide=guide):
                text = (REPO / guide).read_text(encoding="utf-8")
                self.assertIn(f"]({link})", text)
                self.assertIn("Download raw file", text)
        snapshot = REPO / "Library.html"
        with snapshot.open("rb") as f:
            head = f.read(1024)
            self.assertIn(b'<meta name="library-edition" content="public">', head)
            self.assertIn(b"connect-src 'none';", head)
        self.assertLessEqual(snapshot.stat().st_size, 25_000_000)

    def test_embedded_credits(self):
        notices = source_notices()
        for name in ("MIT License", "CC BY 4.0", "Privacy in Library", "Project Gutenberg", "LibriVox",
                     "Maddison Project Database 2023", "NOAA", "Wikidata", "Standard Ebooks", "world-atlas",
                     "Source Serif", "DM Sans", "React", "Lucide", "fzstd", "Arjun Barrett"):
            self.assertTrue(name.lower() in notices.lower(), name)

    def test_public_profile(self):
        for path in ("Library.html", "signals/online.json", "release_data", "benchmark/artwork"):
            self.assertFalse((ROOT / path).exists(), path)
        for path in ("datasets/PUBLIC.md", "datasets/link_only.py"):
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
