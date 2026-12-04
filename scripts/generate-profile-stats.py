"""Render the public GitHub contribution calendar and ESJ Helper star count."""
from argparse import ArgumentParser
from calendar import month_abbr
from datetime import date, datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from urllib.request import Request, urlopen

PROFILE = "Mr-233333"
FEATURED_REPO = f"{PROFILE}/ESJ-Helper"
THEMES = {
    "light": {
        "surface": "#f8f4fb", "edge": "#e3d7eb", "ink": "#352440", "muted": "#665074",
        "base": "#ebdfef", "levels": ("#d5b7e0", "#b58bc9", "#9356ae", "#702c88"),
        "path": "#a56cb9", "comet": "#91439b",
    },
    "dark": {
        "surface": "#211a2d", "edge": "#41314e", "ink": "#f6eafc", "muted": "#cec0d9",
        "base": "#382b45", "levels": ("#79548e", "#a974be", "#ce95d8", "#f0bcdf"),
        "path": "#ac78c5", "comet": "#ffd2ea",
    },
}


class PublicCalendar(HTMLParser):
    """Read the dates, levels and counts GitHub exposes to signed-out visitors."""

    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            if {"id", "data-date", "data-level"} <= attrs.keys():
                self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        if tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-component-"):
            self.tooltip = (attrs["for"], [])

    def handle_data(self, data):
        if self.tooltip is not None:
            self.tooltip[1].append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tooltip is not None:
            key, chunks = self.tooltip
            match = re.match(r"(No|[0-9,]+) contributions?\b", "".join(chunks).strip())
            if match:
                value = match[1]
                self.counts[key] = 0 if value == "No" else int(value.replace(",", ""))
            self.tooltip = None

    def days(self):
        if not 350 <= len(self.cells) <= 372 or not self.cells.keys() <= self.counts.keys():
            raise ValueError("GitHub returned an incomplete contribution calendar")
        days = {
            day: (level, self.counts[key]) for key, (day, level) in self.cells.items()
        }
        if len(days) != len(self.cells) or any(
            level not in range(5) or bool(level) != bool(count) for level, count in days.values()
        ):
            raise ValueError("GitHub returned inconsistent contribution days")
        if (max(days) - min(days)).days + 1 != len(days):
            raise ValueError("GitHub returned a calendar with missing dates")
        today = datetime.now(timezone.utc).date()
        if not -1 <= (today - max(days)).days <= 3:
            raise ValueError("GitHub returned a stale contribution calendar")
        return days


def fetch(url, accept):
    request = Request(url, headers={
        "Accept": accept,
        "Accept-Language": "en-US",
        "User-Agent": "Mr-233333-public-profile-calendar",
    })
    with urlopen(request, timeout=25) as response:
        return response.read().decode("utf-8")


def render(days, stars, theme):
    p = THEMES[theme]
    last = max(days)
    current_sunday = last - timedelta(days=(last.weekday() + 1) % 7)
    first_sunday = current_sunday - timedelta(weeks=52)
    total = sum(count for _, count in days.values())
    active_days = sorted(day for day, (level, _) in days.items() if level)
    chart_x = 80
    spacing = 20
    month_labels = []
    cells = []
    points = []

    for column in range(53):
        sunday = first_sunday + timedelta(weeks=column)
        x = chart_x + column * spacing
        if sunday.day <= 7 and column < 52:
            month_labels.append(f'<text x="{x}" y="179" font-size="23" text-anchor="middle">{month_abbr[sunday.month]}</text>')
        for row in range(7):
            day = sunday + timedelta(days=row)
            level, _ = days.get(day, (0, 0))
            y = 200 + row * 17
            color = p["levels"][level - 1] if level else p["base"]
            radius = 2.8 + level * .74 if level else 2.6
            cells.append(f'<circle cx="{x}" cy="{y}" r="{radius:.2f}" fill="{color}"/>')
            if level:
                points.append((day, x, y))

    path = " ".join(
        f"{'M' if i == 0 else 'L'}{x} {y}"
        for i, (_, x, y) in enumerate(sorted(points))
    )
    trail = ""
    if len(points) > 1:
        trail = (
            f'<path d="{path}" fill="none" stroke="{p["path"]}" stroke-width="1.3" opacity=".42"/>'
            f'<path class="comet" d="{path}" pathLength="100" fill="none" stroke="{p["comet"]}" stroke-width="3" opacity="0" stroke-linecap="round"/>'
        )

    legend = "".join(
        f'<circle cx="{1021 + i * 15}" cy="323" r="{3 + i * .65}" fill="{color}"/>'
        for i, color in enumerate((p["base"], *p["levels"]))
    )
    desc = escape(
        f"{total:,} publicly visible GitHub contributions in the rolling year, "
        f"{len(active_days)} active days and {stars:,} stars on ESJ Helper. "
        "Each column is a week and each brighter star represents a more active day."
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 353" width="1200" height="353" role="img" aria-labelledby="title desc">
<title id="title">GitHub activity</title><desc id="desc">{desc}</desc>
<style>
@media (prefers-reduced-motion: no-preference) {{
  .comet {{ stroke-dasharray: 7 93; animation: travel 13s linear infinite; }}
}}
@keyframes travel {{
  0% {{ stroke-dashoffset: 7; opacity: 0; }}
  5% {{ opacity: .82; }}
  86% {{ stroke-dashoffset: -99; opacity: .82; }}
  94%, 100% {{ stroke-dashoffset: -107; opacity: 0; }}
}}
</style>
<rect x=".5" y=".5" width="1199" height="352" rx="25" fill="{p["surface"]}" stroke="{p["edge"]}"/>
<path d="M60 142h1080M600 38v79" stroke="{p["edge"]}" stroke-width="1.4"/>
<g font-family="Arial,sans-serif">
  <g fill="{p["ink"]}" font-size="71" font-weight="700" letter-spacing="-2.5">
    <text x="59" y="88">{total:,}</text>
    <text x="647" y="88">{stars:,}</text>
  </g>
  <g fill="{p["muted"]}" font-size="31">
    <text x="62" y="122">Contributions · last year</text>
    <text x="650" y="122">Stars · ESJ Helper</text>
  </g>
  <g fill="{p["muted"]}">
    {"".join(month_labels)}
    <text x="62" y="330" font-size="22">Contribution calendar</text>
    <text x="1004" y="330" font-size="20" text-anchor="end">Less</text>
    <text x="1097" y="330" font-size="20">More</text>
  </g>
</g>
{trail}
{"".join(cells)}
{legend}
</svg>
'''


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()

    calendar = PublicCalendar()
    calendar.feed(fetch(f"https://github.com/users/{PROFILE}/contributions", "text/html"))
    calendar.close()
    days = calendar.days()
    repo = json.loads(fetch(f"https://api.github.com/repos/{FEATURED_REPO}", "application/vnd.github+json"))
    if repo.get("full_name") != FEATURED_REPO or repo.get("private") is not False:
        raise ValueError("GitHub returned an unexpected repository")
    stars = repo["stargazers_count"]
    if type(stars) is not int or stars < 0:
        raise ValueError("GitHub returned an invalid star count")

    assets = {theme: render(days, stars, theme) for theme in THEMES}
    args.output.mkdir(parents=True, exist_ok=True)
    for theme, asset in assets.items():
        (args.output / f"activity-{theme}.svg").write_text(asset, encoding="utf-8")
    print(f"Generated both themes from {len(days)} calendar days and {stars} ESJ Helper stars.")


if __name__ == "__main__":
    main()
