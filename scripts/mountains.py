"""Draw assets/hero.svg from the public GitHub contribution calendar.

One ridge per quarter for the last four years, newest at the front.
Every peak is a day with contributions; busier days are taller.

Usage: python scripts/mountains.py <github-login> <name>
"""
import datetime as dt
import math
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LOGIN, NAME = sys.argv[1], sys.argv[2]
OUT = Path(__file__).resolve().parent.parent / "assets" / "hero.svg"
BG, INK = "#0d1117", "#f0f6fc"
W, H, CX, CY, R = 1000, 560, 500, 200, 160
RIDGES, POINTS, FRAMES = 16, 160, 6


def year_counts(year):
    url = f"https://github.com/users/{LOGIN}/contributions?from={year}-01-01&to={year}-12-31"
    html = urllib.request.urlopen(url, timeout=30).read().decode()
    ids = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", html):
        ids[re.search(r'\bid="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
    counts = {}
    for cell_id, n in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([\d,]+|No) contribution', html):
        if ids.get(cell_id, "").startswith(str(year)):
            counts[dt.date.fromisoformat(ids[cell_id])] = 0 if n == "No" else int(n.replace(",", ""))
    if len(counts) < 365:  # GitHub changed its markup: stop and keep the last good picture
        sys.exit(f"Only read {len(counts)} days for {year}")
    return counts


today = dt.datetime.now(dt.timezone.utc).date()
latest = today.year * 4 + (today.month - 1) // 3
quarters = [divmod(q, 4) for q in range(latest - RIDGES + 1, latest + 1)]
counts = {}
with ThreadPoolExecutor() as pool:
    for part in pool.map(year_counts, sorted({y for y, _ in quarters})):
        counts.update(part)


def ridge(k, year, quarter, t):
    start = dt.date(year, quarter * 3 + 1, 1)
    end = dt.date(year + quarter // 3, (quarter * 3 + 3) % 12 + 1, 1)
    days = (end - start).days
    peaks = []
    for d in range(days):
        n = counts.get(start + dt.timedelta(d), 0)
        if n:
            peaks.append((60 + 880 * (d + .5) / days, 20 + 17 * math.log2(1 + n)))
    base = 322 + 218 * (k / (RIDGES - 1)) ** 1.15
    points = []
    for i in range(POINTS + 1):
        x = -10 + (W + 20) * i / POINTS
        lift = math.sqrt(sum((h * math.exp(-((x - c) / 15) ** 2)) ** 2 for c, h in peaks))
        lift *= 1 + .07 * math.sin(t + k)
        ripple = 1.5 * math.sin(x / 23 + k * 1.9 + t) + 1.1 * math.sin(x / 11 - k * 2.3 - t)
        points.append(f"{x:.0f} {base - lift - ripple:.1f}")
    return "M" + "L".join(points) + f"V{H + 4}H-10Z"


shapes = ""
for k, (year, quarter) in enumerate(quarters):
    frames = [ridge(k, year, quarter, 2 * math.pi * f / FRAMES) for f in range(FRAMES)]
    shapes += (f'<path d="{frames[0]}" fill="{BG}" stroke="{INK}" stroke-opacity="{.4 + .6 * k / (RIDGES - 1):.2f}" stroke-width="1.7">'
               f'<animate attributeName="d" dur="12s" repeatCount="indefinite" values="{";".join(frames + frames[:1])}"/></path>')

rng = random.Random(7)
stars = "".join(f'<circle cx="{rng.randint(20, 980)}" cy="{rng.randint(14, 270)}" r="{rng.choice([.8, 1, 1.4])}" opacity="{rng.uniform(.25, .9):.2f}"/>'
                for _ in range(45))
gaps = "".join(f'<rect x="300" y="{CY + 36 + i * 21}" width="400" height="{3 + i * 2.2:.1f}" fill="{BG}"/>' for i in range(6))
text = (f'<text x="{CX}" y="{CY + 14}" text-anchor="middle" textLength="880" lengthAdjust="spacingAndGlyphs" font-size="118" '
        "font-weight=\"800\" font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\"")

OUT.write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{NAME}">'
    f'<defs><clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
    f'<clipPath id="sun"><circle cx="{CX}" cy="{CY}" r="{R}"/></clipPath></defs>'
    f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="{BG}"/><g fill="{INK}">{stars}</g>'
    f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="{INK}"/>{gaps}'
    f'{text} fill="{INK}">{NAME}</text><g clip-path="url(#sun)">{text} fill="{BG}">{NAME}</text></g>'
    f"{shapes}</g></svg>\n", encoding="utf-8", newline="\n")
print("Active days drawn:", sum(1 for d, n in counts.items() if n and (d.year, (d.month - 1) // 3) in quarters))
