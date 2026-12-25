#!/usr/bin/env python3
"""Generate a clean dark-void GitHub contributions SVG with a sweeping fighter-jet animation.

Features:
- Exact full-year 2026 (Jan–Dec) real green contribution grid (live via GitHub GraphQL, public HTML fallback).
- ONLY 2 clean stat cards: CONTRIBUTIONS (2026) and ACTIVE DAYS. No streaks, no "DAILY CRON ACTIVE" badge.
- Minimal geometric fighter jet gliding beneath the grid, firing laser beams straight up at real active
  columns — flashing & clearing the green blocks it hits, then cleanly respawning each loop.
- Pure CSS/SMIL SVG (works natively inside GitHub READMEs, zero JS, zero external servers).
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
START_DATE = os.environ.get("START_DATE", "2026-01-01")
END_DATE = os.environ.get("END_DATE", "2026-12-31")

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


def _kt(val: float) -> str:
    return f"{max(0.0, min(1.0, val)):.4f}"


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

    num_cols = max((c for c, _, _ in cells), default=52) + 1
    cell_size = 12
    gap = 3
    step = cell_size + gap
    grid_w = num_cols * step - gap
    grid_h = 7 * step - gap

    svg_w = 920
    svg_h = 286
    grid_x = (svg_w - grid_w) / 2
    grid_y = 100
    jet_y = grid_y + grid_h + 34  # flight deck below the green blocks

    # Month labels (minimal, muted)
    months_seen: set[tuple[int, int]] = set()
    month_labels: list[str] = []
    last_label_col = -4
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
                f'<text x="{mx:.1f}" y="{grid_y - 9}" class="mono" font-size="9.5" fill="#6E7681">'
                f"{dt_obj.strftime('%b')}</text>"
            )

    # Loop timing: jet sweeps across 0 -> 0.80 of 14s loop, holds/respawns 0.80 -> 1.00
    loop_dur = 14.0
    sweep_end = 0.80
    respawn_start = 0.90
    respawn_end = 0.96

    # Map each active column to its hit time when the jet passes directly underneath
    active_by_col: dict[int, list[tuple[int, dict]]] = {}
    for col, row, d in cells:
        if int(d["level"]) > 0:
            active_by_col.setdefault(col, []).append((row, d))

    # Build grid cells (green blocks fade & pop when hit by the jet's laser, then respawn!)
    rects: list[str] = []
    lasers: list[str] = []
    for col, row, d in cells:
        x = grid_x + col * step
        y = grid_y + row * step
        lvl = int(d["level"])
        fill = LEVEL_COLORS.get(lvl, LEVEL_COLORS[0])
        tip = html.escape(f"{d['date']}: {d['count']} contribution{'s' if d['count'] != 1 else ''}")

        if lvl == 0:
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" rx="2.5" '
                f'fill="{fill}" opacity="0.55"><title>{tip}</title></rect>'
            )
        else:
            frac = col / max(1, num_cols - 1)
            t_hit = frac * sweep_end
            # Stagger row disappearance bottom->top by a tiny 0.008 so it looks blasted upward!
            t_row = t_hit + (6 - row) * 0.004
            t0 = max(0.0, t_row - 0.004)
            t1 = t_row
            t2 = min(respawn_start - 0.01, t_row + 0.018)
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{fill}">'
                f'<title>{tip}</title>'
                f'<animate attributeName="opacity" dur="{loop_dur:.1f}s" repeatCount="indefinite" '
                f'keyTimes="0;{_kt(t0)};{_kt(t1)};{_kt(t2)};{_kt(respawn_start)};{_kt(respawn_end)};1" '
                f'values="1;1;0.95;0;0;1;1" />'
                f'<animate attributeName="fill" dur="{loop_dur:.1f}s" repeatCount="indefinite" '
                f'keyTimes="0;{_kt(t0)};{_kt(t1)};{_kt(t2)};{_kt(respawn_end)};1" '
                f'values="{fill};{fill};#F0F6FC;{fill};{fill};{fill}" />'
                f"</rect>"
            )

    # Emit crisp vertical laser beams firing from the jet up to the topmost active cell in each active column
    for col, items in sorted(active_by_col.items()):
        top_row = min(r for r, _ in items)
        cx = grid_x + col * step + cell_size / 2
        y_top = grid_y + top_row * step
        y_bot = jet_y - 16
        frac = col / max(1, num_cols - 1)
        t_fire = frac * sweep_end
        t_pre = max(0.0, t_fire - 0.004)
        t_peak = t_fire + 0.002
        t_end = min(sweep_end + 0.05, t_fire + 0.022)
        lasers.append(
            f'<line x1="{cx:.1f}" y1="{y_bot:.1f}" x2="{cx:.1f}" y2="{y_top:.1f}" '
            f'stroke="#38BDF8" stroke-width="2" stroke-linecap="round" opacity="0">'
            f'<animate attributeName="opacity" dur="{loop_dur:.1f}s" repeatCount="indefinite" '
            f'keyTimes="0;{_kt(t_pre)};{_kt(t_peak)};{_kt(t_end)};1" '
            f'values="0;0;0.95;0;0" />'
            f"</line>"
            f'<circle cx="{cx:.1f}" cy="{y_top + cell_size / 2:.1f}" r="3" fill="#F0F6FC" opacity="0">'
            f'<animate attributeName="opacity" dur="{loop_dur:.1f}s" repeatCount="indefinite" '
            f'keyTimes="0;{_kt(t_pre)};{_kt(t_peak)};{_kt(t_end)};1" '
            f'values="0;0;1;0;0" />'
            f'<animate attributeName="r" dur="{loop_dur:.1f}s" repeatCount="indefinite" '
            f'keyTimes="0;{_kt(t_pre)};{_kt(t_peak)};{_kt(t_end)};1" '
            f'values="2;2;9;2;2" />'
            f"</circle>"
        )

    # Jet motion X range: sweeps left edge -> right edge across sweep_end, resets smoothly while invisible
    x_start = grid_x + cell_size / 2
    x_end = grid_x + (num_cols - 1) * step + cell_size / 2

    # Only 2 clean stat cards: Contributions & Active Days (no streaks!)
    cards = [
        ("CONTRIBUTIONS (2026)", str(stats["total"]), "#39D353"),
        ("ACTIVE DAYS", str(stats["active_days"]), "#38BDF8"),
    ]
    card_w = 240
    card_gap = 20
    total_cards_w = len(cards) * card_w + (len(cards) - 1) * card_gap
    cards_start_x = (svg_w - total_cards_w) / 2
    card_els: list[str] = []
    for idx, (label, val, color) in enumerate(cards):
        cx = cards_start_x + idx * (card_w + card_gap)
        card_els.append(
            f'<g transform="translate({cx:.1f}, 24)">'
            f'<rect x="0" y="0" width="{card_w}" height="46" rx="10" fill="#161B22" stroke="#30363D" stroke-width="1"/>'
            f'<text x="16" y="18" class="mono" font-size="9.2" fill="#8B949E" letter-spacing="0.6">{label}</text>'
            f'<text x="16" y="38" class="mono" font-size="18" font-weight="700" fill="{color}">{val}</text>'
            f"</g>"
        )

    updated_str = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")

    # Minimal subtle legend bottom-right
    legend_x = svg_w - 60 - (5 * 12 + 4 * 3)
    legend_els = [
        f'<text x="{legend_x - 30}" y="270" class="mono" font-size="9" fill="#6E7681">Less</text>'
    ]
    for i in range(5):
        lx = legend_x + i * 15
        legend_els.append(
            f'<rect x="{lx}" y="261" width="10" height="10" rx="2" fill="{LEVEL_COLORS[i]}"/>'
        )
    legend_els.append(
        f'<text x="{legend_x + 5 * 15 + 3}" y="270" class="mono" font-size="9" fill="#6E7681">More</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}" role="img" aria-label="GitHub 2026 contributions arcade view for {html.escape(username)}">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace; }}
    @keyframes flame {{ 0%, 100% {{ opacity: 0.95; }} 50% {{ opacity: 0.45; }} }}
    .flame {{ animation: flame 0.25s linear infinite; }}
  </style>

  <!-- Clean Dark Void Canvas (no busy borders/chrome) -->
  <rect x="0" y="0" width="{svg_w}" height="{svg_h}" rx="14" fill="#0D1117"/>

  <!-- Subtle distant star specks in the void -->
  <circle cx="96" cy="42" r="1" fill="#8B949E" opacity="0.35"/>
  <circle cx="826" cy="54" r="1.2" fill="#38BDF8" opacity="0.3"/>
  <circle cx="48" cy="236" r="1" fill="#8B949E" opacity="0.3"/>
  <circle cx="878" cy="218" r="1.1" fill="#3FB950" opacity="0.3"/>

  <!-- 2 Clean Stat Cards -->
  {''.join(card_els)}

  <!-- Month Labels -->
  {''.join(month_labels)}

  <!-- Contribution Heatmap Blocks (blast & respawn) -->
  {''.join(rects)}

  <!-- Laser Beams & Impact Flashes -->
  {''.join(lasers)}

  <!-- Minimal Sleek Fighter Jet Sweeping Across the Void Flight Deck -->
  <g transform="translate(0, {jet_y:.1f})">
    <g>
      <animateTransform attributeName="transform" type="translate" dur="{loop_dur:.1f}s" repeatCount="indefinite"
        keyTimes="0;{sweep_end:.2f};0.85;0.88;1"
        values="{x_start:.1f} 0;{x_end:.1f} 0;{x_end + 36:.1f} 0;{x_start - 36:.1f} 0;{x_start:.1f} 0" />
      <animate attributeName="opacity" dur="{loop_dur:.1f}s" repeatCount="indefinite"
        keyTimes="0;0.78;0.84;0.90;0.96;1"
        values="1;1;0;0;1;1" />
      <!-- Thruster glow -->
      <polygon points="-4,6 0,15 4,6" fill="#3FB950" class="flame"/>
      <polygon points="-2,6 0,11 2,6" fill="#F0F6FC" class="flame"/>
      <!-- Fighter jet silhouette (pointing UP at the green blocks) -->
      <polygon points="0,-16 -12,4 -4,2 -5,7 5,7 4,2 12,4" fill="#38BDF8" stroke="#F0F6FC" stroke-width="0.9" stroke-linejoin="round"/>
      <!-- Cockpit canopy -->
      <ellipse cx="0" cy="-6" rx="2.2" ry="4" fill="#0D1117"/>
      <!-- Nose cannon tip -->
      <circle cx="0" cy="-16" r="1.4" fill="#F0F6FC"/>
    </g>
  </g>

  <!-- Minimal Footer -->
  <text x="64" y="270" class="mono" font-size="9" fill="#6E7681">{html.escape(username)} · {stats['start_date']} → {stats['end_date']} · updated {updated_str}</text>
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
