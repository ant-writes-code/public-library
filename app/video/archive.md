# Internet Archive and Prelinger Archives

## What this adds

There are 1,929 works in `archive.json`, with 1,946 item pages. The selection includes 1,062 films, 637 historical footage records and 230 documentaries. Of the links, 233 come from Prelinger Archives, a collection hosted by the Internet Archive. The file occupies 785 KB as JSON, about 104 KB compressed. No posters, video streams or audio files are included.

Thirty works have a reviewed **Great Depression** subject. For a first search, try three different perspectives.

| Work | What to look for |
| --- | --- |
| [The Plow That Broke the Plains](https://archive.org/details/plow_that_broke_the_plains) | Pare Lorentz’s 1936 documentary links agricultural practices and drought on the Great Plains. |
| [Britton, South Dakota, 1938–39](https://archive.org/details/sIvanBes1938_2) | Ivan Besse’s ten-part home movie collection shows everyday life. Use the part labels to follow the order. The archive’s identifier ending in `_2` is actually part one. |
| [My Man Godfrey](https://archive.org/details/my-man-godfrey-4-k) | A 1936 comedy looks at poverty and class through the household of a wealthy family. |

## Access and evidence

The [Internet Archive advanced search interface](https://archive.org/advancedsearch.php) can return JSON. A [sample Prelinger query](https://archive.org/advancedsearch.php?q=collection%3Aprelinger%20AND%20mediatype%3Amovies&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=downloads&fl%5B%5D=licenseurl&rows=50&page=1&output=json) requests IDs, titles, downloads and licence URLs. For an individual item, [the metadata API](https://archive.org/metadata/plow_that_broke_the_plains) can also report credits, subjects, dates and file-level formats and durations. For a larger ingest, use the [cursor-based search API](https://github.com/jjjake/internetarchive/blob/master/internetarchive/search.py#L163-L191) or the [Internet Archive Python client](https://github.com/jjjake/internetarchive). Preserve identifiers and retrieve individual metadata only for selected items.

Direct archive.org requests returned HTTP 403 at the network proxy during this investigation. The sample URLs describe the integration path. The import used the following public metadata snapshots, whose contents were inspected and checked locally. Current playback, geographic restrictions and live search counts could not be checked directly.

- [Archive Watch](https://github.com/bhwilkoff/Archive-Watch/tree/24ef384b7d96ddde04e3b1fb3608394b6c777f87), revision `24ef384b7d96ddde04e3b1fb3608394b6c777f87`. Its [catalog index](https://raw.githubusercontent.com/bhwilkoff/Archive-Watch/24ef384b7d96ddde04e3b1fb3608394b6c777f87/catalog-index.json) contains 42,743 items across several collections. The 9.7 MB schema 18 JSON file lists field names separately from its rows. Use the index’s `id`, `contentType`, `title`, `director`, `year`, `minutes`, genre and status fields. The [language cache](https://github.com/bhwilkoff/Archive-Watch/blob/24ef384b7d96ddde04e3b1fb3608394b6c777f87/tools/.language_cache.json) provides some original-language codes. Archive Watch credits the Internet Archive, TMDb, OMDb, Wikidata, Wikimedia Commons, TVmaze and Library of Congress among others. The index’s [commit history](https://github.com/bhwilkoff/Archive-Watch/commits/main/catalog-index.json) showed several changes on December 28, 2026. This independent source can change its schema or selection.
- [Prelinger search response](https://github.com/yardenac/prelinger/blob/656c15bccd586ddc2276b9fc9bcbe06279a84ebb/all.json) from a February 2014 GitHub snapshot. It contains 6,308 entries, 6,301 with movie media type. Item IDs join it to the newer index. This supplies additional creator names, subjects and historical rights markers. Old download counts are only a selection aid. They do not establish current audience size or quality.

## Selection and grouping

The automatic film selection accepts entries dated 1895–1930 with a named director, at least ten minutes of runtime and 200 or more recorded rating votes. It checks the index’s playable flag and excludes records flagged against recommendation. The additional selections include titled newsreels with date-coded identifiers, documentary shorts through 1960, and Prelinger material with archival metadata. Reviewed picks include films outside those thresholds. Running times from the index are rounded to whole minutes. A silent film’s intertitles or a particular copy’s subtitles can differ from the original language.

The work ID uses the first selected Internet Archive identifier. Human review distinguishes alternate copies, ordered parts and unrelated works. [We Work Again](https://archive.org/details/WeWorkAg1930) has a [second listing](https://archive.org/details/we-work-again-1937_202506) with a different runtime. A runtime difference alone cannot establish a cut or restoration. The two parts of Work Pays America retain separate links. Part two was identified from the older Prelinger snapshot. Dated issues of World-Wide News Events remain separate. Frank Borzage’s 1929 film The River and Pare Lorentz’s later documentary share a title but have different creators, years and subjects. Five Archive links attached to matching Library of Congress works are excluded from this file.

An accessible listing does not establish reuse rights. Rights labels identify explicit archive markers where available. Verify the individual item, soundtrack, restoration, credits, territory and licence before reusing anything. No blanket licence is assumed for either third-party database. The extract uses bibliographic facts and original editorial notes for personal discovery.

## Reproduce the snapshot

Run `python3 video/archive.py` from `app/` to rebuild from pinned sources. The importer verifies SHA-256 checksums before writing. For an offline rebuild, supply `--directory PATH` containing the same three files named `films.json`, `lang.json` and `prelinger-data.json`, respectively. When updating a pin, recheck the field names, rights markers, alternate copies and changes to stable IDs.
