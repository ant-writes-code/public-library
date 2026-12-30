# How Library finds a work

Library builds a local catalog from metadata snapshots. The app searches that catalog and sends readers to providers for the full works. You can trace a search from the same React components to either a background worker in `Library.html` or a local Python server.

## Follow a search for “Great Depression”

1. In the default grid, [the search page](../app/src/main.tsx) asks [`queryCatalog`](../app/src/data.ts) for `/api/books?q=Great+Depression&group=1`. The API calls every kind of result a `Book`, including a film or dataset. Each card represents one work.
2. The search engine recognizes a [history topic](../app/discovery/history.json) covering 1929–1939. An alias such as “Depression of the 1930s” leads to the same topic. For “Great Depression unemployment” it uses the longest matching topic and applies the remaining keyword to narrow the results.
3. At build time, [`Dictionary.matches`](../app/discovery/__init__.py) scored each work against relevant topics. This topic explicitly selects *Fireside Chats* and *The Plow That Broke the Plains*, so both appear even though neither title mentions the Depression. Dataset coverage must overlap the period. A year alone cannot establish relevance.
4. The grouped response gives each medium a short preview. Open **View all** to search within one format. Opening a card requests `/api/book?id=pg5767` for *Fireside Chats*, with separate links for the text and the recording.

Try **Search as keywords** to bypass topic resolution. Keyword search matches word prefixes across metadata, boosts exact title and author matches, and uses weighted BM25 to favor distinctive terms and important fields. A capped download boost affects keyword ranking. For topic searches, popularity breaks ties between equally ranked hits.

## Building the catalog

The code and source data live in [app/](../app/). Run the commands in this guide from that folder.

[`indexer.prepare()`](../app/indexer.py) checks a fingerprint of inputs, builds a temporary SQLite database when needed and replaces `.local/books.sqlite` after success. Edit the sources below and rebuild to change a result.

| Source | How a work gets its identity |
| --- | --- |
| [Books and recordings](../app/catalog.py) | `group_key` normalizes author and title, applies reviewed aliases and falls back to a source ID for uncertain credits. [Enrichment](../app/enrich/SOURCES.md) can add a Standard Ebooks edition. Filters for language, source and narrator count must match the same version. |
| [Video](../app/video_catalog.py) | A film can have multiple provider copies. A course groups its lectures. Imports check links against provider domains. |
| [Artwork](../app/art_catalog.py) | Museum IDs distinguish objects. A Wikidata ID can describe a whole portfolio. Only verified pairs share an entry. |
| [Datasets](../app/dataset_catalog.py) | A listing has a stable save ID, provider, geography, frequency, units and date coverage. A replacement table can retain a save ID from an earlier provider. Sparse series can name the exact observation years. |

The index stores work details, versions, searchable fields, topic scores and [subject area](../app/discovery/areas.json) memberships. [Collection chapters](../app/enrich/collections/) reference work IDs in editorial order. Keep IDs stable when adjusting grouping because collections and personal saves depend on them.

## One interface, two search engines

- **Local server.** [`server.py`](../app/server.py) serves the compiled UI and reads SQLite. `/api/info` supplies navigation, counts and collections. `find` applies topic matches, FTS5 text search, filters and ordering.
- **Portable file.** [`build_portable.py`](../app/build_portable.py) embeds Zstandard-compressed JSON Lines, topic scores, assets, the compiled app and precomputed home shelves. [The bridge](../app/portable/bridge.js) serves those shelves while [the worker](../app/portable/worker.js) decompresses records. [`makeSearch`](../app/portable/search.js) builds its text index on the first keyword query. Tokenization and suggestions can differ slightly from SQLite.

The builder uses [Node’s Zstandard codec](../app/tools/zstd.mjs) and bundles the fzstd decoder in the worker. The worker decodes one block at a time, carrying incomplete UTF-8 characters and lines across block boundaries. Readers need no network connection or extra software.

The [opening screen](../app/portable/start.html) provides instructions even when a file preview suppresses scripts and `noscript` content. A browser replaces that screen with the app. The worker reports the number of decoded works, then signals when lookups are ready. The same HTML can be served over HTTPS for mobile browsers. It makes no automatic requests for catalog data.

The [packer](../app/tools/packing.py) stores 13 bits per pair of printable characters in the catalog and the WebP previews. Its alphabet excludes double quotes, backslashes and the less-than sign so the text can safely appear inside inline JSON. The [decoder](../app/portable/unpack.js) restores the original bytes. The bridge builds each image URL on first use and caches it. The home landscape stays in the embedded stylesheet.

If you add a filter, update both engines and the shared [TypeScript types](../app/src/data.ts). Test on each side with the same query.

## Charts, snapshots and personal data

[Chart previews](../app/src/Dataset.tsx) use the same observations for the graph and the values table. An explicit year can set the initial point. Otherwise a topic period or curated focus can guide the selection. The public edition keeps some datasets as provider links with metadata only. In grouped results each engine selects up to three charts and three compact links independently. The dataset overview uses six of each. Separate tabs paginate the full lists. The [review manifest](../app/datasets/PUBLIC.md) covers observations, credits and methods in both the main catalog and cached previews. Check [content permissions](LICENSE-CONTENT.md) before adding previews.

The portable file contains the full catalog snapshot for that release. Its worker uses the embedded records for every search. The optional local server uses its own bundled snapshots. Maintainers review new records and [build a new file](releasing.md) to distribute them.

[Saved](../app/src/saves.ts) keeps work IDs, collection bookmarks, lists and chapter positions in browser storage. A [JSON backup](../app/src/backup.ts) contains that personal data and format metadata. Restore validates the file and asks for confirmation before replacing the whole record in one write. The catalog in the file stays unchanged.

## Evaluating a change

After `npm ci`, run `npm test` for Python and JavaScript tests and the [685-query comparison](../app/benchmark/README.md). Inspect changed first cards and grouped results in `.local/search-results.json` before revising judgments. The comparison measures regressions on selected queries. More matches alone say little about relevance. With Python Playwright and Chromium installed, run `npm run test:browser` against the built HTML to check interactions offline.
