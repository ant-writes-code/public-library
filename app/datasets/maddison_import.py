"""Extract annual runs from the 2023 Maddison Project workbook. Requires openpyxl."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.request import urlopen

import openpyxl

URL = "https://raw.githubusercontent.com/datasets/gdp-per-capita-long-run/92263f79a249059bedf9d1e35014aa16f656fe8e/archive/mpd2023_web.xlsx"
DIGEST = "ecc5916ca12789b983fc4be437f8a354bbf4291323605324ac3e0aea4c57cbb6"
COMMON = dict(source="Maddison Project", author="Jutta Bolt and Jan Luiten van Zanden",
              url="https://doi.org/10.34894/INZBF2", frequency="Annual",
              access="Maddison Project Database 2023 · CC BY 4.0. Cite the underlying country sources too.")
NOTE = "Historical estimates may be revised. Figures measure output per person, not its distribution."


def rows(workbook):
    citations = defaultdict(list)
    for sheet in ("Sources", "Maddison original sources"):
        for code, span, text, *_ in workbook[sheet].values:
            if code:
                current = "DNK" if code == "DEN" else code
            elif text and current and current != 'ISO code':
                citations[current].append(f"{span} · {text}" if span else str(text))
    data, names = defaultdict(dict), {}
    for code, name, region, year, gdp, population in workbook["Full data"].values:
        if not isinstance(year, int) or year < 1800 or not gdp:
            continue
        names[code] = name
        data[code][year] = gdp
    codes = ["USA", "CAN", "GBR"]
    years = list(range(1929, 1940))
    series = [dict(name=names[c], values=[round(100*data[c][y]/data[c][1929], 2) for y in years]) for c in codes]
    yield dict(**COMMON, id="maddison-recovery", title="Who recovered first? GDP per person",
               description="By 1934, British real GDP per person had passed its 1929 level. The US and Canada were still below it in 1939.",
               priority=2, start=1929, end=1939, places=[names[c] for c in codes], unit="Index · 1929 = 100",
               subjects=["Real GDP per capita", "Economic recovery", "Gross domestic product", "Economic growth"],
               categories=["Economics", "History"], chart=dict(labels=list(map(str, years)), series=series, baseline=0, focus=4),
               note="Each country’s real GDP per capita in 2011 international dollars is indexed to its own 1929 level. " + NOTE,
               credits=["US · Angus Maddison, Monitoring the World Economy (1995).",
                        "Canada · Statistics Canada, National Income and Expenditure Accounts, vol. 1 (1975), p. 323.",
                        "UK · C. H. Feinstein, National Income, Expenditure and Output of the United Kingdom, 1855–1965 (1972)."])
    for code, values in sorted(data.items()):
        # Keep the latest continuous annual run. Gaps in early benchmarks are common.
        last = first = max(values)
        while first-1 in values:
            first -= 1
        if last-first < 10:
            continue
        years = list(range(first, last + 1))
        name = names[code]
        yield dict(**COMMON, id=f"maddison-{code.lower()}", title=f"Real GDP per capita in {name}",
                   description=f"Compare annual output per person in {name} over time, adjusted for inflation and differences in purchasing power.",
                   categories=["Economics", "History"], subjects=["Gross domestic product", "Living standards", "Economic growth", code],
                   places=[name], start=first, end=last, unit="2011 international dollars per person",
                   chart=dict(labels=list(map(str, years)), series=[dict(name=name, values=[round(values[y], 2) for y in years])]),
                   note="The chart uses the latest uninterrupted annual run, rounded to two decimals. " + NOTE,
                   credits=citations[code] + ["Recent observations · The Conference Board Total Economy Database or UN national accounts. See the workbook’s Sources and Maddison original sources sheets."])


if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urlopen(URL, timeout=45).read()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected Maddison workbook")
    records = list(rows(openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)))
    Path(__file__).with_name("maddison.json").write_text("[\n" + ",\n".join(
        json.dumps(r, ensure_ascii=False) for r in records) + "\n]\n", encoding="utf8")
    print(len(records), "Maddison records")
