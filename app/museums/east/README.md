# Met, Cleveland and Smithsonian source notes

The three JSON files in the parent directory are selections for discovery.
They contain factual catalog fields, local subject and movement assignments,
short original notes and museum links. The records are snapshots. They
do not represent the full collections or a live rights check.

## The Metropolitan Museum of Art

[The Met Open Access](https://github.com/metmuseum/openaccess) publishes
collection metadata under CC0. The 1,450 records in `met.json` come from
[an archived copy of the museum's data](https://github.com/avitalp/metmuseum-oa-explore/blob/90b629f89753f1da0450790f66b8e70c9de6348a/met_objects.sql.gz).
Only the catalog fields were read as text. Most entries were marked
as highlights by the museum. The selection includes additional woodblock
prints and works by artists such as Vermeer and Mucha. IDs use the object
number in the museum's collection URL. Each web preview uses the museum's
`web-large` rendition of a recorded image with the public-domain flag.
No image URL was inferred from the artist's age or the object's date.

To review an update, use the official MetObjects.csv or
[collection API](https://metmuseum.github.io/), matching the numeric
Object ID. Preserve qualifiers such as “Workshop of” in artist credits.
The library's separate illustrated selection can add other Met objects.

## Cleveland Museum of Art

[Cleveland Open Access](https://github.com/ClevelandMuseumArt/openaccess)
publishes CC0 metadata and identifies freely reusable images separately.
The 1,920 rows in `cma.json` are paintings and Japanese prints. They
join two archived extracts of public fields by accession number and
title. The [first](https://github.com/notbrent/art-slideshow/blob/13995fd1a563ae59b3076523e01afdd0032ca252/assets/catalogue.json)
provides the object type and CC0 image reference. The
[second](https://github.com/darshanlarekal/rehang/blob/6b1b1d4b1b9ef42b8045086c46f8f34c810e80bd/web/catalog.json.gz)
provides the cultural attribution, medium and artist. The museum's
`_web.jpg` preview replaces the large print rendition. The library
does not use third-party style predictions or copy curatorial prose.

For a refresh, match the accession number at the end of each museum
link to `accession_number` in the official export. Recheck the CC0 mark,
web image URL, creation date, credit and culture. The country facet
generally follows the museum's cultural attribution. It can differ
from the location where an artist worked. The Indian miniature subject
uses works on paper from the Mughal, Rajput, Pahari, Malwa and Rajasthan
traditions. Reviewed selections lead these results.

## Smithsonian American Art Museum

The 796 records in `saam.json` draw from the
[Smithsonian's 2017 American Art Museum export](https://github.com/Smithsonian/SAAM/tree/dbf80b1f95c943cd1f1c6210a3b04acb41308f02).
The object IDs and links are from WebObjCaption, with HTTPS for links.
WebMakers_view supplies artist credits, including co-creators.
TermsWithPathView_view supplies historical subjects. Exhibition labels
in WebObjDescription helped identify further context such as New Deal
commissions, the Dust Bowl and the Cold War. A creation year alone is
insufficient for such a connection. These rows make no assertion about
image reuse and include no preview URL.

For a refresh, compare the artwork's accession number in WebObjCaption
with the SAAM unit of [Smithsonian Open Access](https://github.com/Smithsonian/OpenAccess).
Keep the library's object ID stable and verify the canonical link.

## Maintenance

Edit the checked-in JSON snapshots alongside any source review.
Do not merge works on title alone. Keep different physical objects and
studies separate. Use display dates on cards. When a numeric sorting
year is available for a range, it is approximate. Image availability,
attributions, rights and URLs may change after the source snapshot.
Run `npm test` from `app/` and inspect changes in first results
before accepting new search judgments.
