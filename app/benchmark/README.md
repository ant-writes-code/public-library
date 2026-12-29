# Search checks

The normal `npm test` command runs this comparison automatically. To run the comparison by itself, use `npm run test:search` after installing the normal build dependencies. It rebuilds the portable file, exercises its embedded search worker against the bundled snapshot, checks all 685 leading results, and checks grouped previews, alias equivalence and period coverage. It does not contact providers or load a browser profile. `npm test` also verifies the SQLite search, curated references, term dates, geographic exclusions, offline search and weekly additions. `python3 portable/test_topics.py dist/Library.html` exercises topic navigation and keyword search in offline Chromium with Playwright.

## Categories

`npm test` also checks the area, topic and format counts against the links in the SQLite index. The portable comparison recomputes counts with the weekly updater, checks that each area and topic opens the expected results, then runs the 685 search cases.

The [coverage report](categories.md) counts topics with no matches or only one or two works. After changing catalog inputs, rebuild the index with `python3 -c 'import indexer; indexer.prepare()'`, then run `python3 benchmark/categories.py` to refresh the report. The `--check` option reports drift without writing the file. Use `python3 portable/test_categories.py dist/Library.html` for offline browser checks.

[Area definitions](../discovery/areas.json) connect the original shelves, profile kinds, featured topics and selected work IDs. The [additional profiles](../discovery/expanded.json) include people and subjects. A topic opens across all formats regardless of how the visitor reached it. Area pages lead with the chosen medium. Their previews start with editorial selections and use format rankings for remaining spots, favoring variety in authors, video types and data sources.

## Interpreting changes

The queries are a deliberately challenging set, including repeated variants, selected before this update. They are not usage statistics or a held-out evaluation. The pre-artwork snapshot contained 98,679 works. The artwork update adds 16,693 works. No file downloads, external links, full texts or factual accuracy are graded.

- `baseline.json` preserves the original query, section, human judgment, first displayed work ID and match count from the original search evaluation. Run `node benchmark/run.mjs path/to/original/Library.html --original` to reproduce those IDs and counts.
- `reviewed.json` records the reviewed first card and judgment by query. An unchanged first card keeps the original judgment. **Direct** means on topic, including a primary source, relevant indicator or example of an artistic movement. **Indirect** is useful context, such as a novel set during a war, an illustrator credit or a biography for an administration query. **Off topic** misses the intended meaning. **Empty** means there is no result, even when related links appear.
- The test selects the first card in display order, including any video selection in grouped mode. A new first ID prompts review. The program does not assign relevance automatically. Inspect the leading six book or audiobook cards, four video cards, four artwork cards and, in grouped results, up to three interactive charts and three external datasets per query in `.local/search-results.json`. Changes to counts alone do not establish improved quality.
- To review an intentional change, run `node benchmark/run.mjs dist/Library.html --review`, inspect the changed cards, update the appropriate entries in `reviewed.json` and rerun the test. Keep the original baseline. The script runs the embedded JavaScript, so use only trusted local builds.

## Public dataset review

Against the preceding public snapshot, four leading results changed. The Great Depression, its article variant and the 1929 query lead with the Maddison 1929–39 comparison. Economic growth leads with the annual BEA real GDP growth series. All four still qualify as direct results. Each of the six historical searches now includes an interactive chart. External tables remain visible in separate rows. The test checks ordering and dates on both parts of the dataset shelf.

## Artwork comparison

Comparing the two portable downloads with the same 685 queries, 113 first cards changed from the pre-artwork snapshot. The baseline and current judgments are bundled here. The console count against `baseline.json` also includes changes from the earlier search project.

| First result | Before artwork | With artwork |
| --- | ---: | ---: |
| Direct | 595 | 635 |
| Indirect | 34 | 32 |
| Off topic | 1 | 1 |
| Empty | 55 | 17 |

The 58 movement searches went from 42 to 58 direct results. The 46 artist queries went from 25 to 46. This includes aliases. Four of the movement queries and one artist query still lead with relevant books. We counted country views and a Berlin Wall memorial as context for broad searches. The photographs of Nelson Mandela, Martin Luther King Jr. and fighting in the Spanish Civil War are direct primary sources. All six core historical queries have book, video, dataset and artwork results. Check the grouped results as well as the top card when reviewing changes.

## Maintaining the topics

The files under `discovery/` define alternate names, dated subjects, selected works, period charts and related searches. A query alias resolves a topic. Only the canonical name and explicit search phrases match records, with complete words within a single title, subject or eligible author credit. A strict profile uses just the explicitly supplied phrases and curated references. Selected works are allowed even when the event is absent from the source title. A chart must have observations within the period, including separate terms for Cleveland and Trump. Years alone never attach a series to a president.

The indexer stores the same matched work IDs and rankings for SQLite and the offline browser. Curated choices come first, then subject, title and other evidence. Popularity breaks ties. Fresh weekly arrivals use phrase checks in the worker until a full rebuild. Related buttons are filtered to searchable destinations during indexing. `Search as keywords` bypasses topic resolution. Restart the optional server and rebuild the portable edition after editing profiles.
