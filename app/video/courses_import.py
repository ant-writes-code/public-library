"""Rebuild the selected university series from pinned metadata, without downloading any media."""

import html
import json
import re
from pathlib import Path
from urllib.request import urlopen

out = Path(__file__).resolve().parent


def read(path):
    with urlopen("https://raw.githubusercontent.com/" + path, timeout=45) as response:
        return response.read().decode("utf-8")


YALE_SERIES = "Danijel-Korent/open-education/7f93512814e1c40d2d7dc2570f4e91e21feb5d1c/README.md"
YALE_ASTRONOMY = (
    "devvspaces/oplearn/a4446d29be40a83509c3bc0c785277e22ec0058c/"
    "src-tauri/src/services/fixtures/providers/yale_course.html"
)

MIT = "MIT OpenCourseWare"
YALE = "Open Yale Courses"
courses = []


def add(code, title, author, year, cats, subject, source, videos, priority=None, desc=None):
    subjects = [code, source, *subject.split("|")]
    c = {
        "id": "course-" + ("mit" if source == MIT else "yale") + "-" + code.lower().replace(" ", "-").replace(".", "-"),
        "title": title,
        "author": author,
        "kind": "Course",
        "categories": cats.split(","),
        "subjects": subjects,
        "videos": [],
    }
    if priority:
        c["priority"] = priority
    if desc:
        c["description"] = desc
    if year:
        c["year"] = int(year)
    for name, url in videos:
        if re.match(r"^[-_a-zA-Z0-9]{11}$", url):
            url = "https://www.youtube.com/watch?v=" + url
        if not re.fullmatch(
            r"https://(?:www\.youtube\.com/(?:watch\?v=[\w-]{11}|playlist\?list=PL[\w-]+)|oyc\.yale\.edu/[a-z0-9/-]+)",
            url,
        ):
            raise ValueError(f"Unexpected link for {code}")
        c["videos"].append(
            {
                "label": name,
                "url": url,
                "source": source,
                "language": "English",
                "rights": "CC BY-NC-SA with exceptions. Check item credits.",
            }
        )
    courses.append(c)


GALLERIES = {
    "18.06": "mattbertorg1/18-06-linear-algebra-spring-2010_ddd7705e3ecf4c6c9fa2ef2ffae84d5a/2ea668317bd469e1a06fbfcc36904dafe34d3dcd/18-06-linear-algebra-spring-2010/content/sections/video-lectures/_index.md",
    "14.01": "mattbertorg1/14-01-principles-of-microeconomics-fall-2018_32d6b40013a4416d99159bac50a12bba/fe4426c1907870d076e1f504d468979801dbd7ab/14-01-principles-of-microeconomics-fall-2018/content/sections/lecture-videos/_index.md",
    "14.73": "mattbertorg1/14-73-the-challenge-of-world-poverty-spring-2011_967599dddea94c4c9d633e71cac89f20/0831dc4f429341fa239706f6c05b2ea342b8fccc/14-73-the-challenge-of-world-poverty-spring-2011/content/sections/video-lectures/_index.md",
    "16.885J": "mattbertorg1/16-885j-aircraft-systems-engineering-fall-2005_749bb73244754132a04b49dbcf890c48/eff451108ce57e007a7ffb009cfbc92ebc9dfd04/16-885j-aircraft-systems-engineering-fall-2005/content/sections/video-lectures/_index.md",
    "18.01": "mattbertorg1/18-01-single-variable-calculus-fall-2006_6702a3f9b8484551b37417fb14705aee/86f8f56b51d491615cb83709f80f7807f55fa49a/18-01-single-variable-calculus-fall-2006/content/sections/video-lectures/_index.md",
    "18.650": "mattbertorg1/18-650-statistics-for-applications-fall-2016_bcdc843d622a4c638284d7442fa1a9e9/f69a493d3efd2f41b49e2b83445d7cbc851e5014/18-650-statistics-for-applications-fall-2016/content/sections/lecture-videos/_index.md",
    "2.627": "mattbertorg1/2-627-fundamentals-of-photovoltaics-fall-2013_6c20668d77314f68998a7ca309010ef9/2b5fbdba29d79f480f16c73fb303e6cd7cf47c3b/2-627-fundamentals-of-photovoltaics-fall-2013/content/sections/lecture-videos-slides/_index.md",
    "21L.011": "mattbertorg1/21l-011-the-film-experience-fall-2013_4684c612364c4627a06684bd8fd89450/28894726f6cdc9f486a3853df857eb6eece667ef/21l-011-the-film-experience-fall-2013/content/sections/lecture-videos-notes/_index.md",
    "4.241J": "mattbertorg1/4-241j-theory-of-city-form-spring-2013_350a6882a4134d3190a209eebf755a97/39eb605752aa3d274d5c2bd6d01bfb9fe513c5c7/4-241j-theory-of-city-form-spring-2013/content/sections/video-lectures/_index.md",
    "5.61": "mattbertorg1/5-61-physical-chemistry-fall-2017_c710a4f3824c4fa3b50fb1854c00009c/5586a543f335db2155fa0eedbeff1c9b731a86e9/5-61-physical-chemistry-fall-2017/content/sections/lecture-videos/_index.md",
    "5.95J": "mattbertorg1/5-95j-teaching-college-level-science-and-engineering-spring-2009_0afdcb7cf4504f2f9743f755c773fcf2/ad599b31424286c0edc954ee063d7809e30586dd/5-95j-teaching-college-level-science-and-engineering-spring-2009/content/sections/video-discussions/_index.md",
    "6.0002": "mattbertorg1/6-0002-introduction-to-computational-thinking-and-data-science-fall_302b94bbf38944c69a38df1770e8cc05/a8a166ab36ed6da3dfc7872557886bcc7806aaa7/6-0002-introduction-to-computational-thinking-and-data-science-fall-2016/content/sections/lecture-videos/_index.md",
    "6.006": "mattbertorg1/6-006-introduction-to-algorithms-fall-2011_3ce762a9b1da4b76b1de797f10d11b1d/f8ff53f0f4ba090f6453d1f38a744df35b469f0e/6-006-introduction-to-algorithms-fall-2011/content/sections/lecture-videos/_index.md",
    "6.034": "mattbertorg1/6-034-artificial-intelligence-fall-2010_fccc394585bb4d45bfb8b5f049a107e7/7afa29e10cb33465454175d7655e774b9f4cad41/6-034-artificial-intelligence-fall-2010/content/sections/lecture-videos/_index.md",
    "8.286": "mattbertorg1/8-286-the-early-universe-fall-2013_4bbd081160be46db98cb058ef6311363/54e291484e0c64dd5cfcb8b4ef0cda9632a6450a/8-286-the-early-universe-fall-2013/content/sections/video-lectures/_index.md",
    "8.962": "mattbertorg1/8-962-general-relativity-spring-2020_403af1ddaa0644b9b7d707bfab82ffee/2cfb650c9d285934bae67dc9b7f413c67d0c1884/8-962-general-relativity-spring-2020/content/sections/video-lectures/_index.md",
    "STS.081": "mattbertorg1/sts-081-innovation-systems-for-science-technology-energy-manufactur_ee85b897ab7c4916b8ffba3f8264757b/ea26b716eb9cbce38d64a778d654fa0b96ba48de/sts-081-innovation-systems-for-science-technology-energy-manufacturing-and-health-spring-2017/content/sections/lecture-videos/_index.md",
}


def mit(code, title, author, cats, keywords, priority=None, desc=None):
    path = GALLERIES[code]
    year = path.split("/content/")[0][-4:]
    data = read(path)
    links = re.findall(
        r'video-gallery-item [^\n]*?title="(.*?)" description=".*?" thumbnail="https?://img.youtube.com/vi/([_A-Za-z0-9-]+)',
        data,
    )
    if not links or len(links) != data.count("video-gallery-item"):
        raise ValueError(f"Unexpected MIT video gallery for {code}")
    add(code, title, author, year, cats, keywords, MIT, [(html.unescape(t), y) for t, y in links], priority, desc)


def yale(code, cats, keywords, priority=None, desc=None, clips=None):
    title, author, year, url = metadata[code]
    if code == "ASTR 160":
        title = "Frontiers and Controversies in Astrophysics"
        videos = [
            ("Lecture " + n + ": " + html.unescape(name), "https://oyc.yale.edu/astronomy/astr-160/lecture-" + n)
            for n, name in re.findall(
                'href="/astronomy/astr-160/lecture-(\\d+)" hreflang="en">([^<]+)</a>', read(YALE_ASTRONOMY)
            )
        ]
        if len(videos) != 24:
            raise ValueError("Incomplete Yale astronomy index")
    else:
        videos = clips or []
        label = "Lecture series · " + year
        if code == "ECON 252":
            year = None
        if "/lecture-1" in url:
            label = "Start with lecture 1"
        videos.append((label, url))
    add(code, title, author, year, cats, keywords, YALE, videos, priority, desc)


if __name__ == "__main__":
    mit(
        "18.06",
        "Linear Algebra",
        "Gilbert Strang",
        "Mathematics",
        "Matrices|Geometry|Eigenvalues|Vector spaces",
        5,
        "Start with a system of equations and see how to draw it, solve it, and use it to model networks. These lectures were recorded in 1999 for an earlier edition of the course.",
    )
    mit(
        "14.01",
        "Principles of Microeconomics",
        "Jonathan Gruber",
        "Economics,Business",
        "Labor markets|Supply and demand|Health economics",
    )
    mit(
        "14.73",
        "The Challenge of World Poverty",
        "Esther Duflo and Abhijit Banerjee",
        "Economics,Sociology",
        "Development economics|Education|Microfinance|Global health",
        13,
        "What changes when families have better access to credit, health care or schooling? Duflo and Banerjee compare evidence from field studies.",
    )
    mit(
        "16.885J",
        "Aircraft Systems Engineering",
        "MIT and NASA guest speakers",
        "Technology,Science,History",
        "Space shuttle|Aerospace|Engineering|Spaceflight",
    )
    mit("18.01", "Single Variable Calculus", "David Jerison", "Mathematics", "Differentiation|Integrals|Functions")
    mit("18.650", "Statistics for Applications", "Philippe Rigollet", "Mathematics", "Probability|Inference|Regression")
    mit(
        "2.627",
        "Fundamentals of Photovoltaics",
        "Tonio Buonassisi",
        "Technology,Science",
        "Energy|Solar cells|Electricity",
    )
    mit(
        "21L.011",
        "The Film Experience",
        "David Thorburn",
        "Art,History",
        "Cinema|Movies|Hollywood|Silent film",
        9,
        "Follow the rise of cinema through silent comedy, studio-era Hollywood, Italian neorealism and the French New Wave. Some lectures come from an earlier course offering.",
    )
    mit(
        "4.241J", "Theory of City Form", "Julian Beinart", "Art,History,Sociology", "Cities|Urban planning|Architecture"
    )
    mit("5.61", "Physical Chemistry", "Robert Field and Troy Van Voorhis", "Science", "Quantum mechanics|Spectroscopy")
    mit(
        "5.95J",
        "Teaching College-Level Science and Engineering",
        "Sanjoy Mahajan",
        "Education,Science",
        "Teaching|Pedagogy",
    )
    mit(
        "6.0002",
        "Introduction to Computational Thinking and Data Science",
        "John Guttag and Eric Grimson",
        "Technology,Mathematics",
        "Computer science|Python|Optimization|Modeling",
    )
    mit(
        "6.006",
        "Introduction to Algorithms",
        "Erik Demaine and Srini Devadas",
        "Technology,Mathematics",
        "Computer science|Data structures|Programming",
    )
    mit(
        "6.034",
        "Artificial Intelligence",
        "Patrick H. Winston",
        "Technology,Science",
        "Machine learning|Computer science|Neural networks",
    )
    mit("8.286", "The Early Universe", "Alan Guth", "Science", "Space|Astronomy|Physics|Cosmology|Big Bang")
    mit("8.962", "General Relativity", "Scott Hughes", "Science,Mathematics", "Spacetime|Gravity|Physics|Black holes")
    mit(
        "STS.081",
        "Innovation Systems for Science, Technology, Energy, Manufacturing, and Health",
        "William Bonvillian",
        "Technology,Economics,Politics",
        "Innovation|Economic growth|Public policy",
    )
    catalog = read(YALE_SERIES)
    metadata = {}
    for row in catalog.split("</tr>"):
        if "oyc.yale.edu/" not in row:
            continue
        title, _, author, lang, year, count, duration, code, *others = [
            html.unescape(re.sub(r"<[^>]+>", "", v)) for v in re.findall("<td[^>]*>(.*?)</td>", row)
        ][-10:]
        url = re.findall(r'href="(https?://[^"]+)"', row)[-2].replace("http:", "https:")
        metadata[code] = [title, author, year, url]
    yale(
        "ECON 252",
        "Economics,Business,History",
        "The Great Depression|Wall Street crash of 1929|Investment banking|Financial regulation|Behavioral finance",
        2,
        "How did the crash of 1929 affect investors and financial regulation? Start with a selected lecture from 2008 or explore the 2011 course.",
        [
            ("2008 · Behavioral finance and the Great Depression", "0ZLNbxWH8Lc"),
            ("2008 · Financial regulation after the crash of 1929", "LEB2k9jJzzc"),
            ("2008 · Investment banks and post-Depression reforms", "OyE3AIiv9l0"),
        ],
    )
    yale(
        "ECON 251",
        "Economics,History",
        "The Great Depression|New Deal|Mortgages|Social Security|Banking",
        None,
        "Geanakoplos traces how the Great Depression reshaped home loans and how the New Deal laid the foundations of Social Security.",
        [
            ("Mortgages and defaults during the Great Depression", "Hgj2LL7HetM"),
            ("Social Security and the New Deal", "WMyOjHtFVFU"),
        ],
    )
    yale("ECON 159", "Economics,Mathematics", "Game theory|Strategy|Nash equilibrium")
    yale("CLCV 205", "Classics,History", "Ancient Greece|Athens|Sparta")
    yale("HSAR 252", "Art,History", "Ancient Rome|Roman empire|Architecture")
    yale("HIST 210", "History", "Medieval Europe|Byzantium")
    yale("HIST 251", "History,Politics", "British history|Reformation")
    yale("HIST 202", "History", "European history|World War I|World War II")
    yale("HIST 234", "History,Medicine", "Public health|Pandemics|Plague")
    yale("HIST 116", "History,Politics", "United States|Independence|Colonial America")
    yale("HIST 119", "History,Politics", "United States|American Civil War|Slavery|Emancipation", 11)
    yale("HIST 276", "History,Politics", "French history|Paris")
    yale("AFAM 162", "History,Sociology", "United States|Civil rights|Reconstruction|Emancipation")
    yale("PHIL 176", "Philosophy", "Ethics|Mortality|Personal identity")
    yale("PHIL 181", "Philosophy,Psychology", "Ethics|Behavior")
    yale("PHYS 200", "Science,Mathematics", "Mechanics|Relativity|Thermodynamics")
    yale("PHYS 201", "Science,Mathematics", "Electricity|Magnetism|Quantum mechanics")
    yale("ASTR 160", "Science", "Space|Black holes|Astronomy|Dark energy|Cosmology")
    yale("PLSC 114", "Politics,Philosophy", "Plato|Aristotle|Machiavelli")
    yale("PLSC 118", "Politics,Philosophy", "Ethics|Government")
    yale("PLSC 270", "Politics,Economics", "Economic history|Capitalism")
    yale("EVST 255", "Politics,Law,Nature", "Environmental policy|Pollution")
    yale("PSYC 110", "Psychology", "Memory|Behavior|Language")
    yale("PSYC 123", "Psychology,Science", "Food policy|Nutrition")
    yale("MCDB 150", "Sociology,Science", "Population|Demography")
    yale("SOCY 151", "Sociology,Philosophy", "Social theory|Marx|Weber")
    yale("EEB 122", "Nature,Science", "Ecology|Evolution|Biology")
    yale("CHEM 125a", "Science", "Organic chemistry|Molecular structure")
    yale("CHEM 125b", "Science", "Organic chemistry")
    yale("BENG 100", "Science,Medicine", "Medical technology")
    add(
        "AMST 246",
        "Hemingway, Fitzgerald, Faulkner",
        "Wai Chee Dimock",
        2011,
        "Classics,History",
        "American literature|Fiction",
        YALE,
        [("Course and video sessions", "https://oyc.yale.edu/american-studies/amst-246")],
    )
    if not 48 == len(courses) == len({c["id"] for c in courses}):
        raise ValueError("Missing or duplicate course")
    alllinks = [v["url"] for c in courses for v in c["videos"]]
    if not 468 == len(alllinks) == len(set(alllinks)):
        raise ValueError("Missing or duplicate link")
    for s in [MIT, YALE]:
        cs = [c for c in courses if c["videos"][0]["source"] == s]
        print(len(cs), s, sum(len(c["videos"]) for c in cs))
    print(len(alllinks), len(courses))
    out.joinpath("courses.json").write_text(
        "[\n" + ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in courses) + "\n]\n",
        encoding="utf8",
    )
