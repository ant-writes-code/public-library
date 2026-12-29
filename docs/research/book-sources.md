# A personal library of ebooks and audiobooks

**Start with one search result per work.** Show the best matching text and recording on that result. Let the reader compare translators, editors, voices and completeness before choosing a file. Keep provider names and links visible.

This investigation used provider-maintained documentation and source code on GitHub, Standard Ebooks source files, and historical catalog snapshots. The environment's network policy blocked direct requests to the provider sites. The example requests below are integration starting points. Live response formats, quotas, availability and current catalog coverage still need a smoke test. The comparison at the end ran against pinned GitHub snapshots.

## 1. What each source contributes

### Project Gutenberg · broad ebook catalog

Start with the [weekly CSV](https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv) for a small prototype. For production, import the daily [RDF catalog](https://www.gutenberg.org/cache/epub/feeds/) with a streaming parser. Use the [RSS feed](https://www.gutenberg.org/cache/epub/feeds/today.rss) for new arrivals and periodically reconcile the catalog for corrections.

* The ebook number is a provider record key. RDF can supply agent IDs, authors, editors, translators, subjects, classifications, bookshelves, languages, resource types, rights, file formats, sizes, dates and download counts. Filter for texts. Keep the source ID as a string.
* `dcterms:issued` is the Gutenberg release date. A 2013 release of an 1813 novel must never make that novel look new. Gutenberg may combine print sources. Even editor and date together are insufficient to guarantee a particular print edition.
* `pgterms:downloads` is an approximate **last 30 days** signal. Save the measurement date. Don't add successive daily readings.
* Link readers to `https://www.gutenberg.org/ebooks/{id}`. Use the published harvest or mirror process for automated file acquisition. Avoid crawling book pages, direct file links in the interface and hotlinked images. Catalog metadata is public domain. Respect each book's rights and Gutenberg's redistribution terms separately.

Evidence from [catalog documentation](https://github.com/gutenbergtools/gutenbergsite/blob/master/site/ebooks/offline_catalogs.md), [bibliographic help](https://github.com/gutenbergtools/gutenbergsite/blob/master/site/help/bibliographic_record.md), [robot policy](https://www.gutenberg.org/policy/robot_access.html) and [linking policy](https://www.gutenberg.org/policy/linking.html).

### LibriVox · recordings, readers and source texts

Try [a prefix search](https://librivox.org/api/feed/audiobooks/?format=json&title=%5EPride%20and%20Prejudice&extended=1&coverart=1&limit=20&offset=0) and [a single project](https://librivox.org/api/feed/audiobooks/?format=json&id=19058&extended=1). The returned `books[]` are recording projects. A plain title filter in the inspected code matches exactly. Prefixing with `^` also finds version suffixes. A separate author or alias search is needed for translated titles.

* Basic fields include project ID, authors, language, description, copyright year of source text, section count, total duration in seconds, text source URL, catalog URL, podcast RSS and ZIP links. Audio may be hosted on archive.org.
* Request `extended=1` for translators, genres, archive link and sections. Each section may expose `section_number`, `title`, `playtime`, `listen_url`, language and `readers[]` with reader IDs and display names. Request `coverart=1` separately. Use the supplied links.
* Parse `url_text_source` first. The [project's tests](https://github.com/LibriVox/librivox-catalog/blob/master/application/tests/controllers/api/Feed_test.php) connect recording 19058, *Doctor's Red Lamp*, to Gutenberg 47789 and also show legacy `/etext/{id}` paths. Validate the hostname and path. A link is evidence of the text used, with no guarantee of verbatim narration, full coverage or alignment.
* Count distinct credited reader IDs across **all** sections. Say “one credited reader” only with complete coverage. Multiple readers can alternate chapters or perform a cast reading. Capture explicit performance labels. Leave unknowns blank. The inspected feed provides no dependable quality score, review count or unabridged flag.
* Page slowly using `limit` and `offset`. The inspected implementation defaults to 50 and caps at 500. Use smaller pages for extended records. Request `since` as Unix seconds with a date overlap for new catalog entries. It filters by catalog date, so periodically refresh old IDs too.

Evidence from the [API guide](https://librivox.org/api/info), [guide source](https://github.com/LibriVox/librivox-catalog/blob/master/application/views/public/temp_info/api.php), [implementation](https://github.com/LibriVox/librivox-catalog/blob/master/application/libraries/Librivox_API.php) and [limits](https://github.com/LibriVox/librivox-catalog/blob/master/application/config/constants.php).

### Standard Ebooks · edited digital texts

[New releases Atom](https://standardebooks.org/feeds/atom/new-releases.xml) is public. It supplies canonical URLs, authors, titles, summaries, descriptions, dates, subjects, rights, thumbnails and available format links. It is an update feed. For an initial selection use individual public book repositories or EPUBs. The [full OPDS catalog](https://standardebooks.org/feeds/opds) generally requires eligible access, including patrons and qualifying contributors. With access request OPDS 2 via `Accept: application/opds+json`. Bulk ZIP downloads have separate patron terms.

* In an EPUB, read `META-INF/container.xml` to locate the OPF package. In a source repository inspect `src/epub/content.opf`. Keep the canonical `dc:identifier`, language variant, subjects, collections, abstract, word count when present, rights, contributors and every `dc:source`. Capture the revision separately.
* Join role metadata by the contributor reference in `refines`. One person can have several roles. For [Crime and Punishment](https://github.com/standardebooks/fyodor-dostoevsky_crime-and-punishment_constance-garnett/blob/master/src/epub/content.opf), Constance Garnett is both translator (`trl`) and annotator (`ann`). The sources include Gutenberg 2554. [Meditations](https://github.com/standardebooks/marcus-aurelius_meditations_george-long/blob/master/src/epub/content.opf) credits George Long and cites other sources. A missing Gutenberg link is normal.
* An unqualified Wikipedia link can identify the work. A link refining the author or illustrator describes that person. Record `dc:source` as “based on” and use the colophon to distinguish transcription from scans. Several file formats can represent one release.

Evidence from [feed access](https://github.com/standardebooks/web/blob/master/templates/FeedHowTo.php), [Atom fields](https://github.com/standardebooks/web/blob/master/templates/AtomFeedEntry.php), [feed negotiation](https://github.com/standardebooks/web/blob/master/www/feeds/index.php) and [bulk downloads](https://standardebooks.org/bulk-downloads).

### Open Library · works, editions and popularity

Use [search](https://openlibrary.org/search.json?title=Pride%20and%20Prejudice&author=Jane%20Austen&fields=key,title,author_key,author_name,first_publish_year,edition_count,ratings_average,ratings_count,want_to_read_count,id_project_gutenberg&limit=5) to find candidates. Then request the [work](https://openlibrary.org/works/OL66554W.json) and [paginated editions](https://openlibrary.org/works/OL66554W/editions.json?limit=50&offset=0). Pick a returned edition key for `/books/{OL…M}.json` or author key for `/authors/{OL…A}.json`.

* Work IDs end in W, edition IDs in M, author IDs in A. Store the type. Work fields may include descriptions, alternate titles, subjects, author references and covers. Editions add languages, publishers, dates, ISBNs, contributor roles, pagination, formats and identifiers. Check edition-level `identifiers.project_gutenberg` when present. Work search may aggregate identifiers from many editions.
* [Ratings](https://openlibrary.org/works/OL66554W/ratings.json), [shelf counts](https://openlibrary.org/works/OL66554W/bookshelves.json), first publication year and edition count can enrich discovery. Don't credit a specific narrator with the novel's ratings. Catalog inclusion or a cover doesn't imply a downloadable copy.
* Use identified, cached, low-volume lookups for interactive enrichment. Prefer [data dumps](https://openlibrary.org/developers/dumps) for bulk indexing, with work, edition and author records joined by keys. Follow redirects and keep local corrections if upstream grouping changes.

Evidence from [developer guidance](https://openlibrary.org/developers/api), [work search](https://github.com/internetarchive/openlibrary/blob/master/openlibrary/plugins/worksearch/schemes/works.py), [routes](https://github.com/internetarchive/openlibrary/blob/master/openlibrary/fastapi/internal/api.py) and the [work ID example](https://github.com/internetarchive/openlibrary/blob/master/openlibrary/plugins/openlibrary/home_genre_covers.json).

### Wikidata · identity across languages and providers

Look up [Q170583 by ID](https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q170583&props=labels%7Caliases%7Cdescriptions%7Cclaims%7Csitelinks&languages=en%7Ces&format=json) or [by Wikipedia title](https://www.wikidata.org/w/api.php?action=wbgetentities&sites=enwiki&titles=Pride_and_Prejudice&format=json). Use `wbsearchentities` only for candidate discovery. Batch known IDs with `wbgetentities`. Use [SPARQL](https://query.wikidata.org/) for bounded reverse lookups and dumps for large imports.

| Claims to inspect | Use |
|---|---|
| P31, P50, P1476, P407, P577 | Check item type, author, title, language and publication date at the right level. |
| P629, P747, P655 | Follow edition or translation to work, work to editions, and translator credits where present. |
| P648, P2034 | Open Library ID and Gutenberg ebook ID. Inspect the ID type and the type of item carrying the claim. |
| P212, P957 | ISBN-13 and ISBN-10 for edition candidates. |

For example, this query asks for potential matches and their parent works. A missing row does not rule out a match. Cross-links can be incomplete, misplaced or duplicated.

```sparql
SELECT DISTINCT ?item ?pg ?parent WHERE {
  VALUES ?pg { "1342" "42671" }
  ?item wdt:P2034 ?pg .
  OPTIONAL { ?item wdt:P629 ?parent }
}
```

Wikidata structured statements are CC0. Keep statement ranks, qualifiers and references where they matter. Exclude deprecated claims from automatic linkage. Evidence from [data access](https://www.wikidata.org/wiki/Wikidata:Data_access), [books model](https://www.wikidata.org/wiki/Wikidata:WikiProject_Books), [Wikibase implementation](https://github.com/wikimedia/Wikibase/blob/master/repo/includes/Api/GetEntities.php) and [the QID in GITenberg metadata](https://github.com/GITenberg/Pride-and-Prejudice_42671/blob/master/metadata.yaml).

### Wikipedia · context and attention

Use the work's language-specific sitelink for [a plain-text introduction, page ID, canonical URL, revision and Wikidata ID](https://en.wikipedia.org/w/api.php?action=query&titles=Pride_and_Prejudice&redirects=1&prop=extracts%7Cpageprops%7Cinfo&ppprop=wikibase_item&inprop=url&exintro=1&explaintext=1&format=json&formatversion=2). Verify `pageprops.wikibase_item` against the intended work. Resolve redirects and reject disambiguation pages or film articles. Keep wiki, page ID, revision, URL and attribution together. Wikipedia prose generally requires CC BY-SA attribution and appropriate licensing for adaptations. Images have separate rights.

An optional [pageviews request](https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia.org/all-access/user/Pride_and_Prejudice/daily/20250101/20250131) measures interest in this article in this language during January 2025. Use comparable periods and a rolling median to reduce spikes. A screen adaptation can drive attention. Keep this separate from reader satisfaction.

Evidence from [page properties](https://www.mediawiki.org/wiki/API:Pageprops), [Wikibase client](https://github.com/wikimedia/Wikibase/blob/master/client/includes/Store/Sql/PagePropsEntityIdLookup.php), [TextExtracts](https://github.com/wikimedia/mediawiki-extensions-TextExtracts/blob/master/includes/ApiQueryExtracts.php) and [pageview documentation](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html).

## 2. A worked example — Pride and Prejudice

A reader searching for Jane Austen should see a single novel dated 1813, with separate **Read**, **Listen** and **Related works** sections. This example is drawn from selected snapshots and does not count everything available today.

### Read

| Source | What distinguishes it |
|---|---|
| [Gutenberg 1342](https://www.gutenberg.org/ebooks/1342) | Released on Gutenberg in 1998. The [archived RDF](https://github.com/GITenberg/Pride-and-Prejudice_1342/blob/master/pg1342.rdf) doesn't identify an editor. |
| [Gutenberg 42671](https://www.gutenberg.org/ebooks/42671) | Released in 2013. The [RDF](https://github.com/GITenberg/Pride-and-Prejudice_42671/blob/master/pg42671.rdf) credits R. W. Chapman as editor. |
| [Standard Ebooks](https://standardebooks.org/ebooks/jane-austen/pride-and-prejudice) | Its [colophon](https://github.com/standardebooks/jane-austen_pride-and-prejudice/blob/master/src/epub/text/colophon.xhtml) credits the 42671 transcription and HathiTrust scans. The [OPF](https://github.com/standardebooks/jane-austen_pride-and-prejudice/blob/master/src/epub/content.opf) lists Chapman and links the novel, author and editor to different Wikipedia articles. |

These texts differ even near the beginning. In paragraph two the 1342 snapshot reads “considered the rightful property” while 42671 and Standard Ebooks read “considered as the rightful property.” Keep all three releases. Show Standard Ebooks as an edited reading option and link back to its source.

The accompanying `compare_austen.py` compares the body of each book using **sets of distinct five-word sequences**. The score is the size of the intersection divided by the size of the union, also called Jaccard similarity.

| Text pair | Similarity |
|---|---:|
| Standard Ebooks and 42671 | 95.21% |
| Standard Ebooks and 1342 | 92.06% |
| 1342 and 42671 | 89.99% |

These numbers describe phrase overlap, not a percentage of identical words or a confidence score. The demonstration lowercases English text, tokenizes a–z, extracts paragraphs from 61 XHTML chapters and bounds both plain texts to the novel. Internal headings and typographical conventions affect the scores. Use a language-aware tokenizer in a real index. A single novel cannot establish an automatic merge threshold.

### Listen

The [Wistful Books catalog](https://github.com/smwa/wistfulbooks/tree/d78f21372ddd74eae1c31b3976150db695766c7d/catalog/books) is a third-party snapshot of LibriVox listings. The comparison extracted the following records. The companion JSON links each one individually. Use the original LibriVox project IDs when importing live data.

| Listing | Reader evidence | Sections |
|---|---|---:|
| English, original listing | 13 distinct reader IDs | 37 |
| English, version 2 | Annie Coleman Rothenberg | 35 |
| English, version 3 | Karen Savage | 61 |
| English, version 4 | Elizabeth Klett | 61 |
| English, version 5 | 2 distinct reader IDs | 57 |
| English, version 6 | Explicitly marked dramatic reading. Section reader IDs absent in snapshot. | 61 |
| Spanish, volumes 1 and 2 | Victor Villarraza, successive chapters 1–34 and 35–61 | 34 + 27 |
| A Play | Mary Keith Medbery MacKaye adaptation, four acts | 4 |

* Group the two Spanish projects as ordered parts for browsing, keeping both source records. Do not infer the translator from the narrator. The dramatic reading is a performance of the novel. The four-act adaptation belongs under related works.
* Version 2 combines chapters. Its 35 sections do not imply abridgment. Version 4's URL contains “solo-version-3”. Treat URL wording as a poor identifier.
* Version 3 lists 37,380 seconds (10h 23m). Its tracks sum to 38,768 seconds (10h 46m 08s). Preserve both and flag the discrepancy. Validate with fresh metadata or media before claiming an exact runtime. The snapshot doesn't establish which text each reader followed.

To reproduce, run `python3 ../docs/research/compare_austen.py > ../docs/research/comparison.json` from the `app/` folder with Python 3.10+ and access to raw.githubusercontent.com and codeload.github.com. The script fetches commit-pinned files. It downloads no audio and uses only the Python standard library. The included `austen.json` contains the results from this investigation.

## 3. How to consolidate without losing distinctions

Use local IDs. Every imported record keeps its provider key, source URL, observation time, revision if known and original values. A source can describe several things at once.

| Object | What to keep |
|---|---|
| Work | Original creator, titles and aliases, original language and date, form, typed external IDs. |
| Text version | Language, translator or reviser, abridgment and editorial differences. Allow an unknown text version. |
| Ebook release | Provider edition, editor, publisher, release date, source citations, revision and relation to text. |
| Recording | Recording project, text used if known, performers and roles, language, duration, completeness and ordered sections. A recording may cover only part of a text. |
| File or access option | Format, codec, size, content hash if locally available, rights, access conditions, provider locations. |
| Relations | Based on, translation of, adaptation of, contains, volume of, recorded from. Attach the evidence and review status to each. |

**Matching order**

1. **Update existing records.** Match by provider and native ID. Save revisions and aliases. An identical file hash can collapse byte duplicates while preserving every location and rights statement.
2. **Resolve works.** Use a compatible work-level Wikidata or Open Library ID with a creator and form check. Follow edition-to-work links. Resolve source URLs in LibriVox and Standard Ebooks to candidate texts. A source citation can also point to a collection. Keep the relationship specific.
3. **Generate candidates for gaps.** Compare normalized title aliases plus creator IDs, original language, original date and form. Preserve raw titles. Extract “volume”, “abridged”, “version” and “play” into separate fields before fuzzy search. ISBN points to a publication. A narrator, editor or translator must not silently replace the author.
4. **Separate versions.** Different translations, edited releases, recordings and formats have different scopes. Missing translator or edition data stays unknown. Compare chapter structure and phrase overlap only for compatible languages. Keep conflicting or weak matches in a review queue, especially collections, excerpts, adaptations and ambiguous author names.
5. **Support corrections.** Store proposed, verified and rejected links with evidence. Make merges reversible. Retain manual decisions on subsequent imports. File-level reading position and listening progress stay attached to the specific release or recording.

**Ranking and presentation**

Match work, author, translated title, subjects, translator and reader names before popularity. A query for “Karen Savage” should surface her recording on the novel's card. Offer separate sorts for relevance and popularity. Use a dated Gutenberg download signal, Open Library reader counts and optional Wikipedia attention separately. For a conservative start use the strongest matching Gutenberg release per work to reduce duplicate inflation. Normalize within each source, handle missing data as unknown and show the underlying counts. Use rating counts to temper small samples.

Within a work, prioritize the reader's language, requested translator, preferred voice or cast, known completeness, accessibility and device support. Explain a recommendation with facts such as “one reader, 61 sections” or “edited EPUB, source transcription documented.” Keep all alternatives one click away.

**First build**

Start with a local searchable catalog of Gutenberg texts and LibriVox projects. Resolve explicit source links first. Add a small curated set of Standard Ebooks packages. Enrich ambiguous or frequently used works through Open Library and Wikidata, then load Wikipedia context on demand. A local database with full-text search is sufficient for a first pass. Cache responses, identify the application with a contact, respect rate limits and back off on 429s. Avoid making the search box call six services on every keystroke.

Before expanding, test one straightforward novel, one translated classic, one anthology, one adaptation and one multipart recording. Measure wrong merges separately from missed matches. Check that a repeat import preserves corrections and that no format creates a second work result. Verify API responses, current access terms and jurisdiction-specific rights before offline acquisition or redistribution.
