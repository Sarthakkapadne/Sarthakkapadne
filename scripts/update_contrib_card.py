#!/usr/bin/env python3
"""Generate a terminal-themed GitHub contributions heatmap (Apr–Dec) SVG.

Shows ONLY Contributions count and Active Days (no streaks), real green cells,
a subtle animated scanner beam, and a glowing bot dot moving across active commits.
Fetches via GitHub GraphQL (if GITHUB_TOKEN is set) with public HTML fallback.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "Sarthakkapadne")
OUTPUT_PATH = Path(os.environ.get("OUTPUT_PATH", "assets/contributions.svg"))
START_DATE = os.environ.get("START_DATE", "2026-04-01")
END_DATE = os.environ.get("END_DATE", "2026-12-31")

# GitHub dark-terminal green ramp matching hero-banner.svg palette
LEVEL_COLORS = {
    0: "#161B22",
    1: "#0E4429",
    2: "#006D32",
    3: "#26A641",
    4: "#39D353",
}


def fetch_via_graphql(username: str, token: str) -> list[dict]:
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    payload = json.dumps(
        {
            "query": query,
            "variables": {
                "login": username,
                "from": f"{START_DATE}T00:00:00Z",
                "to": f"{END_DATE}T23:59:59Z",
            },
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-readme-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days: list[dict] = []
    for week in weeks:
        for d in week["contributionDays"]:
            if START_DATE <= d["date"] <= END_DATE:
                days.append(
                    {
                        "date": d["date"],
                        "count": int(d["contributionCount"]),
                        "level": level_map.get(d["contributionLevel"], 0),
                    }
                )
    return days


def fetch_via_public_html(username: str) -> list[dict]:
    url = f"https://github.com/users/{username}/contributions?from={START_DATE}&to={END_DATE}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 profile-readme-updater"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        text = resp.read().decode("utf-8", errors="ignore")

    days: list[dict] = []
    tooltips: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', text, re.S):
        tid, body = m.group(1), m.group(2)
        cm = re.search(r"(\d+)\s+contribution", body)
        tooltips[tid] = int(cm.group(1)) if cm else 0

    for m in re.finditer(r'<td[^>]*class="ContributionCalendar-day"[^>]*>', text):
        tag = m.group(0)
        dm = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        lm = re.search(r'data-level="([0-4])"', tag)
        im = re.search(r'id="([^"]+)"', tag)
        if not dm or not lm:
            continue
        date_str = dm.group(1)
        if not (START_DATE <= date_str <= END_DATE):
            continue
        tid = im.group(1) if im else ""
        count = tooltips.get(tid, 0)
        days.append({"date": date_str, "count": count, "level": int(lm.group(1))})

    if not days:
        raise RuntimeError("No contribution cells found in public HTML response.")
    days.sort(key=lambda x: x["date"])
    return days


def compute_stats(days: list[dict]) -> dict:
    days_sorted = sorted(days, key=lambda d: d["date"])
    total = sum(d["count"] for d in days_sorted)
    active_days = sum(1 for d in days_sorted if d["count"] > 0 or d["level"] > 0)
    return {
        "total": total,
        "active_days": active_days,
        "start_date": days_sorted[0]["date"] if days_sorted else START_DATE,
        "end_date": days_sorted[-1]["date"] if days_sorted else END_DATE,
    }


def render_svg(days: list[dict], stats: dict, username: str) -> str:
    days_sorted = sorted(days, key=lambda d: d["date"])
    first_date = dt.date.fromisoformat(days_sorted[0]["date"])
    lead_blanks = (first_date.weekday() + 1) % 7
    cells: list[tuple[int, int, dict]] = []
    for i, d in enumerate(days_sorted):
        pos = lead_blanks + i
        col = pos // 7
        row = pos % 7
        cells.append((col, row, d))

    num_cols = max((c for c, _, _ in cells), default=39) + 1
    cell_size = 16
    gap = 4
    step = cell_size + gap
    grid_w = num_cols * step - gap
    grid_h = 7 * step - gap

    svg_w = 920
    svg_h = 286
    grid_x = (svg_w - grid_w) / 2
    grid_y = 114

    months_seen: set[tuple[int, int]] = set()
    month_labels: list[str] = []
    last_label_col = -3
    for col, row, d in cells:
        if row != 0:
            continue
        dt_obj = dt.date.fromisoformat(d["date"])
        key = (dt_obj.year, dt_obj.month)
        if key not in months_seen and col - last_label_col >= 3:
            months_seen.add(key)
            last_label_col = col
            mx = grid_x + col * step
            month_labels.append(
                f'<text x="{mx:.1f}" y="{grid_y - 9}" class="mono" font-size="10.5" fill="#8B949E">'
                f"{dt_obj.strftime('%b')}</text>"
            )

    rects: list[str] = []
    active_coords: list[tuple[float, float]] = []
    for col, row, d in cells:
        x = grid_x + col * step
        y = grid_y + row * step
        lvl = int(d["level"])
        fill = LEVEL_COLORS.get(lvl, LEVEL_COLORS[0])
        stroke = "#21262D" if lvl == 0 else "#0D1117"
        tip = html.escape(f"{d['date']}: {d['count']} contribution{'s' if d['count'] != 1 else ''}")
        rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" rx="3.2" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="0.7"><title>{tip}</title></rect>'
        )
        if lvl > 0:
            active_coords.append((x + cell_size / 2, y + cell_size / 2))

    snake_svg = ""
    if len(active_coords) >= 2:
        pts = active_coords[-24:] if len(active_coords) > 24 else active_coords
        path_d = "M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        snake_svg = f"""
  <path d="{path_d}" fill="none" stroke="#38BDF8" stroke-width="1.6" stroke-opacity="0.35" stroke-dasharray="3 4" stroke-linecap="round"/>
  <circle r="4.6" fill="#38BDF8" stroke="#F0F6FC" stroke-width="1.3">
    <animateMotion dur="9s" repeatCount="indefinite" path="{path_d}" />
  </circle>
  <circle r="8.2" fill="#38BDF8" fill-opacity="0.22">
    <animateMotion dur="9s" repeatCount="indefinite" path="{path_d}" />
  </circle>"""

    updated_str = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y · %H:%M UTC")

    # Only 2 clean stat cards: Contributions & Active Days
    cards = [
        ("CONTRIBUTIONS (APR – DEC 2026)", str(stats["total"]), "#39D353"),
        ("ACTIVE DAYS", str(stats["active_days"]), "#38BDF8"),
    ]
    card_w = 270
    card_gap = 20
    total_cards_w = len(cards) * card_w + (len(cards) - 1) * card_gap
    cards_start_x = (svg_w - total_cards_w) / 2
    card_els: list[str] = []
    for idx, (label, val, color) in enumerate(cards):
        cx = cards_start_x + idx * (card_w + card_gap)
        card_els.append(
            f'<g transform="translate({cx:.1f}, 46)">'
            f'<rect x="0" y="0" width="{card_w}" height="46" rx="9" fill="#161B22" stroke="#30363D" stroke-width="1"/>'
            f'<text x="16" y="18" class="mono" font-size="9.5" fill="#8B949E" letter-spacing="0.6">{label}</text>'
            f'<text x="16" y="37" class="mono" font-size="18" font-weight="700" fill="{color}">{val}</text>'
            f"</g>"
        )

    legend_x = svg_w - 42 - (5 * 12 + 4 * 3)
    legend_els = [
        f'<text x="{legend_x - 32}" y="270" class="mono" font-size="9.5" fill="#8B949E">Less</text>'
    ]
    for i in range(5):
        lx = legend_x + i * 15
        legend_els.append(
            f'<rect x="{lx}" y="260" width="11" height="11" rx="2.5" fill="{LEVEL_COLORS[i]}" stroke="#30363D" stroke-width="0.6"/>'
        )
    legend_els.append(
        f'<text x="{legend_x + 5 * 15 + 4}" y="270" class="mono" font-size="9.5" fill="#8B949E">More</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}" role="img" aria-label="GitHub contributions from April to December 2026 for {html.escape(username)}">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace; }}
    @keyframes scan {{
      0% {{ transform: translateX(0px); opacity: 0; }}
      10% {{ opacity: 0.25; }}
      90% {{ opacity: 0.25; }}
      100% {{ transform: translateX({grid_w:.1f}px); opacity: 0; }}
    }}
    @keyframes ledPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
    .scan {{ animation: scan 7s linear infinite; }}
    .led {{ animation: ledPulse 2s ease-in-out infinite; }}
  </style>

  <!-- Outer Frame -->
  <rect x="2" y="2" width="{svg_w - 4}" height="{svg_h - 4}" rx="12" fill="#0D1117" stroke="#30363D" stroke-width="1.2"/>

  <!-- Header Bar -->
  <path d="M 2 14 Q 2 2 14 2 L {svg_w - 14} 2 Q {svg_w - 2} 2 {svg_w - 2} 14 L {svg_w - 2} 34 L 2 34 Z" fill="#161B22"/>
  <line x1="2" y1="34" x2="{svg_w - 2}" y2="34" stroke="#30363D" stroke-width="1"/>
  <text x="18" y="22" class="mono" font-size="11.5" fill="#3FB950" font-weight="700">$</text>
  <text x="32" y="22" class="mono" font-size="11.5" fill="#E6EDF3" font-weight="600">contrib-graph --user {html.escape(username)} --from 2026-04 --to 2026-12</text>
  <circle cx="{svg_w - 134}" cy="18" r="3" fill="#39D353" class="led"/>
  <text x="{svg_w - 125}" y="21.5" class="mono" font-size="9.5" fill="#39D353" font-weight="600">DAILY CRON ACTIVE</text>

  <!-- Stat Cards (Contributions & Active Days only) -->
  {''.join(card_els)}

  <!-- Month Labels -->
  {''.join(month_labels)}

  <!-- Contribution Heatmap Grid -->
  {''.join(rects)}

  <!-- Subtle Animated Scanner + Bot Path Across Active Commits -->
  <rect x="{grid_x:.1f}" y="{grid_y - 2:.1f}" width="3" height="{grid_h + 4:.1f}" rx="1.5" fill="#39D353" class="scan"/>
  {snake_svg}

  <!-- Footer Metadata & Legend -->
  <text x="42" y="270" class="mono" font-size="9.5" fill="#8B949E">AUTO-UPDATED: {updated_str}  ·  {stats['start_date']} → {stats['end_date']}</text>
  {''.join(legend_els)}
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    days: list[dict] | None = None
    if token:
        try:
            days = fetch_via_graphql(USERNAME, token)
            print(f"Fetched {len(days)} days via GitHub GraphQL API.")
        except Exception as exc:
            print(f"GraphQL fetch failed ({exc}), falling back to public HTML.", file=sys.stderr)
    if days is None:
        days = fetch_via_public_html(USERNAME)
        print(f"Fetched {len(days)} days via public contributions page.")

    stats = compute_stats(days)
    print(f"Stats: {stats}")
    svg = render_svg(days, stats, USERNAME)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
