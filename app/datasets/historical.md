# Twelve charts from US government publications

Start with **US bank suspensions in the Great Depression**. From 1929 to 1933,
annual suspensions rose from 659 to 4,000. Now open **Deposits in suspended US banks**.
Most banks that suspended operations in 1933 were outside the Federal Reserve System,
yet member banks held most of the affected deposits. Some banks reopened, and
depositors could recover funds. A deposit balance alone cannot tell us how much
people eventually lost.

The charts use specific federal tables and Library calculations. The basis for
US reuse is [17 USC § 105](https://www.copyright.gov/title17/92chap1.html#105)
for US government works. A federal site can also host material from other
publishers. The selection below limits the import to the identified agency
observations. Archive links point to copies of the publications for verification.
The charts contain no FRED, NBER Macrohistory or IPUMS NHGIS observations.

## Bank suspensions and deposits, 1921–1936

Credit the Board of Governors of the Federal Reserve System,
[Bank Suspensions, 1921–1936](https://fraser.stlouisfed.org/files/docs/historical/banksusp/frbull_banksus_193712.pdf),
*Federal Reserve Bulletin*, December 1937. The [archived scan](https://github.com/rlqxsys/gec2110-bank-runs/blob/5ae675b5414fb1bfbcc7116044bcf3912528c20c/assets/bulletin.pdf)
identifies the Board as author. See the [Board’s reuse guidance](https://www.federalreserve.gov/disclaimer.htm)
and [archived copyright section](https://github.com/datasets/us-industrial-production/blob/8dd83d4185a5c88ac5ac1931d6f26dd4752cfedc/archive/frb-website-policies.html#L1359-L1371).

Library transcribed table 3 on page 1209 and table 9 on page 1213. The importer
checks all annual and column totals, combines national and state member banks
and combines nonmember state and private banks. These annual series have their
own listings. The monthly historical series remain separate links.

A suspension could be temporary or permanent. The Board excluded mutual savings
banks and closures lasting only for a bank holiday. The 1933 total includes banks
still unlicensed on June 30. Deposits are in thousands of current dollars. The
Board lacked figures for 115 of the 599 suspended private banks across the period.

## Residents of seven states

Credit the US Census Bureau, [2020 Census apportionment file](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment.csv).
The [input](https://github.com/NatBonnet/eds-213-final-project/blob/3490623dc7f9e2467ab20dbb26fcaf6e6e29a3fa/data/raw/apportionment.csv)
matches a [second archived copy](https://github.com/evapphilips/congressional-apportionment/blob/6b9f7320e1ee65fe4e8b922b92d2853fc4302a66/data/apportionment.csv)
byte for byte. Library takes each state's *Resident Population*, divides it
by that state's first count, multiplies by 100 and rounds to one decimal place.

- The Pacific Coast comparison covers California, Oregon and Washington. This
  file starts in 1910, so the chart uses 1910 as the baseline and ends in 1930.
- The Sun Belt comparison covers Arizona, Florida, Texas and New York from 1940
  through 2010. Each starts at 100 in 1940.

The two listings retain their earlier identifiers for saved items. Their
observations and credit come entirely from the Census Bureau file.

## Five measures of industrial production

Credit the US Geological Survey, [Historical Statistics for Mineral and Material
Commodities in the United States, Data Series 140](https://doi.org/10.3133/ds140).
The [workbooks](https://github.com/datasets/us-mineral-statistics/tree/85f024c9e2f2efa43b4722e85413cf7bad613a51/archive/xlsx)
include source notes for each field. See the [USGS copyright and credits policy](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)
and the [archive’s source notes](https://github.com/datasets/us-mineral-statistics/blob/85f024c9e2f2efa43b4722e85413cf7bad613a51/archive/PROVENANCE.md).

| Measure | Workbook | Sheet and column | Years |
| --- | --- | --- | --- |
| Raw steel | `ds140-iron-steel-2021.xlsx` | Steel, C | 1900–2021 |
| Pig iron | `ds140-iron-steel-2021.xlsx` | Pig Iron, B | 1911–2021 |
| Iron ore, gross weight | `ds140-iron_ore-2021.xlsx` | Iron ore, B | 1900–2021 |
| Primary refined copper | `ds140-copper-2020.xlsx` | Copper, B | 1900–2020 |
| Primary refined lead | `ds140-lead-2021.xlsx` | Lead, B | 1900–2021 |

All five use metric tons. The production columns cite *Mineral Resources of
the United States*, *Minerals Yearbook* and, for recent lead figures, *Mineral
Commodity Summaries*. The importer skips pig iron for 1900–1910 because those
figures came from the International Iron and Steel Institute. It omits all price
columns. Raw steel through 1932 includes estimates. Copper and lead measure
metal content from primary refining.

## National accounts, 1929–1950

Credit the US Bureau of Economic Analysis, National Income and Product Accounts,
November 25, 2026 release. See [BEA’s reproduction policy](https://www.bea.gov/help/faq/145),
[archived release and policy](https://github.com/datasets/us-gambling-spending/blob/0f89650632e54aa84cc019b4793abfc36c7e6f97/archive/PROVENANCE.md)
and [series register](https://github.com/datasets/us-gambling-spending/blob/0f89650632e54aa84cc019b4793abfc36c7e6f97/archive/SeriesRegister.txt).
Three charts use annual figures from the Depression through the early postwar years.

- Gross national product uses line 4 of tables 1.7.5 and 1.7.6. Library indexes
  current dollars (A001RC) and chained 2017 dollars (A001RX) separately to
  1929 = 100 and rounds to one decimal place.
- The GNP implicit price deflator uses table 1.1.9, line 27 (A001RD), with 2017 = 100.
- Government consumption and gross investment uses table 1.1.5, lines 22, 23
  and 26 (A822RC, A823RC and A829RC), in millions of current dollars. The
  published total can differ slightly from the sum of the rounded components.

## Rebuilding the snapshot

The app reads `historical.json` offline. From `app/`, maintainers can run
`python3 datasets/historical_import.py` and `python3 -m unittest test_historical`.
The importer verifies SHA-256 checksums of the pinned source files. The Board
transcription is in the script. The annual accounts reuse the download and
checksum in `federal_import.py`.

For an offline rebuild, pass `--directory PATH` to the importer. Put
`apportionment.csv` and the four listed workbooks directly under that directory,
with the BEA file at `us-gambling-spending/archive/NipaDataA.txt` beneath it.
Keep these input files outside the repository.
