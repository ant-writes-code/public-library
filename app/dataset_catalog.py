"""Validate provider snapshots and build searchable, dated topic associations."""
import json
from hashlib import sha256
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).parent / "datasets"
HOSTS = {
    "NBER Macrohistory": ("github.com", "www.nber.org"),
    "Maddison Project": ("doi.org",),
    "Our World in Data": ("github.com", "ourworldindata.org"),
    "NOAA": ("www.ncei.noaa.gov",),
    "IPUMS NHGIS": ("www.nhgis.org",),
    "BEA": ("www.bea.gov", "github.com"),
    "BLS": ("data.bls.gov", "github.com"),
    "Census Bureau": ("www.census.gov", "github.com"),
    "Federal Reserve Board": ("www.federalreserve.gov", "fraser.stlouisfed.org", "github.com"),
    "New York Fed": ("www.newyorkfed.org",),
    "US Treasury": ("home.treasury.gov", "github.com"),
    "OMB": ("www.whitehouse.gov", "github.com"),
    "USGS": ("www.usgs.gov", "github.com"),
    **{agency: ("github.com",) for agency in (
        "GCAT", "CDC", "NASA Ozone Watch", "HUD", "NIFC", "FAOSTAT", "Met Office", "World Bank", "UN DESA", "UCDP")},
}


def reviewed_charts():
    """One fingerprint per reviewed edition, selection and credit block."""
    return dict(line.split() for line in (ROOT / "reviewed.sha256").read_text().splitlines())


def chart_digest(data):
    keys = ("source", "url", "landing", "unit", "places", "start", "end", "frequency",
            "access", "note", "credits", "chart")
    selected = {key: data.get(key) for key in keys}
    return sha256(json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_review(ident, data, reviewed):
    if data.get("chart") and (not data.get("credits") or reviewed.get(ident) != chart_digest(data)):
        raise ValueError(f"Unreviewed chart or changed credits for {ident}. See datasets/PUBLIC.md.")


# Give the first two rows a mix of subjects even as providers add new series.
FEATURED_CHARTS = {ident: rank for rank, ident in enumerate((
    "gcat-orbit", "maddison-recovery", "owid-2659", "board-bank-suspensions",
    "owid-2855", "noaa-pcp-ok-ks-tx", "fred-gdpca", "owid-1902",
    "treasury-yield-curve", "fred-indpro", "owid-2723", "fred-unrate",
    "fred-cpiaucns", "fred-houst", "fred-gdpc1",
), 1)}

# Dates and a relevant measure are both required. Geographic constraints keep,
# for example, California rainfall out of results about the Dust Bowl.
PLAINS = {"Oklahoma", "Texas", "Kansas", "Nebraska", "Colorado", "Great Plains", "Southern Great Plains"}
DEPRESSION = "The Great Depression"
# Highlight especially useful comparisons on first opening the card. Store dates
# here rather than positions so extending a snapshot cannot shift a baseline.
HIGHLIGHTS = {
    "nhgis-dust-bowl-population": ("1930", "1940"),
    "noaa-pcp-ok-ks-tx": (None, "1936"),
    "noaa-panhandle-drought": (None, "1934-08"),
}
ALIASES = {
    "Global financial crisis": ["Great Recession", "2008 financial crisis"],
    "World War II": ["WWII", "Second World War"],
    "COVID-19": ["Coronavirus pandemic"],
}


def contexts(row):
    start, end = row["start"], row["end"]
    if row.get("chart"):
        # A topic lead should actually show relevant observations when opened.
        dates = row["chart"]["labels"]
        start, end = int(dates[0][:4]), int(dates[-1][:4])
    terms = " ".join([row["title"], *row["subjects"]]).lower()
    places = set(row["places"])
    us = "United States" in places
    matches = []

    def covers(first, last):
        return start <= last and end >= first

    def add(name, year, reason):
        matches.append(dict(name=name, year=max(start, min(year, end)), reason=reason,
                            aliases=ALIASES.get(name, [])))

    plains = bool(places & PLAINS) and row["source"] in ("NOAA", "IPUMS NHGIS")
    drought = plains and re.search(r"rainfall|drought|precipitation|dust bowl", terms)
    macro = re.search(r"\bgdp\b|gross (domestic|national) product|industrial production|unemployment rate|"
                      r"consumer prices?\b|\bcpi\b|factory payrolls|factory employment|money supply|suspended banks|"
                      r"bank suspensions|banking crisis|stock (prices|market)|business failures|factory working hours", terms)
    if covers(1929, 1939) and (drought or "great depression" in terms or
                               (macro and (us or row["source"] == "NBER Macrohistory"))):
        if drought:
            reason = "Compare conditions on the Great Plains during the 1930s with the surrounding years."
        elif row["source"] == "Maddison Project":
            reason = "Compare real output per person before and after the 1929 crash."
        else:
            reason = "This economic series covers part of the 1929–39 downturn and recovery."
        add(DEPRESSION, 1933, reason)
    if covers(1930, 1939) and drought:
        add("Dust Bowl", 1936, "These Great Plains observations cover the drought years of the 1930s.")
    if covers(1929, 1930) and us and re.search("stock prices|stock market|common stocks", terms):
        add("Wall Street crash", 1929, "US share prices around the stock market crash of 1929.")
    if covers(1940, 1945) and macro and (us or row["source"] == "NBER Macrohistory"):
        add("World War II", 1943, "Compare wartime output, prices or employment with nearby years.")
    if covers(2007, 2009) and us and (macro or re.search("house price|mortgage|housing starts|foreclosure", terms)):
        add("Global financial crisis", 2008, "US economic indicators around the 2007–09 financial crisis.")
    if covers(2020, 2021) and us and (macro or re.search("mortality|life expectancy|hospital", terms)):
        add("COVID-19", 2020, "This series can be compared across the first pandemic years.")
    return matches


def validate(row):
    ident = row["id"]
    if "chart" in row and row["source"] in {"NBER Macrohistory", "FRED", "IPUMS NHGIS"}:
        raise ValueError(f"Public catalog requires a link-only dataset for {ident}. See datasets/PUBLIC.md.")
    if row["source"] not in HOSTS:
        raise ValueError(f"Unknown dataset source for {ident}")
    if not re.fullmatch("[a-z]+-[a-z0-9-]+", ident) or not all(row.get(k) for k in
            ("title", "description", "categories", "author", "unit", "places", "frequency", "note", "access")):
        raise ValueError(f"Missing dataset fields for {ident}")
    for link in [row["url"], row.get("landing", row["url"]), *(v["url"] for v in row.get("variants", []))]:
        url = urlsplit(link)
        if url.scheme != "https" or url.netloc not in HOSTS[row["source"]]:
            raise ValueError(f"Invalid dataset URL for {ident}: {link}")
    if not 1 <= row["start"] <= row["end"] <= 2100:
        raise ValueError(f"Invalid coverage for {ident}")
    if "observationYears" in row:
        years = row["observationYears"]
        step = {"Decennial": 10, "Every five years": 5}.get(row["frequency"])
        if (not step or len(years) < 2 or not row["start"] <= years[0] < years[-1] <= row["end"]
                or years != list(range(years[0], years[-1] + 1, step))):
            raise ValueError(f"Invalid observation years for {ident}")
    chart = row.get("chart")
    if chart is not None:
        labels = chart["labels"]
        if (not 2 <= len(labels) <= 400 or not 1 <= len(chart["series"]) <= 4 or
                labels != sorted(set(labels)) or any(
                    not re.fullmatch(r"\d{4}(?:[- ](?:0[1-9]|1[0-2]|Q[1-4]))?", label)
                    or not row["start"] <= int(label[:4]) <= row["end"] for label in labels)):
            raise ValueError(f"Invalid dates for {ident}: {labels[:2]} to {labels[-2:]}")
        # Equal spacing in the SVG must correspond to equal periods.
        def period(label):
            months = int(label[:4]) * 12
            if "Q" in label:
                return months + 3 * int(label[-1])
            return months + (int(label[-2:]) if "-" in label else 0)
        steps = {period(b) - period(a) for a, b in zip(labels, labels[1:])}
        expected = {"Annual": 12, "Monthly": 1, "Quarterly": 3, "Decennial": 120, "Every five years": 60}
        if steps != {expected.get(row["frequency"])}:
            raise ValueError(f"Irregular chart intervals for {ident}")
        for line in chart["series"]:
            if (not line["name"] or len(line["values"]) != len(labels) or
                    not all(isinstance(x, (int, float)) and math.isfinite(x) for x in line["values"])):
                raise ValueError(f"Invalid measurements for {ident}")
        for key in ("baseline", "focus"):
            if key in chart and not 0 <= chart[key] < len(labels):
                raise ValueError(f"Invalid chart position for {ident}")


def works():
    seen = set()
    reviewed = reviewed_charts()
    for file in sorted(ROOT.glob("*.json")):
        for row in json.loads(file.read_text(encoding="utf8")):
            if row.get("chart") and row["id"] in HIGHLIGHTS:
                chart = row["chart"]
                for field, date in zip(("baseline", "focus"), HIGHLIGHTS[row["id"]]):
                    if date:
                        chart[field] = chart["labels"].index(date)
            validate(row)
            check_review(row["id"], row, reviewed)
            if row["id"] in seen:
                raise ValueError(f"Duplicate dataset {row['id']}")
            seen.add(row["id"])
            row["contexts"] = contexts(row)
            work = {k: row.pop(k) for k in ("id", "title", "author", "description", "subjects", "categories")}
            if work["id"] in FEATURED_CHARTS:
                row["priority"] = FEATURED_CHARTS[work["id"]]
            if "priority" in row:
                work["priority"] = row.pop("priority")
            aliases = [name for c in row["contexts"] for name in [c["name"], *c["aliases"]]]
            if row["frequency"] in ("Decennial", "Every five years") and row.get("chart"):
                row["observationYears"] = list(map(int, row["chart"]["labels"]))
            if "United States" in row["places"]:
                aliases += ["US", "USA"]
            work["subjects"] = list(dict.fromkeys([*work["subjects"], *aliases]))
            work.update(dataset=row, editions=[], recordings=[], languages=[])
            yield work


def search_terms(data):
    # Include years of coverage in the index only. For sparse snapshots use
    # actual observation years, so the 1930 census doesn't match 1934.
    years = data.get("observationYears", range(data["start"], data["end"] + 1))
    return [data["source"], data["frequency"], data["unit"], *data["places"],
            *(v["label"] for v in data.get("variants", [])), *map(str, years)]
