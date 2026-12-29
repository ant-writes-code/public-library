# Standard Ebooks selection

The curated sample in `books.json` links Project Gutenberg ebook IDs to matching
works published by [Standard Ebooks](https://standardebooks.org/). Each ID anchors a
work, even when the two providers use different translators or source editions.
Where the Standard Ebooks collation credits a Gutenberg source, the corresponding
numbers appear separately in `edition.based_on`.

Titles, author names, abstracts, credited contributors, Wikipedia links and edition
URLs come from each [publisher repository](https://github.com/standardebooks).
To trace any book, remove `https://standardebooks.org/ebooks/` from its
`edition.url`, replace slashes with underscores, and append the result to
`https://github.com/standardebooks/`. For example, the entry for Gutenberg 1342
comes from [Pride and Prejudice](https://github.com/standardebooks/jane-austen_pride-and-prejudice).

* `src/epub/content.opf` contains the bibliographic fields and credit metadata.
* `src/epub/images/cover.svg` contains the publisher’s cover. The small WebP
  thumbnails were rendered with Inkscape and ImageMagick at 240 × 360 pixels.
* `src/epub/text/colophon.xhtml` identifies the cover artist and original artwork.
* The publishers dedicate their contributions to the public domain under
  [CC0](https://creativecommons.org/publicdomain/zero/1.0/). They believe the source
  artwork and texts are in the public domain in the US. Rights elsewhere may differ.
  See each repository’s LICENSE.md and the [publisher’s policy](https://standardebooks.org/uncopyright).

Work dates and categories are editorial. Dates use the original work’s publication
history, including serial and multi-volume releases. Some early or uncertain dates are
omitted. The selection and the reading lists in `enrich/collections/` are maintained
by hand and are independent of the provider's own collections. Updating the larger
Gutenberg and LibriVox catalog snapshots leaves these records intact.
