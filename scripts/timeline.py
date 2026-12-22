"""Render assets/timeline-{dark,light}.svg from the GitHub contribution calendar.

Stdlib only. Needs GITHUB_TOKEN. Add a line to MILESTONES when something ships.
"""
import base64
import json
import os
import urllib.request
from datetime import date
from pathlib import Path

LOGIN = "rghvgrv"
LIVE_APPS = 5
ASSETS = Path(__file__).resolve().parent.parent / "assets"
# (date, label, icon, is a live app)
MILESTONES = [
    ("2025-12-23", "Splitzy", "splitzy.png", True),
    ("2026-04-04", "Portivio", "portivio.svg", False),
    ("2026-05-07", "OMNI_SKILLS", "omni-skills.svg", False),
    ("2026-08-10", "SubVora v1.0", "subvora.png", True),
    ("2026-08-20", "Flipcash", "flipcash.svg", True),
    ("2026-09-18", "C# Questions", "csharp-questions.svg", True),
    ("2026-10-13", "Splitzy Android", "splitzy.png", True),
    ("2026-12-02", "SubVora on Play", "subvora.png", True),
    ("2026-12-12", "PDF Extract", "pdf-extract.svg", False),
]
THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", line="#21262d", text="#e6edf3", muted="#8b949e",
                 green="#39d353", blue="#58a6ff",
                 cells=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]),
    "light": dict(bg="#ffffff", border="#d0d7de", line="#d8dee4", text="#1f2328", muted="#59636e",
                  green="#1a7f37", blue="#0969da",
                  cells=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]),
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
LEFT, RIGHT, BASE, GRID = 26, 734, 198, 214


def fetch():
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": LOGIN}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "timeline"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def streak(counts):
    """Consecutive active days up to today; an empty today does not break it."""
    if counts and counts[-1] == 0:
        counts = counts[:-1]
    n = 0
    for c in reversed(counts):
        if c == 0:
            break
        n += 1
    return n


def place(pins):
    """Give each (x, label) a label start and one of three rows without overlaps."""
    ends, placed = [LEFT - 10] * 3, []
    for x, label in pins:
        width = 20 + len(label) * 6
        start = min(max(x - 8, LEFT), RIGHT - width)
        # Prefer a free row; otherwise the row that overlaps least.
        row = next((r for r in range(3) if ends[r] + 8 <= start), ends.index(min(ends)))
        ends[row] = start + width
        placed.append((start, row))
    return placed


def data_uri(name):
    mime = "image/svg+xml" if name.endswith(".svg") else "image/png"
    return f"data:{mime};base64,{base64.b64encode((ASSETS / 'icons' / name).read_bytes()).decode()}"


def render(cal, t):
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    counts = [d["contributionCount"] for d in days]
    step = (RIGHT - LEFT) / len(weeks)
    totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    peak = max(totals) or 1
    px = lambda i: LEFT + step * i + step / 2
    py = lambda i: BASE - 48 * totals[i] / peak
    week_of = {d["date"]: i for i, w in enumerate(weeks) for d in w}
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 353" width="100%" role="img" aria-label="{LOGIN} 12-month shipping timeline: {cal["totalContributions"]:,} contributions">
<style>
text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:9.5px;fill:{t["muted"]}}}
.v{{font-size:16px;font-weight:700;fill:{t["text"]}}}
.k{{font-size:10px;letter-spacing:.4px}}
.p{{font-weight:600;fill:{t["text"]}}}
.l{{stroke-dasharray:1600;animation:d 2.6s ease-out}}
@keyframes d{{from{{stroke-dashoffset:1600}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.l{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="759" height="352" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>''']
    stats = [(26, f'{cal["totalContributions"]:,}', "CONTRIBUTIONS (12 MO)"), (204, f"{streak(counts)} days", "ACTIVE STREAK"),
             (344, sum(c > 0 for c in counts), "ACTIVE DAYS"), (458, f"{LIVE_APPS} apps", "LIVE NOW")]
    for x, value, key in stats:
        out.append(f'<text x="{x}" y="30" class="v">{value}</text><text x="{x}" y="44" class="k">{key}</text>')
    out.append(f'<text x="{RIGHT}" y="38" text-anchor="end">12-month shipping timeline</text>'
               f'<path d="M{LEFT},56H{RIGHT}M{LEFT},{BASE}H{RIGHT}" stroke="{t["line"]}"/>')
    points = "L".join(f"{px(i):.1f},{py(i):.1f}" for i in range(len(weeks)))
    out.append(f'<path d="M{points}L{px(len(weeks) - 1):.1f},{BASE}L{px(0):.1f},{BASE}Z" fill="{t["green"]}" opacity=".15"/>'
               f'<path class="l" d="M{points}" fill="none" stroke="{t["green"]}" stroke-width="2" stroke-linejoin="round"/>')
    pins = [(week_of[d], label, icon, live) for d, label, icon, live in MILESTONES if d in week_of]
    lines, labels = [], []
    for (i, label, icon, live), (start, row) in zip(pins, place([(px(p[0]), p[1]) for p in pins])):
        color, y = t["blue"] if live else t["green"], 66 + row * 25
        lines.append(f'<path d="M{px(i):.1f},{y + 17}V{py(i):.1f}" stroke="{color}" stroke-dasharray="2,2" opacity=".6"/>'
                     f'<circle cx="{px(i):.1f}" cy="{py(i):.1f}" r="2.8" fill="{color}"/>')
        width = 20 + len(label) * 6
        labels.append(f'<rect x="{start - 2:.1f}" y="{y - 1}" width="{width}" height="18" fill="{t["bg"]}"/>'
                      f'<image href="{data_uri(icon)}" x="{start:.1f}" y="{y}" width="16" height="16"/>'
                      f'<text x="{start + 20:.1f}" y="{y + 11.5}" class="p"{f""" style="fill:{color}" """ if live else ""}>{label}</text>')
    out += lines + labels
    month, last_x = None, -99
    for i, week in enumerate(weeks):
        for d in week:
            out.append(f'<rect x="{LEFT + step * i + 1:.1f}" y="{GRID + d["weekday"] * 13.2:.1f}" width="{step - 2.4:.1f}" height="11" rx="2.5" '
                       f'fill="{t["cells"][LEVELS.index(d["contributionLevel"])]}"/>')
        name = date.fromisoformat(week[0]["date"]).strftime("%b")
        if name != month and px(i) - last_x > 26 and i < len(weeks) - 1:
            out.append(f'<text x="{LEFT + step * i:.1f}" y="321">{name}</text>')
            last_x = px(i)
        month = name
    span = " – ".join(date.fromisoformat(days[k]["date"]).strftime("%b %Y") for k in (0, -1))
    out.append(f'<text x="{LEFT}" y="339">{span}</text>'
               f'<circle cx="590" cy="336" r="3" fill="{t["blue"]}"/><text x="598" y="339">Live app</text>'
               f'<circle cx="652" cy="336" r="3" fill="{t["green"]}"/><text x="660" y="339">Project started</text></svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    assert (streak([1, 0, 2, 3, 0]), streak([1, 0, 0]), streak([])) == (2, 0, 0)
    calendar = fetch()
    for theme, colors in THEMES.items():
        (ASSETS / f"timeline-{theme}.svg").write_text(render(calendar, colors), encoding="utf-8", newline="\n")
