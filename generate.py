"""Generate the profile from aggregate GitHub activity. Arch symbol: https://archlinux.org/art/"""
from base64 import b64encode
import json
import math
from datetime import date
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from html import escape

ROOT = Path(__file__).resolve().parent
THEMES = {
    "light": ("#111", "#656565", "#076b9d", "#fff", "#dedede", "#e8ebee"),
    "dark": ("#f4f4f5", "#a1a1aa", "#64bbed", "#030303", "#303033", "#292b2f"),
}
QUERY = """
query {
  user(login:"fezin999") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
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


def label(x, y, value, size=16, style="body", weight=400):
    return (f'<text x="{x}" y="{y}" class="{style}" font-size="{size}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def panel(name, width, height, title, items):
    for theme, colors in THEMES.items():
        ink, muted, accent, surface, border, tile = colors
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<style>
text {{font-family:Inter,"Segoe UI",Arial,sans-serif;fill:{ink}}}
.title {{letter-spacing:-.025em}}
.meta {{font-family:"Geist Mono",Consolas,monospace;fill:{muted}}}
.muted {{fill:{muted}}}
.accent {{fill:{accent}}}
.frame {{fill:{surface};stroke:{border}}}
.empty {{fill:{tile}}}
</style>
{chr(10).join(items)}
</svg>"""
        ElementTree.fromstring(svg)
        suffix = "-dark" if theme == "dark" else ""
        (ROOT / "assets" / f"{name}{suffix}.svg").write_text(svg + "\n", encoding="utf8")


def header():
    symbol = ElementTree.parse(ROOT / "arch.svg").getroot()[0].attrib["d"]
    items = [
        label(1, 45, "Felipe Mezzomo França", 38, "title", 600),
        label(2, 81, "Software Engineering · Web development and automation", 20, "muted"),
        '<g transform="translate(808 50) scale(.46)"><g class="spin">',
        '<style>@media (prefers-reduced-motion:no-preference){.spin{animation:turn 12s infinite ease-in-out}}'
        '@keyframes turn{0%,100%{transform:scaleX(1)}50%{transform:scaleX(-1)}}</style>',
        f'<path transform="translate(-106 -100)" d="{symbol}" fill="#1793d1" fill-rule="evenodd"/>',
        '</g></g>',
    ]
    panel("profile", 860, 102, "Felipe Mezzomo França", items)


def project(name, category, description, stack, cover):
    image = ROOT / "covers" / cover
    mime = "jpeg" if image.suffix == ".jpg" else "png"
    data = b64encode(image.read_bytes()).decode("ascii")
    items = [
        '<rect class="frame" x="1" y="1" width="422" height="348" rx="16"/>',
        label(20, 33, category, 14, "meta"),
        label(19, 68, name, 26, "title", 600),
        '<path class="accent" d="M385 29h11v11h-2v-7.6L382 44l-1.5-1.5L392 31h-7Z"/>',
        label(20, 98, description, 17),
        '<clipPath id="cover"><rect x="20" y="118" width="384" height="192" rx="9"/></clipPath>',
        f'<image x="20" y="118" width="384" height="192" preserveAspectRatio="xMidYMin slice" '
        f'clip-path="url(#cover)" xlink:href="data:image/{mime};base64,{data}"/>',
        '<rect class="frame" style="fill:none" x="20" y="118" width="384" height="192" rx="9"/>',
        label(20, 334, stack, 14, "meta"),
    ]
    panel(name.lower(), 424, 350, name, items)


def calendar_grid(weeks):
    colors = {"NONE": 'class="empty"', "FIRST_QUARTILE": 'fill="#a3d9f6"',
              "SECOND_QUARTILE": 'fill="#54b6ea"', "THIRD_QUARTILE": 'fill="#1793d1"',
              "FOURTH_QUARTILE": 'fill="#076b9d"'}
    items = ['<rect class="frame" x="1" y="1" width="858" height="202" rx="16"/>']
    for row, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        items.append(label(17, 57 + row * 16, name, 14, "muted"))
    step = 784 / len(weeks)
    last_label = -50
    month = None
    for col, week in enumerate(weeks):
        x = round(56 + col * step)
        for day in week["contributionDays"]:
            current = date.fromisoformat(day["date"])
            if current.month != month and x - last_label >= 35 and x < 824:
                items.append(label(x, 31, current.strftime("%b"), 14, "muted"))
                last_label = x
                month = current.month
            y = 45 + current.isoweekday() % 7 * 16
            paint = colors[day["contributionLevel"]]
            items.append(f'<rect x="{x}" y="{y}" width="12" height="13" rx="2" {paint}/>')
    items.append(label(56, 183, "Last 12 months", 14, "muted"))
    items.append(label(666, 183, "Less", 14, "muted"))
    for index, paint in enumerate(colors.values()):
        items.append(f'<rect x="{708 + index * 17}" y="171" width="13" height="13" rx="2" {paint}/>')
    items.append(label(800, 183, "More", 14, "muted"))
    panel("calendar", 860, 204, "Daily contributions over the last year", items)


def chart(calendar):
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    counts = [day["contributionCount"] for day in days]
    total = calendar["totalContributions"]
    if len(days) < 365 or sum(counts) != total:
        raise ValueError("Incomplete GitHub calendar")
    peak = max(counts)
    streak = longest = 0
    for count in counts:
        streak = streak + 1 if count else 0
        longest = max(streak, longest)
    calendar_grid(weeks)
    items = [
        label(2, 32, f"{total} contributions", 21, "title", 600),
        label(313, 32, f"{sum(n > 0 for n in counts)} active days", 21, "title", 600),
        label(570, 32, f"Longest streak · {longest} days", 21, "title", 600),
        label(2, 60, f"{peak} contributions on the busiest day", 16, "muted"),
        label(625, 60, days[0]["date"] + " — " + days[-1]["date"], 15, "meta"),
    ]
    step = 764 / len(weeks)
    for row in range(7):
        for col, week in enumerate(weeks):
            if row >= len(week["contributionDays"]):
                continue
            count = week["contributionDays"][row]["contributionCount"]
            height = 3 + round(69 * math.sqrt(count / max(peak, 1)))
            x = round(3 + col * step + row * 12)
            y = 196 + row * 10 - col
            top = 'fill="#64bbed"' if count else 'class="empty"'
            side = "#1793d1" if count else "#838b93"
            opacity = 1 if count else .22
            items.append(
                f'<g transform="translate({x} {y-height})">'
                f'<path fill="{side}" opacity="{opacity}" d="M0 2l11 8 13-2v{height}l-13 2-11-8Z"/>'
                f'<path opacity=".15" d="M11 10l13-2v{height}l-13 2Z"/>'
                f'<path {top} d="M0 2L13 0l11 8-13 2Z"/></g>')
    panel("activity", 860, 276, f"{total} contributions in the last year", items)


if __name__ == "__main__":
    chart(activity())
    header()
    project("Tymee", "Web application", "Bookings and team calendars for salons.",
            "Next.js · TypeScript · PostgreSQL", "tymee-light.jpg")
    project("FigBot", "Open source", "Make stickers in your WhatsApp self-chat.",
            "TypeScript · Node.js · FFmpeg", "figbot.png")
