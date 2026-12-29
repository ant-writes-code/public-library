"""Validate bundled video metadata. A work may have several copies or course lectures."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).parent / "video"
HOSTS = {
    "Internet Archive": {"archive.org"},
    "Prelinger Archives": {"archive.org"},
    "MIT OpenCourseWare": {"ocw.mit.edu", "www.youtube.com"},
    "Open Yale Courses": {"oyc.yale.edu", "www.youtube.com"},
    "Library of Congress": {"www.loc.gov", "loc.gov"},
    "NASA": {"images.nasa.gov"},
    "Wikimedia Commons": {"commons.wikimedia.org"},
}
KINDS = ("Film", "Documentary", "Historical footage", "Course", "Lecture", "Science video")


def works():
    links = set()
    for filename in sorted(ROOT.glob("*.json")):
        for work in json.loads(filename.read_text(encoding="utf8")):
            if not (work["videos"] and work["title"].strip() and work["author"].strip()
                    and work["kind"] in KINDS and work["categories"]
                    and re.fullmatch(r"[a-z]+-[a-zA-Z0-9._-]+", work["id"])):
                raise ValueError(f"Invalid video work in {filename}: {work['id']}")
            for part in work["videos"]:
                url = urlsplit(part["url"])
                if (url.scheme != "https" or url.netloc not in HOSTS[part["source"]]
                        or not all(part[key] for key in ("label", "language", "rights"))):
                    raise ValueError(f"Invalid video listing: {part}")
                if part["url"] in links:
                    raise ValueError("Duplicate video URL: " + part["url"])
                links.add(part["url"])
            work.update(editions=[], recordings=[], description=work.get("description", ""),
                        languages=list(dict.fromkeys(v["language"] for v in work["videos"])))
            work["subjects"] = list(dict.fromkeys([work["kind"], *work["subjects"]]))
            yield work
