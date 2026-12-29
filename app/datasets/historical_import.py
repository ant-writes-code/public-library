"""Rebuild historical charts using the government publications in historical.md."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile


# Transcribed from the Federal Reserve Bulletin, December 1937.
# Year, total, member national, member state, nonmember state, private.
SUSPENSIONS = (  # Table 3, page 1209
    (1921, 505, 52, 19, 390, 44),
    (1922, 366, 49, 13, 281, 23),
    (1923, 646, 90, 32, 501, 23),
    (1924, 775, 122, 38, 578, 37),
    (1925, 618, 118, 28, 433, 39),
    (1926, 976, 123, 35, 766, 52),
    (1927, 669, 91, 31, 514, 33),
    (1928, 498, 57, 16, 406, 19),
    (1929, 659, 64, 17, 547, 31),
    (1930, 1350, 161, 27, 1104, 58),
    (1931, 2293, 409, 107, 1697, 80),
    (1932, 1453, 276, 55, 1085, 37),
    (1933, 4000, 1101, 174, 2616, 109),
    (1934, 57, 1, 0, 43, 13),
    (1935, 34, 4, 0, 30, 0),
    (1936, 44, 1, 0, 42, 1),
)
DEPOSITS = (  # Table 9, page 1213, thousands of current dollars
    (1921, 172188, 20777, 17363, 125159, 8889),
    (1922, 91182, 20197, 7113, 61964, 1908),
    (1923, 149601, 34244, 12559, 101025, 1773),
    (1924, 210151, 64890, 13645, 123888, 7728),
    (1925, 167555, 55574, 9883, 94547, 7551),
    (1926, 260378, 43998, 23466, 183517, 9397),
    (1927, 199329, 45547, 17942, 131503, 4337),
    (1928, 142386, 36483, 10247, 92710, 2946),
    (1929, 230643, 41614, 16459, 164858, 7712),
    (1930, 837096, 170446, 202399, 448989, 15262),
    (1931, 1690232, 439171, 293957, 935947, 21157),
    (1932, 706188, 214150, 55153, 429079, 7806),
    (1933, 3596698, 1610549, 783399, 1189469, 13281),
    (1934, 36937, 40, 0, 35456, 1441),
    (1935, 10015, 5313, 0, 4702, 0),
    (1936, 11306, 507, 0, 10728, 71),
)


def record(key, title, source, author, url, landing, credit, description,
           subjects, unit, note, years, lines, baseline, focus, *, states=(), priority=None):
    chart = dict(labels=list(map(str, years)), baseline=years.index(baseline), focus=years.index(focus),
                 series=[dict(name=name, values=values) for name, values in lines.items()])
    row = dict(id=key, title=title, source=source, author=author, url=url, landing=landing,
               description=description, categories=["History", "Sociology" if states else "Economics"],
               subjects=subjects, places=["United States", *states], start=years[0], end=years[-1],
               frequency="Decennial" if states else "Annual", unit=unit, note=note,
               access="US public domain. Credit the original agency and identify any calculations.",
               credits=[f"{author}. {credit}"], chart=chart)
    if priority:
        row["priority"] = priority
    return row


def bank_lines(rows, totals):
    if [r[0] for r in rows] != list(range(1921, 1937)) or any(r[1] != sum(r[2:]) for r in rows):
        raise ValueError("Bank table row does not match the reported year or total")
    if tuple(map(sum, zip(*(r[1:] for r in rows)))) != totals:
        raise ValueError("Bank table does not match published column totals")
    return {"Total": [r[1] for r in rows], "Fed members": [r[2] + r[3] for r in rows],
            "Nonmembers": [r[4] + r[5] for r in rows]}


def banks():
    settings = dict(
        source="Federal Reserve Board", author="Board of Governors of the Federal Reserve System",
        url="https://github.com/rlqxsys/gec2110-bank-runs/blob/5ae675b5414fb1bfbcc7116044bcf3912528c20c/assets/bulletin.pdf",
        landing="https://fraser.stlouisfed.org/files/docs/historical/banksusp/frbull_banksus_193712.pdf",
        subjects=["Great Depression", "Bank suspensions", "Banking crisis", "Bank runs", "Bank holidays"],
        years=range(1921, 1937), baseline=1929, focus=1933,
    )
    credit = "Bank Suspensions, 1921–1936. Federal Reserve Bulletin, December 1937, "
    notes = ("Excludes mutual savings banks and closures limited to a bank holiday. The 1933 count "
             "includes banks still unlicensed on June 30. Groups reflect Federal Reserve membership.")
    yield record(
        "board-bank-suspensions", "US bank suspensions in the Great Depression",
        credit=credit + "table 3, p. 1209. Library grouped the four classes by Fed membership.",
        description="How quickly did the banking crisis spread? Compare the 659 suspensions in 1929 "
                    "with 4,000 in 1933. Some banks later reopened.",
        unit="bank suspensions", note=notes, priority=4,
        lines=bank_lines(SUSPENSIONS, (14943, 2719, 592, 11033, 599)), **settings)
    yield record(
        "board-suspended-deposits", "Deposits in suspended US banks",
        credit=credit + "table 9, p. 1213. Library grouped the four classes by Fed membership.",
        description="How much money did banks hold when they closed? In 1933, Fed members held "
                    "most of those deposits even though more nonmember banks suspended operations.",
        unit="thousands of current US dollars",
        note="Deposits measure balances at risk. Customers could recover funds. Figures were missing "
             "for 115 private banks across the period. " + notes, priority=18,
        lines=bank_lines(DEPOSITS, (8511885, 2803500, 1463585, 4133541, 111259)), **settings)


CENSUS = ("NatBonnet/eds-213-final-project", "3490623dc7f9e2467ab20dbb26fcaf6e6e29a3fa")
USGS = ("datasets/us-mineral-statistics", "85f024c9e2f2efa43b4722e85413cf7bad613a51")
CHECKSUMS = {
    "apportionment.csv": "d9be9c833ad936ee309a83fa6428a3ae2f82d5d8e5b2c69c4d6ff1e79ba57fcd",
    "ds140-copper-2020.xlsx": "8c5e3682ceae94a06146c4b5000c4499521b02fcbd7dda5954e9ac4eb17ffc3f",
    "ds140-iron-steel-2021.xlsx": "b666e19fcd643188dc2626736bb3d203877153634e2aff16645a1d8e08c4fa8e",
    "ds140-iron_ore-2021.xlsx": "6cca49247916618a45305573cdbe56f27e139a2dc362a2e8be126b5dcfe816f3",
    "ds140-lead-2021.xlsx": "4e896ac3d43d77c1cd0700afbbbd16575a0ab81ee22edce0f833fd46a0b63332",
}


def read_file(archive, path, directory):
    repo, revision = archive
    if directory is None:
        with urlopen(f"https://raw.githubusercontent.com/{repo}/{revision}/{path}", timeout=60) as response:
            data = response.read()
    else:
        data = (directory / Path(path).name).read_bytes()
    if sha256(data).hexdigest() != CHECKSUMS[Path(path).name]:
        raise ValueError(f"Unexpected content in {path}")
    return data, f"https://github.com/{repo}/blob/{revision}/{path}"


def index(values):
    return [round(v * 100 / values[0], 1) for v in values]


def populations(directory):
    data, url = read_file(CENSUS, "data/raw/apportionment.csv", directory)
    counts = {(r["Name"], int(r["Year"])): int(r["Resident Population"].replace(",", ""))
              for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))) if r["Geography Type"] == "State"}
    for key, title, desc, tags, states, years in [
        ("nhgis-western", "Population growth on the Pacific Coast, 1910–1930",
         "California more than doubled in population in two decades. How quickly did its neighbors grow?",
         ["Pacific Coast", "American West", "Westward expansion"],
         ["California", "Oregon", "Washington"], range(1910, 1931, 10)),
        ("nhgis-sun-belt", "The postwar population boom in the Sun Belt",
         "Compare Arizona, Florida and Texas with New York as the US population shifted south and west.",
         ["Sun Belt", "Postwar", "World War II", "Migration", "Suburbanization"],
         ["Arizona", "Florida", "Texas", "New York"], range(1940, 2011, 10)),
    ]:
        lines = {state: index([counts[state, y] for y in years]) for state in states}
        yield record(
            key, title, "Census Bureau", "US Census Bureau", url,
            "https://www.census.gov/data/tables/2020/dec/2020-apportionment-data.html",
            "2020 Census apportionment file, Resident Population. Library calculated the indexes.",
            desc, ["Census", "Population change", *tags], f"{years[0]} = 100",
            f"Each state starts at 100 in {years[0]}. An index of 200 means twice as many residents. "
            "Counts reflect births, deaths and migration. Census methods changed over time.",
            years, lines, years[0], years[-1], states=states)


def production(data, sheet, column, years):
    """Read only the pinned USGS workbooks' numeric year and production cells."""
    with ZipFile(io.BytesIO(data)) as book:
        table = ET.fromstring(book.read(f"xl/worksheets/sheet{sheet}.xml"))
    cells = {c.get("r"): c.findtext("{*}v") for c in table.iterfind(".//{*}c")
             if c.get("t", "n") == "n"}
    values = {}
    for key, year in cells.items():
        if key.startswith("A") and year and int(year) in years:
            values[int(year)] = int(cells[column + key[1:]])
    return [values[y] for y in years]


def minerals(directory):
    specs = [
        ("steel", "Raw steel", "iron-steel-2021", 3, "C", 1900, 2021,
         "Steel mills produced less than a quarter as much steel in 1932 as in 1929. "
         "Follow the recovery through World War II.",
         "Raw steel measures the first solid form of steel. USGS estimated output for 1900–1932. "
         "The published totals include stainless steel starting in 1942."),
        ("pig-iron", "Pig iron", "iron-steel-2021", 1, "B", 1911, 2021,
         "Blast furnaces turn iron ore into pig iron, a material used in steelmaking. "
         "Compare the slump in the early 1930s with wartime demand.",
         "Primary pig iron output. This selection begins in 1911, when the source switches to federal reports."),
        ("iron-ore", "Iron ore", "iron_ore-2021", 1, "B", 1900, 2021,
         "US mines produced about 74 million metric tons of iron ore in 1929. "
         "By 1932 the total had fallen below 10 million.",
         "These figures measure the gross weight of ore. The amount of iron in a ton of ore can vary."),
        ("copper", "Primary refined copper", "copper-2020", 1, "B", 1900, 2020,
         "Follow the copper supply from US refineries as output fell during the Depression "
         "and recovered by World War II.",
         "Tons of copper content from primary refining. Copper recovered from old scrap is counted separately."),
        ("lead", "Primary refined lead", "lead-2021", 1, "B", 1900, 2021,
         "How did US lead refining change between the Depression and the war years? "
         "Move ahead to see primary production reach zero.",
         "Tons of lead content from primary refining. The USGS reports recycled lead separately. "
         "Recycling continued after primary production fell to zero."),
    ]
    books = {}
    for key, product, workbook, sheet, column, start, end, desc, note in specs:
        if workbook not in books:
            books[workbook] = read_file(USGS, f"archive/xlsx/ds140-{workbook}.xlsx", directory)
        data, url = books[workbook]
        years = range(start, end + 1)
        values = production(data, sheet, column, years)
        yield record(
            "usgs-" + key, product + " production in the United States", "USGS", "US Geological Survey",
            url, "https://www.usgs.gov/centers/national-minerals-information-center/"
                 "historical-statistics-mineral-and-material-commodities",
            "Historical Statistics for Mineral and Material Commodities in the United States, Data Series 140. "
            f"Workbook ds140-{workbook}, sheet {sheet}, column {column}.",
            desc, [product, "Metals", "Industrial production", "Manufacturing", "Great Depression", "World War II"],
            "metric tons", note, years, {product: values}, 1929, 1933 if key == "lead" else 1932)


def accounts(directory):
    if __package__:
        from . import federal_import as federal
    else:
        import federal_import as federal
    repo = "us-gambling-spending"
    revision, path, _ = federal.INPUTS[repo]
    years = range(1929, 1951)
    values = {code: {} for code in ("A001RC", "A001RX", "A001RD", "A822RC", "A823RC", "A829RC")}
    for r in federal.rows(repo, directory):
        code = r["%SeriesCode"]
        if code in values and int(r["Period"]) in years:
            values[code][int(r["Period"])] = float(r["Value"].replace(",", ""))

    def series(code):
        return [values[code][y] for y in years]

    settings = dict(source="BEA", author="US Bureau of Economic Analysis",
                    url=f"https://github.com/datasets/{repo}/blob/{revision}/{path}", landing=federal.NIPA,
                    years=years, baseline=1929)
    credit = "National Income and Product Accounts, November 25, 2026 release, "
    topics = ["Great Depression", "World War II", "Gross national product", "GNP"]
    yield record(
        "bea-gnp-recovery", "US gross national product before and after the 1929 crash",
        credit=credit + "tables 1.7.5 and 1.7.6, line 4 (A001RC and A001RX). Library calculated the indexes.",
        description="US output fell and so did prices. Compare the drop in the dollar value of production "
                    "with the smaller decline after adjusting for inflation.",
        subjects=topics + ["Recession", "Recovery"], unit="1929 = 100",
        note="GNP tracks production by US residents, including abroad. Each line divides annual GNP by "
             "its 1929 value and multiplies by 100. The adjusted series uses chained 2017 dollars.",
        lines={"Current dollars": index(series("A001RC")), "Inflation-adjusted": index(series("A001RX"))},
        focus=1933, **settings)
    yield record(
        "bea-gnp-prices", "US prices from the Depression to the postwar boom",
        credit=credit + "table 1.1.9, line 27 (A001RD).",
        description="How far did prices fall after 1929? Follow a broad measure of prices across the "
                    "economy as they recovered during World War II.",
        subjects=topics + ["Inflation", "Deflation", "Prices"], unit="2017 = 100",
        note="The GNP implicit price deflator compares current-dollar output by US residents with "
             "inflation-adjusted output. Its scope extends beyond consumer purchases.",
        lines={"GNP price deflator": series("A001RD")}, focus=1933, **settings)
    yield record(
        "bea-government-purchases", "US government purchases from the Depression through World War II",
        credit=credit + "table 1.1.5, lines 22, 23 and 26 (A822RC, A823RC and A829RC).",
        description="In 1929, state and local governments bought more goods and services than the federal government. "
                    "See how the balance shifted as the US entered World War II.",
        subjects=["Great Depression", "World War II", "New Deal", "Government spending", "Public investment"],
        unit="millions of current US dollars",
        note="Government consumption and gross investment include public services and purchases such as "
             "equipment. Transfers to households are excluded. Rounding can affect totals.",
        lines={"Total": series("A822RC"), "Federal": series("A823RC"), "State and local": series("A829RC")},
        focus=1943, **settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, help="Use local copies of the pinned inputs (see historical.md).")
    args = parser.parse_args()
    rows = [*banks(), *populations(args.directory), *minerals(args.directory), *accounts(args.directory)]
    output = Path(__file__).with_name("historical.json")
    output.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n",
                      encoding="utf-8")


if __name__ == "__main__":
    main()
