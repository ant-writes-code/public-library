# Video discovery in Library

The first collection has **2,534 video works and 2,976 links**. That includes 1,074 films, 716 historical footage entries, 449 science videos, 247 documentaries and 48 courses. The counts describe this selection. Each source has a much larger catalog.

Select **Video** to browse the collection. Use **All formats** to search videos, ebooks and audiobooks together. The index, bookmarks and illustrations work offline. Opening the source page requires an internet connection. Library stores about 1.33 MB of video metadata before compression and draws its own title cards. It downloads no footage, posters or transcripts.

## Try Great Depression

The bundled search finds **35 video works and five written works**. Two of the five include LibriVox recordings. Use the shortcut under **Video** or type the subject into the main search box.

| Question | Where to start |
| --- | --- |
| What did the Dust Bowl look like? | [The Plow That Broke the Plains](https://archive.org/details/plow_that_broke_the_plains) is a 1936 documentary by Pare Lorentz. |
| How did Roosevelt explain the response? | Compare the [period footage](https://archive.org/details/gov.fdr.257) with the [Fireside Chats text](https://www.gutenberg.org/ebooks/5767) and [volunteer readings](https://librivox.org/the-fireside-chats-by-franklin-d-roosevelt/). |
| How do economists explain investor behavior? | Open Financial Markets for [Robert Shiller’s Yale lecture](https://www.youtube.com/watch?v=0ZLNbxWH8Lc). Matching lectures appear first within the course. |
| What did the Depression look like in popular culture? | [My Man Godfrey](https://archive.org/details/my-man-godfrey-4-k) is a 1936 comedy about class and wealth. |

## Source coverage

| Collection | Links | Best use | Programmatic route |
| --- | ---: | --- | --- |
| Internet Archive | 1,716 | Early cinema, films, newsreels | Advanced Search and item metadata |
| Prelinger Archives | 235 | Home movies, education and industry | Internet Archive collection filter |
| Library of Congress | 44 | National Screening Room, government films | Collection and item JSON |
| MIT OpenCourseWare | 409 | Individual lectures within 17 courses | MIT gallery metadata, publisher playlists |
| Open Yale Courses | 59 | Series and selected sessions in 31 courses | Course catalog and playlist metadata |
| NASA | 508 | Space exploration and research | NASA Image and Video Library API |
| Wikimedia Commons | 5 | Apollo 11 and archival recordings | MediaWiki search and file metadata |

Each URL appears once. Prelinger is hosted by the Internet Archive and has its own source filter. Some university links go to the university’s videos or playlists on YouTube. A link can point to a copy, a part, an individual lecture or a full series. The **Versions & parts** and **Lectures & course links** sections retain those distinctions. Adaptations stay separate from books. Related subjects, including the Great Depression, are indexed across formats.

## Search, selection and updates

Search matches titles, creators, subjects, providers, descriptions and individual link labels. The mixed preview favors different kinds of featured videos when the query matches a subject. **View all** retains the full relevance order. **Featured** uses editorial choices. The sources lack comparable audience counts, so the video filter offers date and title sorting alongside those choices. A date may identify a course offering or recorded event. Unknown dates sort last. Missing language metadata can exclude an item from a language filter.

With weekly checks enabled, the double-click edition checks Archive Watch for eligible early films when opened online. This independent metadata feed covers selected Internet Archive material. Existing IDs and matching title, director and year combinations are skipped. Other video collections, corrections and reviewed links ship in new builds. Automatic checks can be paused from **Catalog information**.

The included records come from public metadata snapshots. Direct provider requests were blocked during research. The importers validate the metadata and links, and the Archive Watch feed worked in a browser check. Individual films and lectures may have moved, be unavailable in a region or carry restrictions. Check the provider’s item page for rights, attribution and reuse terms.

The following notes explain each source, import command and selection rule. All commands run from `app/`. The local server rebuilds its search index when a bundled catalog changes. Run `npm run portable` to package updated snapshots in a new HTML file.
