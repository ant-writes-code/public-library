# Category coverage

Of **114,797 works** in the bundled catalog, 110,709 appear in at least one area and 54,832 match a named topic. Of **528 topics**, 10 have no matches and 58 have only one or two.

| Area | Topics | ≤2 works | Works | Books | Ebooks | Audio | Videos | Datasets | Art |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| History & Civilizations | 113 | 6 | 31,790 | 27,343 | 25,538 | 3,071 | 1,031 | 2,581 | 835 |
| Literature & Fiction | 31 | 0 | 58,635 | 57,447 | 48,809 | 13,474 | 1,120 | 0 | 68 |
| Art & Design | 117 | 1 | 19,607 | 2,909 | 2,741 | 246 | 5 | 0 | 16,693 |
| Science & Nature | 25 | 1 | 6,168 | 5,473 | 4,861 | 1,074 | 590 | 98 | 7 |
| Mathematics & Technology | 16 | 1 | 2,861 | 2,007 | 1,928 | 163 | 549 | 296 | 9 |
| Philosophy & Religion | 13 | 0 | 12,210 | 12,046 | 9,831 | 2,948 | 6 | 0 | 158 |
| Economics & Business | 16 | 0 | 3,822 | 964 | 882 | 158 | 51 | 2,679 | 128 |
| Politics & Society | 69 | 4 | 6,628 | 6,310 | 5,651 | 998 | 107 | 153 | 58 |
| People & Biography | 146 | 2 | 11,726 | 9,613 | 8,124 | 2,222 | 142 | 5 | 1,966 |
| Geography & Travel | 228 | 60 | 33,454 | 27,901 | 27,098 | 2,713 | 174 | 2,762 | 2,617 |
| Film, Music & Performing Arts | 13 | 0 | 11,169 | 9,865 | 8,624 | 2,353 | 1,129 | 0 | 175 |
| Health & Everyday Life | 14 | 0 | 6,110 | 5,755 | 5,328 | 668 | 78 | 263 | 14 |
| **Whole catalog** | 528 | 68 | 114,797 | 92,755 | 77,756 | 20,673 | 2,534 | 2,815 | 16,693 |

A work counts once per area, even with several editions. The Books column includes audio-only works. Ebooks and Audio overlap when a book has both. Topics and works can belong to several areas. Category tags, video types and curated picks also place works in areas without a topic match.

The 4,088 works outside these areas remain searchable. Try **Other** (3,734) and **Reference** (354) in the Category filter.

## Topics with two or fewer works

Each topic appears once under its catalog type. Aliases share a topic. A keyword search can still find material outside these matches.

### 0 works (10 topics)

- **History** — Battle of Britain, Tet Offensive
- **Place** — Antigua and Barbuda, Brunei, Liechtenstein, Maldives, Nauru, Saint Kitts and Nevis, South Sudan, Tuvalu

### 1 work (34 topics)

- **Artist** — André Breton
- **Place** — Andorra, Bahrain, Burkina Faso, Burundi, Comoros, Djibouti, East Germany, Equatorial Guinea, Eritrea, Grenada, Guinea-Bissau, Jordan, Kazakhstan, Kiribati, Kosovo, Kuwait, Kyrgyzstan, Mauritania, North Korea, North Macedonia, Oman, Qatar, Republic of the Congo, Rwanda, Saint Lucia, San Marino, Slovakia, South Korea, Tajikistan, Timor-Leste, Trinidad and Tobago, Turkmenistan, United Arab Emirates

### 2 works (24 topics)

- **History** — Berlin Wall
- **Place** — Azerbaijan, Bangladesh, Bhutan, Botswana, Central African Republic, El Salvador, Eswatini, Lesotho, Malawi, Marshall Islands, Micronesia, Moldova, Palau, Saint Vincent and the Grenadines, Seychelles, Somalia, São Tomé and Príncipe, Tonga
- **Subject** — Machine learning, The Adams presidencies, The Bush presidencies, World population
- **US president** — William Henry Harrison

## Sources to investigate next

Places account for 59 of the 68 topics with two or fewer works.

1. **Give 8 empty place topics a starting point.** Try the [World Bank population series](https://data.worldbank.org/indicator/SP.POP.TOTL) via the Indicators API. Match countries by code, skip aggregates and add a chart only where observations exist.
2. **Add context for 25 places with datasets alone.** Look for local histories in [Library of Congress Country Studies](https://www.loc.gov/collections/country-studies/) and maps in [Wikimedia Commons](https://commons.wikimedia.org/). Check publication dates and historical borders before linking a work to a country.
3. **Find eyewitness material for Battle of Britain, Berlin Wall, and Tet Offensive.** Search the [US National Archives](https://catalog.archives.gov/) and [Imperial War Museums](https://www.iwm.org.uk/collections) for digitized footage and photographs. Verify the event in the caption and link to an accessible item page.
4. **Add a book on machine learning.** Check [An Introduction to Statistical Learning](https://www.statlearning.com/) for a freely accessible textbook. Group the R and Python editions under one work and label their different programming examples.

Check access and reuse terms per item. These are candidates for future imports.

## Repeat the check

From `app/`, run `python3 indexer.py` then `python3 benchmark/categories.py`. Review changes to this file after each import. Use `python3 benchmark/categories.py --check` to detect a difference without rewriting the report. Browser-only updates are excluded.

Track which topics gained a first work, which reached three works and which gained another format. Inspect the leading cards for changed topics and rerun the [685 search checks](README.md) with `npm run test:search`. More matches alone cannot establish relevance.
