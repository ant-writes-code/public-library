# Popularity and optional context

The application can use `books.json` offline. Each key is a Project Gutenberg ebook number. A count belongs to that Gutenberg release. A missing count means the release was absent from this snapshot.

## Bundled data

- `downloads` is Gutenberg's approximate [rolling 30-day count](https://www.gutenberg.org/help/bibliographic_record.html) as captured by the [March 9, 2026 mirror release](https://github.com/GnikDroy/gutenberg_api/releases/tag/1.0.2%2Bdb). There are 77,977 counts, including non-text records that the main catalog import may exclude. Treat these counts as a historical popularity signal. They say nothing about audio quality or cumulative readership.
- The 9,159 article links were explicitly labeled as Wikipedia pages for the work or book by Gutenberg. [Gutenberg dedicates its catalog metadata to the public domain](https://www.gutenberg.org/policy/robot_access.html#how-to-get-catalog-data).
- The selected Open Library work IDs were matched by hand from [Open Library's own book selections](https://github.com/internetarchive/openlibrary/blob/d9941d6191d7744524fb756f9760902a7eca2e6e/openlibrary/plugins/openlibrary/home_genre_covers.json).
- The Wikidata QIDs come from GITenberg metadata for [Treasure Island](https://github.com/GITenberg/Treasure-Island_120/blob/master/metadata.yaml), [Wuthering Heights](https://github.com/GITenberg/Wuthering-Heights_768/blob/master/metadata.yaml), [Pride and Prejudice](https://github.com/GITenberg/Pride-and-Prejudice_42671/blob/master/metadata.yaml), [A Room with a View](https://github.com/GITenberg/A-Room-with-a-View_2641/blob/master/metadata.yaml) and [Beyond Good and Evil](https://github.com/GITenberg/Beyond-Good-and-Evil_4363/blob/master/metadata.yaml).

Run `python3 signals/snapshot.py` to reproduce the same snapshot. It verifies the compressed release SHA-256 against the published checksum and reads the database in temporary storage. Allow 600 MB of temporary disk space. You can supply an existing copy using `--archive path/to/db.sqlite3.xz`. This operation is unnecessary for normal startup.

## Optional network enrichment

From `app/`, set `CONTACT` to a contact email or project URL you can include in the API user agent, then run one command.

```sh
python3 signals/refresh.py --ids 84 1342 --contact "$CONTACT"
python3 signals/refresh.py --top 10 --contact "$CONTACT"
```

This sends public work IDs, article titles and your user agent to en.wikipedia.org, www.wikidata.org and openlibrary.org. No reading history or saved list is transmitted. The script accepts 1–50 IDs per invocation. It spaces calls to each host by at least 1.1 seconds and skips that host for the rest of the run if throttled. Use `--force` only when you need to refresh before the 30-day cache expires.

The script starts from explicit English article links where available. It rejects disambiguation pages and conflicting IDs. It looks for Wikidata's P648 property, retains only unambiguous Open Library work IDs, and falls back to an exact Gutenberg ID match. It can add an article introduction and revision, a Wikidata link, and Open Library's first publication year and rating statistics. Older data survives failed requests. The resulting local file `signals/online.json` is excluded from Git.

Wikipedia text is by the linked Wikipedia contributors, generally licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Each excerpt is stored with the source revision. Keep the attribution and license alongside excerpts when using this data. Wikidata statements are CC0.

The remote services are optional. Unit tests exercise matching and caching using simulated responses so the tests can run offline.
