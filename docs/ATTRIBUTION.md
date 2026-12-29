# Sources and licenses

Library is an independent discovery tool. The providers below do not sponsor or endorse it. Follow each work’s link for access, local availability and current rights. Public access alone does not establish permission to redistribute a work, translation, recording or dataset.

The application includes catalog records, selected illustrations and chart excerpts. Books, audiobook tracks, films and lectures stay with their providers. The source notes below are also included in **About Library → Credits and license text** in the download. The [content license](LICENSE-CONTENT.md) explains the boundary between original work and third-party material.

## Catalog and illustrations

| Material | Credit and handling |
| --- | --- |
| Books | Project Gutenberg dedicates its catalog metadata to the public domain. The datasets CSV mirror uses PDDL. Project Gutenberg is a registered trademark. Recording credits come from LibriVox via Wistful Books and Wordtrail. See [catalog sources](../app/data/SOURCES.md). |
| Editions and covers | Standard Ebooks contributors publish their contributions under CC0. We selected editions and resized cover previews. Underlying artwork can have separate rights. See [edition provenance](../app/enrich/SOURCES.md). Six featured illustrations and the home landscape were generated for Library. |
| Popularity and identifiers | Gutenberg download counts, Open Library identifiers, Wikidata and Wikipedia links have separate [source notes](../app/signals/README.md). Release builds omit the optional local article enrichment. |
| Video | [Video selections](../app/video/README.md) reference the Internet Archive, Prelinger Archives, Library of Congress, MIT OpenCourseWare, Open Yale Courses, NASA and Wikimedia Commons. Catalog links confer no rights to reproduce recordings. The video illustrations are drawn locally. |
| Museum records | The Met, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian American Art Museum and Museum of Modern Art provide metadata. Wikidata contributes CC0 identifiers and subjects. See [museum sources](../app/museums/README.md) for each export. |
| Museum thumbnails | Selected open-access images from the Met, Chicago and National Gallery come through the 550 Years of Color snapshot. The application uses small WebP conversions. Each listing links to the museum and credits the artist. Other records may be text only. |
| Maps | Natural Earth geometry via world-atlas, adapted to a simplified world map. See the [atlas credits and license](atlas.md). |

## Numerical sources

Library adapts excerpts into charts with units, dates and source links. Some comparisons use a common base year, grouping or rounding. A chart can cover less than the full series. The same discovery card can link to a source without containing observations.

* Jutta Bolt and Jan Luiten van Zanden, [Maddison Project Database 2023](https://doi.org/10.34894/INZBF2), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Library selected years and countries and calculated relative recovery indexes. See the country credits on the charts and the [history notes](../app/datasets/history.md).
* NOAA National Centers for Environmental Information, [Climate at a Glance](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/). Selected annual and regional comparisons, with units and transformations described in the [geographic notes](../app/datasets/geo.md).
* [US agency series](../app/datasets/federal.md), [historical statistics](../app/datasets/historical.md) and [Treasury rates](../app/datasets/README.md) use independently sourced tables. The chart credits identify the edition and calculations. Some internal bookmark IDs retain a prior provider’s prefix.
* [International and US indicators](../app/datasets/indicators.md) include selected fields from the [Our World in Data archive](../app/datasets/owid.md) and separate editions from other producers. The credits for each chart identify the source, selections, applicable terms and changes.
* [NBER Macrohistory](../app/datasets/history.md), [IPUMS NHGIS](../app/datasets/geo.md), the New York Fed and other Our World in Data entries appear as links without observations. See the [public dataset review](../app/datasets/PUBLIC.md) for the distinction. Check the producer’s terms before reusing its material.

## Software and fonts

React, React DOM and Scheduler use MIT. DM Sans and Source Serif 4 use the SIL Open Font License. Lucide and its Feather-derived icons carry ISC and MIT notices. See [the bundled license texts](THIRD_PARTY_NOTICES.txt).

For a credit correction, send the work title, provider link, proposed credit and supporting source through the project’s issue tracker. For sensitive matters follow [SECURITY.md](SECURITY.md).
