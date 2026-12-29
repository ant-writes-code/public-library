# Chicago and New York artwork selections

These are selected discovery records. Follow the museum link on each work for its current catalogue entry, attribution, availability and reproduction terms.

* The [Art Institute of Chicago public API data](https://github.com/art-institute-of-chicago/api-data) supplied the titles, artist credits and object numbers in [allArtworks.jsonl](https://github.com/art-institute-of-chicago/api-data/blob/cd77923dca17bf02dc4c9a109f16e660bd31e693/getting-started/allArtworks.jsonl). Its [sample highlights](https://github.com/art-institute-of-chicago/api-data/blob/cd77923dca17bf02dc4c9a109f16e660bd31e693/getting-started/someArtworks.csv) helped inform the selection. See the [AIC metadata terms](https://github.com/art-institute-of-chicago/api-data/blob/cd77923dca17bf02dc4c9a109f16e660bd31e693/json/info.json).
* The [Museum of Modern Art collection data](https://github.com/MuseumofModernArt/collection) is available under CC0, [DOI 10.5281/zenodo.25529495](https://doi.org/10.5281/zenodo.25529495). This selection uses the [2016 Artworks.csv export](https://github.com/MuseumofModernArt/collection/blob/8d8b7e6be0f7b49f79231cf97ed4f1e303c6d2f9/Artworks.csv), including only records marked catalogued with object URLs. It omits newer acquisitions. Some historical titles contain language of their time.
* Artist links use the National Gallery of Art’s [open data](https://github.com/NationalGalleryOfArt/opendata) via the library’s NGA snapshot. An exact normalized artist credit with a single corresponding artist QID supplies a link to Wikidata. The artist link is independent of the work’s movement.

The library adapted this metadata. The two tab-separated files give editorial topic associations and ranking by museum object number. The Chicago file adds medium, selected dates and geography. Some dates are approximate or apply to an entire print series. The series selections aim for one representative impression per composition. The first four-digit date in a record supplies its sort year. MoMA uses its collection date of creation field, which can include a place or later revisions. The generator normalizes selected artist names, simplifies classifications and adds brief original context for selected works.

MoMA's 302 hand-selected records are supplemented with other works for the selected artists, with up to 12 records per credit unless more were explicitly selected. Supplementary records do not automatically inherit a stylistic movement from the artist. Broader categories such as Women artists and American painting use the supplied artist data. Neither import grants image licenses or includes images. Separate open-access image data are joined by museum object number in the main catalogue.

## Rebuild these two files

The app reads the bundled JSON through the catalogue build. No download is needed for normal use. To regenerate these selections, download the two pinned public inputs above. From `app/`, run `python3 museums/modern/build.py /path/to/allArtworks.jsonl /path/to/Artworks.csv`. This reads the local `museums/nga.jsonl.gz` and writes `museums/aic.json` and `museums/moma.json`. Inspect title and attribution changes before switching to newer inputs. Historical links may have changed, and changes to a museum's export schema can require generator updates.

| Input | SHA-256 |
| --- | --- |
| allArtworks.jsonl | `2c4e7693735ec0b1a6b28262a540a971627738e1d5f9ccb46bd74971c209d83b` |
| Artworks.csv | `98ae08c7dfa404d7ff7b4b48d15d73d91e49f0e1103d6b74c292e474fd3bac59` |
