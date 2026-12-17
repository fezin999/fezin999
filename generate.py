"""Generate the profile from aggregate GitHub activity. Arch symbol: https://archlinux.org/art/"""
import json
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from html import escape

ROOT = Path(__file__).resolve().parent
BLUE = "#56bcff"
WHITE = "#f4f7fa"
GRAY = "#a4b3c4"
QUERY = """
query {
  user(login:"fezin999") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def activity():
    request = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": QUERY}).encode(),
                      headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                               "Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("Could not read contribution calendar")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def label(x, y, value, size=16, color=WHITE, bold=False):
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def panel(name, width, height, title, items):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="16" fill="#0b0d11" stroke="#29313d" stroke-width="2"/>
<g font-family="DejaVu Sans Mono,monospace">
{chr(10).join(items)}
</g></svg>"""
    ElementTree.fromstring(svg)
    (ROOT / "assets" / f"{name}.svg").write_text(svg + "\n", encoding="utf8")


def header():
    symbol = ElementTree.parse(ROOT / "arch.svg").getroot()[0].attrib["d"]
    items = [label(30, 36, "fezin999@arch", 16, BLUE, True),
             label(175, 36, "~/profile", 16, GRAY),
             '<path d="M1 55H959" stroke="#29313d"/>',
             label(30, 99, "$ whoami", 19, BLUE),
             label(28, 156, "Felipe Mezzomo França", 42, WHITE, True),
             label(30, 199, "Software Engineering @ UTFPR", 21),
             label(30, 236, "Web development  /  Automation  /  Linux", 17, GRAY),
             '<rect x="131" y="81" width="10" height="21" fill="#56bcff"><animate attributeName="opacity" values="1;0;1" dur="1.6s" repeatCount="indefinite"/></rect>']
    for x in range(650, 940, 15):
        for y in range(76, 260, 15):
            items.append(f'<circle cx="{x}" cy="{y}" r="1" fill="#25394b"/>')
    items.append(f'<g transform="translate(792 163)"><g><animateTransform attributeName="transform" type="scale" values="1 1;0.06 1;-1 1;-0.06 1;1 1" dur="12s" repeatCount="indefinite"/><path transform="translate(-106 -100)" d="{symbol}" fill="#1793d1" fill-rule="evenodd"/></g></g>')
    panel("profile", 960, 272, "Felipe Mezzomo França", items)


def project(name, category, description, stack, destination):
    items = [label(24, 36, category, 15, BLUE),
             label(23, 85, name, 34, WHITE, True),
             label(24, 122, description[0], 18),
             label(24, 149, description[1], 18),
             label(24, 189, stack, 15, GRAY),
             '<path d="M24 211H446" stroke="#29313d"/>',
             label(24, 245, destination, 17, BLUE, True),
             '<path d="M428 244l15-15m-13 0h13v13" fill="none" stroke="#56bcff" stroke-width="2"/>']
    panel(name.lower(), 470, 270, name, items)


def chart(calendar):
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    counts = [day["contributionCount"] for day in days]
    total = calendar["totalContributions"]
    if len(days) < 365 or sum(counts) != total:
        raise ValueError("Incomplete GitHub calendar")
    peak = max(counts)
    items = [label(28, 39, "~/activity", 17, BLUE),
             label(680, 39, days[0]["date"] + " — " + days[-1]["date"], 16, GRAY)]
    for x, number, caption in [(28, total, "contributions"), (347, sum(n > 0 for n in counts), "active days"), (666, peak, "best day")]:
        items.extend([label(x, 97, number, 38, WHITE, True), label(x, 127, caption, 17, GRAY)])
    step = 827 / len(weeks)
    for row in range(7):
        for col, week in enumerate(weeks):
            if row >= len(week["contributionDays"]):
                continue
            count = week["contributionDays"][row]["contributionCount"]
            height = 3 + round(85 * math.sqrt(count / max(peak, 1)))
            x = round(32 + col * step + row * 13)
            y = 274 + row * 11 - col
            top, left, right = ("#60c5ff", "#1773ae", "#124977") if count else ("#263340", "#192330", "#111921")
            items.append(f'<g transform="translate({x} {y-height})"><path fill="{left}" d="M0 2l12 9v{height}l-12-9Z"/><path fill="{right}" d="M12 11l14-2v{height}l-14 2Z"/><path fill="{top}" d="M0 2L14 0l12 9-14 2Z"/></g>')
    items.append(label(28, 402, "GitHub contributions  /  includes private activity in aggregate", 15, GRAY))
    panel("activity", 960, 428, f"{total} contributions in the last year", items)


if __name__ == "__main__":
    chart(activity())
    header()
    project("FigBot", "01  /  OPEN SOURCE", ["Turn photos and clips into WhatsApp", "stickers locally, from your terminal."],
            "TypeScript · Node.js · Sharp · FFmpeg", "View source")
    project("Tymee", "02  /  WEB APP", ["Online booking and team calendars", "for barbers and beauty professionals."],
            "Next.js · TypeScript · PostgreSQL", "Explore project")
