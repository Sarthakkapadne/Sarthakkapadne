#!/usr/bin/env python3
"""Generate a slim dark-space stats bar SVG showing ONLY Contributions (2026) and Active Days."""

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
_CURRENT_YEAR = dt.datetime.now(dt.timezone.utc).year
START_DATE = os.environ.get("START_DATE", f"{_CURRENT_YEAR}-01-01")
END_DATE = os.environ.get("END_DATE", f"{_CURRENT_YEAR}-12-31")
DISPLAY_YEAR = START_DATE[:4]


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
    return {
        "total": sum(d["count"] for d in days_sorted),
        "active_days": sum(1 for d in days_sorted if d["count"] > 0),
        "start_date": days_sorted[0]["date"] if days_sorted else START_DATE,
        "end_date": days_sorted[-1]["date"] if days_sorted else END_DATE,
    }


def render_svg(stats: dict, username: str) -> str:
    svg_w = 920
    svg_h = 74
    cards = [
        (f"CONTRIBUTIONS ({DISPLAY_YEAR})", str(stats["total"]), "#39D353"),
        ("ACTIVE DAYS", str(stats["active_days"]), "#38BDF8"),
    ]
    card_w = 240
    card_gap = 24
    start_x = (svg_w - (len(cards) * card_w + (len(cards) - 1) * card_gap)) / 2
    card_els = []
    for idx, (label, val, color) in enumerate(cards):
        cx = start_x + idx * (card_w + card_gap)
        card_els.append(
            f'<g transform="translate({cx:.1f}, 14)">'
            f'<rect x="0" y="0" width="{card_w}" height="46" rx="10" fill="#161B22" stroke="#30363D" stroke-width="1"/>'
            f'<text x="16" y="18" class="mono" font-size="9.2" fill="#8B949E" letter-spacing="0.6">{label}</text>'
            f'<text x="16" y="38" class="mono" font-size="18" font-weight="700" fill="{color}">{val}</text>'
            f"</g>"
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}" role="img" aria-label="{DISPLAY_YEAR} GitHub contributions summary for {html.escape(username)}">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace; }}
  </style>
  <rect x="0" y="0" width="{svg_w}" height="{svg_h}" rx="12" fill="#0D1117"/>
  <circle cx="62" cy="22" r="1" fill="#8B949E" opacity="0.45"/>
  <circle cx="144" cy="54" r="1.1" fill="#38BDF8" opacity="0.35"/>
  <circle cx="792" cy="20" r="1" fill="#3FB950" opacity="0.4"/>
  <circle cx="858" cy="52" r="1.2" fill="#F0F6FC" opacity="0.3"/>
  {''.join(card_els)}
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
    svg = render_svg(stats, USERNAME)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
