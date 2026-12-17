"""Draw the GitHub contribution graph as an SVG (GitHub's own dark-mode greens).

Usage: GITHUB_TOKEN=... python scripts/contrib_graph.py <login> <out.svg>
Standard library only.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

LOGIN, OUT = sys.argv[1], sys.argv[2]
QUERY = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"l": LOGIN}}).encode(),
    headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
)


def gql(query, variables):
    r = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(r))["data"]["user"]["contributionsCollection"]


cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
years = gql("query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}", {"l": LOGIN})["contributionYears"]
YEAR_Q = """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
  contributionCalendar{totalContributions}}}}"""
year_totals = [(y, gql(YEAR_Q, {"l": LOGIN, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"})
                ["contributionCalendar"]["totalContributions"]) for y in sorted(years, reverse=True)[:6]]

LEVEL = {"NONE": "#151B23", "FIRST_QUARTILE": "#033A16", "SECOND_QUARTILE": "#196C2E",
         "THIRD_QUARTILE": "#2EA043", "FOURTH_QUARTILE": "#56D364"}
BG, BORDER, TEXT, MUTED = "#0B1120", "#3D444D", "#EEF2FF", "#94A3B8"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

CELL, GAP = 13, 3
STEP = CELL + GAP
weeks = cal["weeks"]
LEFT, TOP = 46, 62
GRID_R = LEFT + len(weeks) * STEP
YEAR_W = 118
W = GRID_R + 22 + YEAR_W
H = TOP + 7 * STEP + 40

o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
     f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="{BG}" stroke="{BORDER}"/>',
     f'<text x="22" y="30" fill="{TEXT}" font-family="{FONT}" font-size="16" font-weight="600">'
     f'{cal["totalContributions"]:,} contributions in the last year</text>']

last_month = None
for i, w in enumerate(weeks):
    x = LEFT + i * STEP
    first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
    if first.month != last_month:
        if i <= len(weeks) - 3 or last_month is not None:
            o.append(f'<text x="{x}" y="{TOP-8}" fill="{TEXT}" font-family="{FONT}" font-size="11">{first:%b}</text>')
        last_month = first.month
    for d in w["contributionDays"]:
        day = dt.date.fromisoformat(d["date"])
        row = (day.weekday() + 1) % 7  # Sunday first, like GitHub
        n = d["contributionCount"]
        o.append(f'<rect x="{x}" y="{TOP + row*STEP}" width="{CELL}" height="{CELL}" rx="3" '
                 f'fill="{LEVEL[d["contributionLevel"]]}"><title>{n} contribution{"" if n == 1 else "s"} on {day:%d %b %Y}</title></rect>')

for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    o.append(f'<text x="12" y="{TOP + row*STEP + 10}" fill="{TEXT}" font-family="{FONT}" font-size="11">{label}</text>')

lx = GRID_R - 5 * STEP - 34
ly = TOP + 7 * STEP + 16
o.append(f'<text x="{lx-34}" y="{ly+10}" fill="{MUTED}" font-family="{FONT}" font-size="11">Less</text>')
for k, c in enumerate(LEVEL.values()):
    o.append(f'<rect x="{lx + k*STEP}" y="{ly}" width="{CELL}" height="{CELL}" rx="3" fill="{c}"/>')
o.append(f'<text x="{lx + 5*STEP + 4}" y="{ly+10}" fill="{MUTED}" font-family="{FONT}" font-size="11">More</text>')
yx = GRID_R + 22
for k, (y, n) in enumerate(year_totals):
    yy = TOP - 18 + k * 34
    cur = k == 0
    if cur:
        o.append(f'<rect x="{yx}" y="{yy}" width="{YEAR_W - 18}" height="28" rx="6" fill="#1F6FEB"/>')
    o.append(f'<text x="{yx + 12}" y="{yy + 18}" fill="{"#FFFFFF" if cur else TEXT}" font-family="{FONT}" '
             f'font-size="12" font-weight="{600 if cur else 400}">{y}</text>')
    o.append(f'<text x="{yx + YEAR_W - 30}" y="{yy + 18}" text-anchor="end" fill="{"#FFFFFF" if cur else MUTED}" '
             f'font-family="{FONT}" font-size="11">{n:,}</text>')
o.append("</svg>")

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(o))
print(f"wrote {OUT}: {cal['totalContributions']} contributions, {len(weeks)} weeks")
