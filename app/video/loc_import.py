"""Reproduce the curated Library of Congress film selection from pinned catalog facts."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from urllib.request import urlopen

DJ = "LibraryOfCongress/citizen-dj/216bda2dc80b4ec53b3d279d67923eea020dcce7"
STREET = "benjaminbreen/historicalstreetview/26057e6a0bd5c19376cb087097b681f93a1aa18a"
ROOM = "jtmlis/loc.gov_marc21_offline/b38021d26d781d4300c3f8f2e19ed68449f843a1"
ARCHIVE = "bhwilkoff/Archive-Watch/24ef384b7d96ddde04e3b1fb3608394b6c777f87"
LOC = "Library of Congress"
NSR = "National Screening Room"
DOC = "Documentary"
HIST = "Historical footage"
WPA = "Works Progress Administration"
OWI = "U.S. Office of War Information"
WARS = "World War II|Second World War|1940s"
DEPRESSION = "The Great Depression|New Deal|1930s|Franklin D. Roosevelt|FDR"
BIOGRAPH = "American Mutoscope and Biograph Company"
EDISON = "Thomas A. Edison, Inc."
CHECK = "Check item rights"
# Display title, primary credit, format, extra categories, editorial keywords, short description.
# The National Screening Room subset selected by Citizen DJ has its own rights statement.
GOV = {
    "2007640253": ("The River", "Pare Lorentz", DOC, "Nature Agriculture Economics",
        DEPRESSION + "|Farm Security Administration|TVA|conservation",
        "How did farming and logging upstream change life along the Mississippi? Lorentz traces erosion and flooding across the river basin in this New Deal film."),
    "2001642615": ("A Better America", WPA, DOC, "Economics Politics",
        DEPRESSION + "|WPA|unemployment|jobs|public works|infrastructure",
        "A 1937 view of how the Works Progress Administration presented its public works program to Americans during the Great Depression."),
    "2001642607": ("A Better New York", WPA, DOC, "Economics Politics",
        DEPRESSION + "|WPA|unemployment|jobs|public works|infrastructure",
        "A closer look at New Deal projects in New York State, produced during the Great Depression. Compare the national perspective in A Better America."),
    "2001642585": ("About Faces", "U.S. Public Health Service", "Film", "Medicine Education", "teeth|public health", ""),
    "2001642592": ("The Arm Behind the Army", "U.S. War Department", DOC, "Business Economics", WARS + "|home front|labor", ""),
    "2001642606": ("Black Marketing", OWI, "Film", "Economics Law", WARS + "|rationing|black market", ""),
    "2001642620": ("Bomber", OWI, DOC, "Technology", WARS + "|aviation|aircraft production", ""),
    "2001642627": ("The Calls That Cure", OWI, "Film", "Medicine Technology", WARS + "|telephone|health", ""),
    "2001642629": ("Carry the Fight", "U.S. Coast Guard", DOC, "", WARS + "|submarines", ""),
    "2018601440": ("The Adventures of Junior Raindrop", "Clancy Carl Stearns", "Film", "Nature Education",
        "animation|watershed|water cycle|U.S. Forest Service", "An animated lesson on land management follows a raindrop through a watershed."),
    "2020600701": ("Henry Browne, Farmer", "Roger Barlow", DOC, "Agriculture Sociology",
        WARS + "|Black history|African American history|Canada Lee|farm families", "A wartime documentary about a Black farming family and its part in the food supply."),
    "2020600703": ("When Work Is Done", OWI, "Film", "Sociology", WARS + "|Alabama|home front", ""),
    "2020600704": ("Negro Colleges in War Time", OWI, DOC, "Education",
        WARS + "|Black history|African American history|HBCUs", "A wartime U.S. government film on historically Black colleges. The title reflects the period in which it was produced."),
    "2020600729": ("Film Communiqué No. 4", "U.S. Army Signal Corps", HIST, "", WARS + "|Pacific theater|newsreel", ""),
    "mbrs00009301": ("The Memphis Belle: A Story of a Flying Fortress", "William Wyler", DOC, "Technology",
        WARS + "|aviation|B-17|bombers|Eighth Air Force", "Wyler follows an American bomber crew during the air war over Europe."),
    "mbrs01840194": ("For Health and Happiness", "Cornell University", DOC, "Agriculture Education Medicine",
        "public health|nutrition|U.S. Department of Agriculture|child development", "A 1941 educational film on childhood nutrition and health."),
    "mbrs01964101": ("Communism", "U.S. Department of the Army", "Film", "Politics Education", "Cold War|political ideology", ""),
    "mbrs02319804": ("The Atom Comes to Town", "U.S. Chamber of Commerce", DOC, "Science Technology",
        "atomic energy|nuclear power|Michael Nebbia", "A business perspective on atomic energy in the 1950s."),
}
# Further National Screening Room selections from an archived Library of Congress results page.
MORE = {
    "2011600300": ("American Scrapbook", "General Electric", "Film", "Technology", "railroads|transportation|jet propulsion", ""),
    "fia55000092": ("Manchukuo", "Julien Bryan", DOC, "Politics", "Manchuria|Japan|China|Japanese occupation|1930s|industry", "A 1938 view of Japanese-occupied Manchuria, from mines and factories to schools and hospitals."),
    "mp76000092": ("Americanism Wins, Coolidge Elected", "Kinograms Publishing Corp.", HIST, "Politics", "Calvin Coolidge|Massachusetts|elections", ""),
    "mp76000116": ("Jamestown Exposition, 1907", BIOGRAPH, HIST, "Politics", "Theodore Roosevelt|Virginia|Norfolk", ""),
    "mp76000258": ("International Naval Review, Hampton Roads, Virginia, 1907", LOC, HIST, "", "Theodore Roosevelt|Atlantic Fleet|Jamestown Exposition", ""),
    "mp76000090": ("The Forbidden City, Pekin", "Raymond Ackerman", HIST, "Travel Art", "Beijing|China|Imperial Palace|architecture", ""),
    "00694187": ("A Day with Thomas A. Edison", "Bray Studios", DOC, "Technology Biography", "inventions|electricity|manufacturing|General Electric",
        "A portrait of Edison at work, including a visit to a factory making incandescent light bulbs."),
    "fia54000311": ("The Living Cell", "Encyclopaedia Britannica Films", "Film", "Science Education", "biology|cell division|microscopy", ""),
    "91789743": ("Ghosts", "George Nichols", "Film", "Drama", "Henrik Ibsen|adaptation|silent film", ""),
    "87706576": ("To Live as Free Men", "Hathen Productions", DOC, "Education Sociology", "African American history|Penn School|South Carolina|slavery", ""),
    "2017604960": ("All My Babies: A Midwife’s Own Story", "George C. Stoney", DOC, "Medicine Education", "Mary Coley|Georgia|public health|midwifery",
        "A training film follows midwife Mary Coley in Georgia. Includes detailed footage of childbirth."),
    "00694425": ("San Francisco Earthquake and Fire, April 18, 1906", LOC, HIST, "Nature", "California|disaster|earthquake|fire",
        "Footage of the city's destruction after the earthquake and fire. Compare the street scenes filmed days earlier in A Trip Down Market Street Before the Fire."),
    "00694308": ("The Stenographer’s Friend", EDISON, "Film", "Business Technology", "dictation|office work|Edison business phonograph", ""),
    "97516784": ("Buy an Electric Refrigerator", LOC, "Film", "Business Technology", "advertising|commercial|1920s|refrigeration", ""),
    "94515531": ("Land of the Free", "Wilding Picture Productions", "Film", "Business Economics", "automotive industry|Chrysler|American industry", ""),
    "98515836": ("Behind Your Radio Dial", "NBC", DOC, "Technology", "National Broadcasting Company|radio|television|broadcasting", ""),
}
STREETS = {
    "1897_chicago_madison": (EDISON, "Chicago|Illinois|cable cars"),
    "1897_seattle_first_ave": (EDISON, "Seattle|Washington|Klondike gold rush"),
    "1898_la_spring_st": (EDISON, "Los Angeles|California|streetcars"),
    "1900_paris_champs_elysees": (EDISON, "Paris|France|Arc de Triomphe"),
    "1900_sf_chinatown": (BIOGRAPH, "San Francisco|California|Chinese Americans"),
    "1902_nyc_lower_broadway": (BIOGRAPH, "New York City|Manhattan|streetcars"),
    "1903_nyc_union_square": (BIOGRAPH, "New York City|Manhattan|streetcars"),
    "1903_sf_market_parade": (BIOGRAPH, "San Francisco|Theodore Roosevelt|California"),
    "1904_nyc_williamsburg": (BIOGRAPH, "New York City|Brooklyn|Manhattan|East River"),
    "1906_sf_market_street": ("Miles Brothers", "San Francisco|California|earthquake|cable car"),
}
ALTERNATES = {
    "mbrs01840194": ("ForHealt1941", "Prelinger Archives", "Prelinger copy"),
    "mbrs02319804": ("the-atom-comes-to-town-1957", "Internet Archive", "Archive copy"),
    "2007640253": ("79074TheRiver_201601", "Internet Archive", "Mississippi River documentary"),
    "mbrs00009301": ("memphis-4k", "Internet Archive", "Archive copy"),
    "00694408": ("MarketStreet19064KScan20181016", "Prelinger Archives", "Market Street scan"),
}
PRIORITY = {"2007640253": 1, "2001642615": 3, "2001642607": 6, "00694408": 8, "mbrs00009301": 10}


def fetch(repo, path):
    with urlopen(f"https://raw.githubusercontent.com/{repo}/{path}", timeout=60) as response:
        return response.read().decode("utf-8")


def work(code, year, entry, label=NSR, rights=CHECK, language="English"):
    title, author, kind, categories, tags, description = entry
    url = f"https://www.loc.gov/item/{code}/"
    video = dict(source=LOC, url=url, label=label, language=language, rights=rights)
    record = dict(id="loc-" + code, title=title, author=author, year=int(year), kind=kind,
                  categories=["History", *categories.split()], subjects=tags.split("|"), videos=[video])
    if description:
        record["description"] = description
    if code in PRIORITY:
        record["priority"] = PRIORITY[code]
    return record


def street_record(name):
    row = json.loads(fetch(STREET, f"pilot/production/meta/{name}.json"))
    meta = row["meta"]
    code = re.fullmatch(r"https?://www.loc.gov/item/(\d+)/", row["source_url"])[1]
    author, keywords = STREETS[name]
    description = ("Ride down San Francisco’s Market Street from a cable car, four days before the earthquake."
                   if code == "00694408" else "")
    title = "A Trip Down Market Street Before the Fire" if code == "00694408" else meta["title"]
    entry = (title, author, HIST, "Travel", keywords + "|early cinema|street scenes", description)
    return work(code, meta["date"], entry, NSR if code == "00694408" else "Early motion pictures",
                language="Silent")


def catalog():
    records = {}
    government = json.loads(fetch(DJ, "data/metadata/loc-national-screening-room.json"))
    for _, file, year, _, topics, url, _ in government["items"]:
        code = file.removesuffix(".mp4")
        if url != f"http://www.loc.gov/item/{code}/":
            raise ValueError(code)
        item = work(code, year, GOV[code], rights="U.S. public domain per Library of Congress Citizen DJ")
        for index in topics:
            tag = government["groups"]["subjects"][index]
            if tag not in item["subjects"]:
                item["subjects"].append(tag)
        records[code] = item
    listing = fetch(ROOM, "collections/national-screening-room/index.html")
    for section in listing.split("<div class='item-description'>")[1:]:
        excerpt = section.split("</div>", 1)[0]
        code = re.search(r"https://www.loc.gov/item/(\w+)/", excerpt)[1]
        if code in MORE:
            year = re.search(r"\b(?:18|19)\d{2}\b", excerpt.split("Date:")[-1])[0]
            language = "Silent" if int(year) < 1927 else "English"
            records[code] = work(code, year, MORE[code], language=language)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for item in pool.map(street_record, STREETS):
            records[item["id"][4:]] = item
    if len(records) != len(GOV) + len(MORE) + len(STREETS):
        raise ValueError("Incomplete film selection")

    archive = json.loads(fetch(ARCHIVE, "catalog-index.json"))
    copies = {row[0]: dict(zip(archive["fields"], row)) for row in archive["items"]
              if row[0] in {entry[0] for entry in ALTERNATES.values()}}
    for code, (identifier, source, label) in ALTERNATES.items():
        item = records[code]
        copy = copies[identifier]
        if copy["year"] != item["year"] or not copy["playable"]:
            raise ValueError(identifier)
        item["videos"].append(dict(source=source, url="https://archive.org/details/" + identifier,
                                   language="Unknown" if code == "mbrs02319804" else item["videos"][0]["language"],
                                   rights="Marked public domain in the archive snapshot" if code == "mbrs01840194" else CHECK,
                                   label=label, seconds=copy["minutes"] * 60))
    return sorted(records.values(), key=lambda item: (item.get("priority", 21), item["title"]))


if __name__ == "__main__":
    output = json.dumps(catalog(), ensure_ascii=False, indent=2)
    Path(__file__).with_name("loc.json").write_text(output + "\n", encoding="utf-8")
