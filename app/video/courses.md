# University lectures

The selection groups **468 links into 48 courses**. It is a snapshot of video resources, not a count of either university's full catalog. Some links open a whole series. The library includes bibliographic details only. It stores no lectures, transcripts or images.

| Source | Included | How to explore |
| --- | --- | --- |
| [MIT OpenCourseWare](https://ocw.mit.edu/) | 17 courses, 409 lecture links | Search for a subject, instructor or lecture title. Within each course the links follow MIT's gallery order. |
| [Open Yale Courses](https://oyc.yale.edu/courses) | 31 courses, 59 links | Most entries lead to the series playlist or the first session. Astronomy has 24 individual sessions. The two finance courses also have five selected lecture links. |

## A Great Depression search

[Robert Shiller's lecture on investor behavior](https://www.youtube.com/watch?v=0ZLNbxWH8Lc) discusses the 1929 stock market crash. [John Geanakoplos on home loans](https://www.youtube.com/watch?v=Hgj2LL7HetM) examines mortgage defaults and New Deal reforms. Their course cards keep those individual links alongside the wider series. Shiller's 2008 discussions and 2011 playlist are labeled separately. The finance labels describe the relevant topics within longer lectures. They are editorial, as are subject tags, short summaries and featured selections. A match can cover part of a lecture.

For other courses, the year gives the course offering. Some instructors reuse recordings. Lecture numbering can have gaps where a session was missing from the source. The importer keys a series by university and course code, preserves separate recordings, and rejects duplicate URLs. If a university reuses a course code for a substantially different syllabus, add a distinct offering ID before importing it.

## Sources and reproducibility

Run `python3 video/courses_import.py` from `app/` to reproduce the selection from pinned public GitHub snapshots. It requires the Python standard library and HTTPS access to raw.githubusercontent.com. It checks course and link counts before writing. This does not automatically add future semesters.

- MIT lecture titles and video identifiers come from the video galleries in the [mattbertorg1](https://github.com/mattbertorg1) exports. Each entry in `GALLERIES` records the exact repository, commit and file. For example, the [Linear Algebra index](https://github.com/mattbertorg1/18-06-linear-algebra-spring-2010_ddd7705e3ecf4c6c9fa2ef2ffae84d5a/blob/2ea668317bd469e1a06fbfcc36904dafe34d3dcd/18-06-linear-algebra-spring-2010/content/sections/video-lectures/_index.md) supplies 35 linked lectures. The code uses the video ID from each thumbnail URL without fetching thumbnails.
- Yale course numbers, instructors, years and series URLs come from [Open Education](https://github.com/Danijel-Korent/open-education/blob/7f93512814e1c40d2d7dc2570f4e91e21feb5d1c/README.md), complemented by [Yale catalog and astronomy fixtures](https://github.com/devvspaces/oplearn/tree/a4446d29be40a83509c3bc0c785277e22ec0058c/src-tauri/src/services/fixtures/providers) for AMST 246 and ASTR 160. The selected finance video IDs and discussion topics were checked against the [YaleCourses index](https://github.com/wa3dbk/ScribeSalad/tree/fcf8ff41c5f92bee93b39f0f48fcc08ba265213e/transcripts/en/YaleCourses) under Financial_Markets and Financial_Theory.
- The snapshots were accessible during research. Direct connections to the MIT and Yale sites were blocked in this environment. Link structures and metadata were checked, but individual videos may have moved or become unavailable.

## Refresh, ranking and rights

A future scheduled importer can use the [YouTube Data API](https://developers.google.com/youtube/v3/docs/playlistItems/list) for verified publisher playlists. Use `playlistItems.list` with `part=snippet,contentDetails`, the playlist ID and `maxResults=50`. Follow `nextPageToken` and retain playlist position and video ID. [videos.list](https://developers.google.com/youtube/v3/docs/videos/list) can check public availability, duration, caption flags and dated view counts. Keep API keys outside the portable file and follow the API's data retention rules. Playlist order alone does not identify an edition. Review course codes and instructor changes. The included snapshots lack comparable view counts, so the selection makes no popularity claim.

Check [MIT's terms](https://ocw.mit.edu/pages/privacy-and-terms-of-use/) and [Yale's terms](https://oyc.yale.edu/terms) before reuse. Both generally license course material under Creative Commons Attribution–NonCommercial–ShareAlike, with exceptions for third-party materials and other marked content. Check the specific recording's credits and host terms.
