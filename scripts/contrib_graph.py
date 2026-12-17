"""Draw the GitHub contribution graph as SVGs (GitHub's own dark-mode greens).

Writes two files: <out.svg> for desktop and tablet (the full year with the year
list on the right) and <out>-m.svg for phones (recent months, bigger cells,
year totals underneath).

Usage: GITHUB_TOKEN=... python scripts/contrib_graph.py <login> <out.svg>
Standard library only.
"""
import datetime as dt
import json
import os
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
years = gql("query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}", {"l": LOGIN})["contributionYears"]
YEAR_Q = """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
  contributionCalendar{totalContributions}}}}"""
year_totals = [(y, gql(YEAR_Q, {"l": LOGIN, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"})
                ["contributionCalendar"]["totalContributions"]) for y in sorted(years, reverse=True)[:6]]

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
    cell, gap, left, top, year_w = 13, 3, 46, 62, 118
    w = left + len(weeks) * (cell + gap) + 22 + year_w
    h = top + 7 * (cell + gap) + 40
    o = frame(w, h, f'{cal["totalContributions"]:,} contributions in the last year', 16)
    right = grid(o, weeks, left, top, cell, gap, 11)
    legend(o, right, top + 7 * (cell + gap) + 16, cell, gap, 11)
    yx = right + 22
    for k, (y, n) in enumerate(year_totals):
        yy = top - 18 + k * 34
        cur = k == 0
        if cur:
            o.append(f'<rect x="{yx}" y="{yy}" width="{year_w - 18}" height="28" rx="6" fill="{BLUE}"/>')
        o.append(f'<text x="{yx + 12}" y="{yy + 18}" fill="{"#FFFFFF" if cur else TEXT}" font-family="{FONT}" '
                 f'font-size="12" font-weight="{600 if cur else 400}">{y}</text>')
        o.append(f'<text x="{yx + year_w - 30}" y="{yy + 18}" text-anchor="end" fill="{"#FFFFFF" if cur else MUTED}" '
                 f'font-family="{FONT}" font-size="11">{n:,}</text>')
    o.append("</svg>")
    return "\n".join(o)


def phone():
    weeks = cal["weeks"][-22:]                      # about the last 5 months
    cell, gap, left, top = 14, 3, 52, 84
    step = cell + gap
    w = left + len(weeks) * step + 18
    grid_bottom = top + 7 * step
    chip_y = grid_bottom + 46
    h = chip_y + 34 + 18
    o = frame(w, h, f'{cal["totalContributions"]:,} contributions', 20)
    o.append(f'<text x="20" y="54" fill="{MUTED}" font-family="{FONT}" font-size="13">in the last year · recent months shown</text>')
    right = grid(o, weeks, left, top, cell, gap, 13, month_labels_at_end=False)
    legend(o, right, grid_bottom + 12, 12, 3, 12)
    x = 20
    for k, (y, n) in enumerate(year_totals):
        label = f"{y}  ·  {n:,}"
        cw = len(label) * 7.6 + 26
        cur = k == 0
        o.append(f'<rect x="{x}" y="{chip_y}" width="{cw:.0f}" height="30" rx="15" fill="{BLUE if cur else "#151B23"}" '
                 f'stroke="{BLUE if cur else BORDER}"/>')
        o.append(f'<text x="{x + cw/2:.0f}" y="{chip_y + 20}" text-anchor="middle" fill="{"#FFFFFF" if cur else TEXT}" '
                 f'font-family="{FONT}" font-size="13" font-weight="{600 if cur else 400}">{label}</text>')
        x += cw + 8
    o.append("</svg>")
    return "\n".join(o)


os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
out_m = OUT[:-4] + "-m.svg"
for path, svg in ((OUT, desktop()), (out_m, phone())):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
print(f"wrote {OUT} and {out_m}: {cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
