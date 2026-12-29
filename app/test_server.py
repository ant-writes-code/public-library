"""Static responses from a temporary build on loopback."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase

from server import LibraryServer


class StaticFilesTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dist = Path(temp.name) / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_bytes(b"home")
        (self.dist / "assets/app.js").write_bytes(b"script")
        (self.dist / "assets/app.css").write_bytes(b"style")
        (self.dist.parent / "private.js").write_bytes(b"private")

    def start_server(self):
        server = LibraryServer(("127.0.0.1", 0), dist=self.dist)
        self.addCleanup(server.server_close)
        self.address = server.server_address
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    def get(self, path):
        with closing(HTTPConnection(*self.address, timeout=5)) as client:
            client.request("GET", path)
            with client.getresponse() as response:
                return response.status, response.headers, response.read()

    def test_only_startup_assets_and_their_content_types_are_served(self):
        self.start_server()
        (self.dist / "assets/app.js").write_bytes(b"changed")
        (self.dist / "extra.js").write_bytes(b"new")
        for path, body, mime in (("/", b"home", "text/html"),
                                 ("/assets/app.css", b"style", "text/css"),
                                 ("/assets/app.js?v=style.css", b"script", "text/javascript")):
            with self.subTest(path=path):
                status, headers, content = self.get(path)
                self.assertEqual((status, content), (200, body))
                self.assertEqual(headers.get_content_type(), mime)
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.get("/extra.js")[0], 404)

    def test_invalid_asset_paths_are_not_resolved_or_reflected_in_headers(self):
        self.start_server()
        for path in ("/%2e%2e/private.js", "/assets/../index.html", "/assets/app.js%00",
                     "/assets/app.js%0D%0AX-Test%3A%20bad"):
            with self.subTest(path=path):
                status, headers, body = self.get(path)
                self.assertEqual(status, 404)
                self.assertNotIn("X-Test", headers)
                self.assertNotIn(b"private", body)

    def test_symlink_outside_build_is_not_served(self):
        try:
            (self.dist / "link.js").symlink_to(self.dist.parent / "private.js")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.start_server()
        self.assertEqual(self.get("/link.js")[0], 404)
