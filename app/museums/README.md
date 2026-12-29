# Artwork discovery

The six collections contribute 16,693 distinct listings. These are selected snapshots. New selections, updated museum records, images and Wikidata links ship with a new build. The weekly book and film feeds leave artwork untouched. Follow the object link for the current museum record.

| Primary museum | Listings |
| --- | ---: |
| National Gallery of Art | 10,640 |
| Cleveland Museum of Art | 1,920 |
| The Metropolitan Museum of Art | 1,579 |
| Museum of Modern Art | 1,354 |
| Smithsonian American Art Museum | 796 |
| Art Institute of Chicago | 404 |

## Finding art

Use Artwork to explore by museum, movement or tradition, artist, medium, country, period and public-domain status. The artist menu offers a selection of creators. Search also covers other credits. Missing dates and countries are common. Country includes places of creation and cultural associations supplied by the providers. Period filters use a representative year, often the first year of a range. Artist and movement dates in topic guides provide context.

Most significant starts with curated highlights, then uses selection ranks from the snapshots, with titles breaking ties. A work can have several movements. The index uses explicit object tags, selected historical associations and exact artist credits or aliases. A portrait of an artist and another artist's study after a painting do not inherit the original creator's credit. A date alone cannot place a work in an event.

The provider and object ID identify a museum record. Repeated records for the same object contribute a single listing. Verified impressions of The Great Wave and Melencolia I and two casts of Unique Forms of Continuity in Space share listings with separate museum links and dates. Filters recognize either museum. Matching titles or a common Wikidata ID can represent different studies, impressions, panels, or parts of a series. Library retains separate records when the relationship is unclear.

## Source data and rights

* [National Gallery of Art open data](https://github.com/NationalGalleryOfArt/opendata) provides CC0 metadata in objects.csv, objects_terms.csv, published_images.csv and constituents.csv. The selection covers accessioned paintings, selected styles and historical subjects. The importer maps museum style labels such as Fauve to common search terms and adds reviewed object-specific tags. It uses only primary images marked open access for online previews.
* [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) provides CC0 structured data. Artist and work identifiers come from the National Gallery export. The importer joins 433 work IDs to genre labels in a [Wikidata extract from World Paintings Index](https://github.com/GunwantBhambra/world-paintings-index/tree/50bf660d20cfbde5ef96ffa250df22cdc638a80b). These subjects are searchable offline. Work and artist links open separate Wikidata pages.
* The [550 Years of Color snapshot](https://github.com/BerniceS-PS/550-years-of-color/tree/866d6408cf048a06b14944bfe52e378bd470337c) contributes museum object numbers, supplementary painting metadata and CC0 public-domain thumbnails from Chicago, the Met and the National Gallery. The importer reads the factual data and converts images to small WebP previews. The museum, artist and work are credited on the corresponding cards.
* [Met, Cleveland and Smithsonian notes](east/README.md) and [Chicago and MoMA notes](modern/README.md) detail the sources, historical exports, selection and refresh steps. The museum metadata licenses and the rights to individual images are separate.

Library includes only images eligible for the top 100 in at least one movement, or the medium for an unclassified work. Images share the overall 150 MB budget with book covers. For this release, 259 art previews use about 3 MB. Online thumbnails are optional. Enabling them lets the browser request available open previews from the National Gallery, Met and Cleveland as cards enter view. The setting resets on reload. The providers can see the requested image and network address. Some historical links may have changed. Artwork remains searchable offline when images are unavailable.

## Refreshing the source files

For a maintainer rebuild of the National Gallery and supplementary data, put the four CSVs from the Gallery's data directory alongside the two snapshot archives from the revisions linked above. Name the GitHub source tarballs wd.tar.gz for World Paintings Index and 550.tar.gz for 550 Years of Color. Run `python3 museums/snapshot.py /path/to/inputs` with ImageMagick's `convert` available. Existing converted thumbnails are reused. Follow the other source notes above and check changes in object identities, dates, permissions, topic assignments and image links. Run `npm test` and `python3 portable/test_artwork.py dist/Library.html`. Ordinary builds use the checked-in files without downloading any inputs.
