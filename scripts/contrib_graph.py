"""Draw the GitHub contribution graph as SVGs (GitHub's own dark-mode greens).

Writes <out.svg> for desktop and tablet (the full year), <out>-m.svg for phones
(recent months, bigger cells), and a -light.svg copy of each for light mode.

Usage: GITHUB_TOKEN=... python scripts/contrib_graph.py <login> <out.svg>
Standard library only.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

LOGIN, OUT = sys.argv[1], sys.argv[2]


def gql(query, variables):
    r = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(r))["data"]["user"]["contributionsCollection"]


cal = gql("""query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}""",
          {"l": LOGIN})["contributionCalendar"]
LEVEL = {"NONE": "#151B23", "FIRST_QUARTILE": "#033A16", "SECOND_QUARTILE": "#196C2E",
         "THIRD_QUARTILE": "#2EA043", "FOURTH_QUARTILE": "#56D364"}
BG, BORDER, TEXT, MUTED, BLUE = "#0B1120", "#3D444D", "#EEF2FF", "#94A3B8", "#1F6FEB"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def grid(o, weeks, left, top, cell, gap, font_size, month_labels_at_end=True):
    """Day squares plus month and weekday labels. Returns the grid's right edge."""
    step = cell + gap
    last_month = None
    for i, w in enumerate(weeks):
        x = left + i * step
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month:
            if i <= len(weeks) - 3 or (month_labels_at_end and last_month is not None):
                o.append(f'<text x="{x}" y="{top-8}" fill="{TEXT}" font-family="{FONT}" font-size="{font_size}">{first:%b}</text>')
            last_month = first.month
        for d in w["contributionDays"]:
            day = dt.date.fromisoformat(d["date"])
            row = (day.weekday() + 1) % 7  # Sunday first, like GitHub
            n = d["contributionCount"]
            o.append(f'<rect x="{x}" y="{top + row*step}" width="{cell}" height="{cell}" rx="{cell/4.3:.1f}" '
                     f'fill="{LEVEL[d["contributionLevel"]]}"><title>{n} contribution{"" if n == 1 else "s"} on {day:%d %b %Y}</title></rect>')
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        o.append(f'<text x="{left-34}" y="{top + row*step + cell*0.78:.0f}" fill="{TEXT}" font-family="{FONT}" font-size="{font_size}">{label}</text>')
    return left + len(weeks) * step


def legend(o, right, y, cell, gap, font_size):
    step = cell + gap
    lx = right - 5 * step - 34
    o.append(f'<text x="{lx-34}" y="{y+cell*0.8:.0f}" fill="{MUTED}" font-family="{FONT}" font-size="{font_size}">Less</text>')
    for k, c in enumerate(LEVEL.values()):
        o.append(f'<rect x="{lx + k*step}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{c}"/>')
    o.append(f'<text x="{lx + 5*step + 4}" y="{y+cell*0.8:.0f}" fill="{MUTED}" font-family="{FONT}" font-size="{font_size}">More</text>')


def frame(w, h, title, size):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{BG}" stroke="{BORDER}"/>',
            f'<text x="20" y="32" fill="{TEXT}" font-family="{FONT}" font-size="{size}" font-weight="600">{title}</text>']


def desktop():
    weeks = cal["weeks"]
    cell, gap, left, top = 13, 3, 46, 62
    w = left + len(weeks) * (cell + gap) + 22
    h = top + 7 * (cell + gap) + 40
    o = frame(w, h, f'{cal["totalContributions"]:,} contributions in the last year', 16)
    right = grid(o, weeks, left, top, cell, gap, 11)
    legend(o, right, top + 7 * (cell + gap) + 16, cell, gap, 11)
    o.append("</svg>")
    return "\n".join(o)


def phone():
    weeks = cal["weeks"][-22:]                      # about the last 5 months
    cell, gap, left, top = 14, 3, 52, 84
    step = cell + gap
    w = left + len(weeks) * step + 18
    grid_bottom = top + 7 * step
    h = grid_bottom + 44
    o = frame(w, h, f'{cal["totalContributions"]:,} contributions', 20)
    o.append(f'<text x="20" y="54" fill="{MUTED}" font-family="{FONT}" font-size="13">in the last year · recent months shown</text>')
    right = grid(o, weeks, left, top, cell, gap, 13, month_labels_at_end=False)
    legend(o, right, grid_bottom + 12, 12, 3, 12)
    o.append("</svg>")
    return "\n".join(o)


# Light mode: GitHub's own light-theme greens and greys.
LIGHT = {"#151B23": "#EFF2F5", "#033A16": "#ACEEBB", "#196C2E": "#4AC26B", "#2EA043": "#2DA44E",
         "#56D364": "#116329", BG: "#FFFFFF", BORDER: "#D1D9E0", TEXT: "#1F2328", MUTED: "#59636E"}


def light(svg):
    return re.sub("|".join(re.escape(k) for k in LIGHT), lambda m: LIGHT[m.group(0)], svg)


os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
base = OUT[:-4]
d, m = desktop(), phone()
outputs = {OUT: d, base + "-m.svg": m, base + "-light.svg": light(d), base + "-m-light.svg": light(m)}
for path, svg in outputs.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
print(f"wrote {', '.join(outputs)}: {cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
