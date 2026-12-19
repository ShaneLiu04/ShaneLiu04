#!/usr/bin/env python3
"""Render ShaneLiu04's theme-aware GitHub profile cards.

The cards are self-contained SVG files: no external fonts, scripts, or images.
They are regenerated from GitHub's public contribution calendar by the
``profile.yml`` workflow and committed next to the README.

Usage:
    python scripts/generate_profile.py
    python scripts/generate_profile.py --snapshot data/contributions.json
    python scripts/generate_profile.py --as-of 2026-12-11
"""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
import time
from datetime import date, datetime, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
USERNAME = "ShaneLiu04"
HANDLE = "@ShaneLiu04"
TIMEZONE = ZoneInfo("Asia/Shanghai")

PALETTES = {
    "light": {
        "paper": "#f8fafd",
        "wash": "#eef3fa",
        "ink": "#1e2a3b",
        "muted": "#788aa2",
        "faint": "#a6b4c6",
        "line": "#d8e2ef",
        "accent": "#6c5bd4",
        "accent2": "#0d8fa8",
        "gold": "#b47b25",
        "orange": "#c27a1c",
        "green": "#4f8a63",
        "red": "#c76c69",
        "shadow": "#b7acd9",
        "cells": ["#e9edf6", "#c8d2e6", "#9badd0", "#6e86b2", "#45618f"],
        "star": "#c1cde0",
        "glow": "#8b7de0",
        "chrome_red": "#e58b85",
        "chrome_gold": "#e3b66d",
        "chrome_green": "#82bd97",
        "name_grad_a": ["#bfdbfe", "#93c5fd", "#7aa7e8"],
        "name_grad_b": ["#ddd6fe", "#c4b5fd", "#a78bfa"],
    },
    "dark": {
        "paper": "#0b0f1a",
        "wash": "#101827",
        "ink": "#e5edf8",
        "muted": "#8b9db6",
        "faint": "#5f718a",
        "line": "#26344a",
        "accent": "#a78bfa",
        "accent2": "#67e8f9",
        "gold": "#f0c674",
        "orange": "#f2a94e",
        "green": "#7ee0a1",
        "red": "#f08a86",
        "shadow": "#31245c",
        "cells": ["#172133", "#263653", "#40577c", "#7088b1", "#b8c8e2"],
        "star": "#53647d",
        "glow": "#8b5cf6",
        "chrome_red": "#d77d78",
        "chrome_gold": "#d9aa62",
        "chrome_green": "#74b58e",
        "name_grad_a": ["#e0f2fe", "#a5f3fc", "#93c5fd"],
        "name_grad_b": ["#f5f3ff", "#ddd6fe", "#c4b5fd"],
    },
}

SANS = (
    '-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",'
    '"Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif'
)
MONO = (
    'ui-monospace,"SFMono-Regular","Cascadia Code","Cascadia Mono",Menlo,'
    'Consolas,"Liberation Mono","Noto Sans Mono",monospace'
)
SERIF = '"Songti SC","STSong","Noto Serif CJK SC","Noto Serif SC",serif'

PULSE_WAVE = "M34.00 334.00H50.03Q52.81 330.08 55.59 332.83L57.44 335.73L61.15 326.83L64.85 343.33L66.71 335.23Q69.49 328.28 72.27 334.93H85.42H98.58Q101.36 330.45 104.14 333.20L105.99 336.10L109.70 323.50L113.40 343.70L115.26 335.60Q118.04 328.65 120.82 335.30H136.84H152.87Q155.65 330.51 158.43 333.26L160.28 336.16L163.99 325.46L167.70 343.76L169.55 335.66Q172.33 328.71 175.11 335.36H188.27H201.42Q204.20 330.88 206.98 333.63L208.83 336.53L212.54 307.63L216.25 344.13L218.10 336.03Q220.88 329.08 223.66 335.73H239.69H255.72Q258.50 330.94 261.28 333.69L263.13 336.59L266.83 300.39L270.54 344.19L272.39 336.09Q275.17 329.14 277.95 335.79H291.11H304.27Q307.05 331.31 309.83 334.06L311.68 336.96L315.38 328.96L319.09 344.56L320.94 336.46Q323.72 329.51 326.50 336.16H342.53H358.56Q361.34 331.37 364.12 334.12L365.97 337.02L369.68 322.62L373.38 344.62L375.24 336.52Q378.02 329.57 380.80 336.22H393.95H407.11Q409.89 331.74 412.67 334.49L414.52 337.39L418.23 330.29L421.93 344.99L423.79 336.89Q426.57 329.94 429.35 336.59H445.38H461.40Q464.18 331.80 466.96 334.55L468.82 337.45L472.52 328.55L476.23 345.05L478.08 336.95Q480.86 330.00 483.64 336.64H496.80H509.95Q512.73 332.17 515.51 334.92L517.37 337.82L521.07 329.82L524.78 345.42L526.63 337.32Q529.41 330.37 532.19 337.01H548.22H564.25Q567.03 332.23 569.81 334.98L571.66 337.88L575.37 321.68L579.07 345.48L580.93 337.37Q583.71 330.42 586.48 337.07H599.64H612.80Q615.58 332.60 618.36 335.35L620.21 338.25L623.92 308.45L627.62 345.85L629.48 337.75Q632.26 330.79 635.03 337.44H651.06H667.09Q669.87 332.66 672.65 335.41L674.50 338.31L678.21 331.21L681.92 345.90L683.77 337.80Q686.55 330.85 689.33 337.50H702.49H754.00"


SNOWFLAKE = [
    "     .  |  .     ",
    "      \\ | /      ",
    "   . -- + -- .   ",
    "     \\ \\|/ /     ",
    "------  +  ------",
    "     / /|\\ \\     ",
    "   ´ -- + -- `   ",
    "      / | \\      ",
    "     ´  |  `     ",
]

FIGLET_SHANE = [
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2557\u2588\u2588\u2557  \u2588\u2588\u2557 \u2588\u2588\u2588\u2588\u2588\u2557 \u2588\u2588\u2588\u2557   \u2588\u2588\u2557\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2557",
    "\u2588\u2588\u2554\u2550\u2550\u2550\u2550\u255d\u2588\u2588\u2551  \u2588\u2588\u2551\u2588\u2588\u2554\u2550\u2550\u2588\u2588\u2557\u2588\u2588\u2588\u2588\u2557  \u2588\u2588\u2551\u2588\u2588\u2554\u2550\u2550\u2550\u2550\u255d",
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2557\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2551\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2551\u2588\u2588\u2554\u2588\u2588\u2557 \u2588\u2588\u2551\u2588\u2588\u2588\u2588\u2588\u2557",
    "\u255a\u2550\u2550\u2550\u2550\u2588\u2588\u2551\u2588\u2588\u2554\u2550\u2550\u2588\u2588\u2551\u2588\u2588\u2554\u2550\u2550\u2588\u2588\u2551\u2588\u2588\u2551\u255a\u2588\u2588\u2557\u2588\u2588\u2551\u2588\u2588\u2554\u2550\u2550\u255d",
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2551\u2588\u2588\u2551  \u2588\u2588\u2551\u2588\u2588\u2551  \u2588\u2588\u2551\u2588\u2588\u2551 \u255a\u2588\u2588\u2588\u2588\u2551\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2557",
    "\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u255d\u255a\u2550\u255d  \u255a\u2550\u255d\u255a\u2550\u255d  \u255a\u2550\u255d\u255a\u2550\u255d  \u255a\u2550\u2550\u2550\u255d\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u255d",
]

FIGLET_LIU = [
    "\u2588\u2588\u2557     \u2588\u2588\u2557\u2588\u2588\u2557   \u2588\u2588\u2557",
    "\u2588\u2588\u2551     \u2588\u2588\u2551\u2588\u2588\u2551   \u2588\u2588\u2551",
    "\u2588\u2588\u2551     \u2588\u2588\u2551\u2588\u2588\u2551   \u2588\u2588\u2551",
    "\u2588\u2588\u2551     \u2588\u2588\u2551\u2588\u2588\u2551   \u2588\u2588\u2551",
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2557\u2588\u2588\u2551\u255a\u2588\u2588\u2588\u2588\u2588\u2588\u2554\u255d",
    "\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u255d\u255a\u2550\u255d \u255a\u2550\u2550\u2550\u2550\u2550\u255d",
]


# ---------------------------------------------------------------------------
# Contribution calendar
# ---------------------------------------------------------------------------


class CalendarParser(HTMLParser):
    """Read GitHub's contribution cells and their tooltips."""

    def __init__(self) -> None:
        super().__init__()
        self.cells: dict[str, dict[str, object]] = {}
        self.tips: dict[str, str] = {}
        self._tip_for: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if "data-date" in values and "data-level" in values:
            self.cells[str(values["id"])] = {
                "date": values["data-date"],
                "level": int(values["data-level"] or 0),
            }
        if tag == "tool-tip":
            self._tip_for = values.get("for")
            if self._tip_for:
                self.tips[self._tip_for] = ""

    def handle_data(self, data: str) -> None:
        if self._tip_for:
            self.tips[self._tip_for] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip":
            self._tip_for = None

    def days(self, as_of: date) -> list[dict[str, object]]:
        result: list[dict[str, object]] = []
        for key, cell in self.cells.items():
            day = str(cell["date"])
            if not (f"{as_of.year}-01-01" <= day <= as_of.isoformat()):
                continue
            tip = self.tips.get(key, "").strip()
            match = re.match(r"([\d,]+) contributions?\b", tip)
            if match:
                count = int(match.group(1).replace(",", ""))
            elif tip.startswith("No contributions"):
                count = 0
            else:
                raise ValueError(f"Unrecognized contribution tooltip for {day}: {tip!r}")
            if bool(count) != bool(cell["level"]):
                raise ValueError(f"Contribution level/count mismatch on {day}")
            result.append({"date": day, "level": int(cell["level"]), "count": count})
        result.sort(key=lambda row: str(row["date"]))
        expected = (as_of - date(as_of.year, 1, 1)).days + 1
        if len(result) != expected or len({str(row["date"]) for row in result}) != expected:
            raise ValueError(f"Incomplete calendar: expected {expected} days, got {len(result)}")
        return result


def summarize(days: list[dict[str, object]]) -> dict[str, object]:
    run = longest = 0
    longest_end: str | None = None
    for row in days:
        run = run + 1 if int(row["count"]) else 0
        if run > longest:
            longest = run
            longest_end = str(row["date"])

    # A day that is still in progress should not break yesterday's streak.
    active_days = days if int(days[-1]["count"]) else days[:-1]
    current = 0
    for row in reversed(active_days):
        if not int(row["count"]):
            break
        current += 1
    end = date.fromisoformat(str(active_days[-1]["date"])) if active_days and current else None
    return {
        "total": sum(int(row["count"]) for row in days),
        "activeDays": sum(bool(int(row["count"])) for row in days),
        "currentStreak": current,
        "currentStart": (end - timedelta(days=current - 1)).isoformat() if end else None,
        "currentEnd": end.isoformat() if end else None,
        "longestStreak": longest,
        "longestEnd": longest_end,
    }


def fetch_calendar(as_of: date) -> dict[str, object]:
    url = (
        f"https://github.com/users/{USERNAME}/contributions"
        f"?from={as_of.year}-01-01&to={as_of.isoformat()}"
    )
    for attempt in range(3):
        try:
            request = Request(
                url,
                headers={
                    "User-Agent": f"{USERNAME}-profile/1.0",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            with urlopen(request, timeout=45) as response:
                html = response.read().decode("utf-8")
            parser = CalendarParser()
            parser.feed(html)
            days = parser.days(as_of)
            return {
                "source": url,
                "asOf": as_of.isoformat(),
                "days": days,
                "summary": summarize(days),
            }
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
    raise AssertionError("unreachable")


# ---------------------------------------------------------------------------
# SVG helpers
# ---------------------------------------------------------------------------


def text(
    x: float,
    y: float,
    value: object,
    size: float = 12,
    fill: str = "currentColor",
    anchor: str | None = None,
    weight: int | None = None,
    cls: str = "mono",
    extra: str = "",
) -> str:
    attrs = [f'x="{x:g}"', f'y="{y:g}"', f'font-size="{size:g}"', f'fill="{fill}"', f'class="{cls}"']
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{escape(str(value))}</text>'


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str | None = "none",
    stroke: str = "none",
    rx: float = 0,
    opacity: float | None = None,
    cls: str = "",
    extra: str = "",
) -> str:
    attrs = [
        f'x="{x:g}"',
        f'y="{y:g}"',
        f'width="{w:g}"',
        f'height="{h:g}"',
        f'rx="{rx:g}"',
        f'stroke="{stroke}"',
    ]
    if fill is not None:
        attrs.insert(5, f'fill="{fill}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity:g}"')
    if cls:
        attrs.append(f'class="{cls}"')
    if extra:
        attrs.append(extra)
    return f'<rect {" ".join(attrs)}/>'


def path(d: str, stroke: str = "none", fill: str = "none", width: float = 1, extra: str = "") -> str:
    attrs = [f'd="{d}"', f'fill="{fill}"', f'stroke="{stroke}"', f'stroke-width="{width:g}"']
    if extra:
        attrs.append(extra)
    return f'<path {" ".join(attrs)}/>'


def defs(theme: str) -> str:
    p = PALETTES[theme]
    def stops_for(colors: list[str]) -> str:
        return "".join(
            f'<stop offset="{i / (len(colors) - 1):g}" stop-color="{color}"/>'
            for i, color in enumerate(colors)
        )
    stops_a = stops_for(p["name_grad_a"])
    stops_b = stops_for(p["name_grad_b"])
    return f"""<defs>
  <linearGradient id="nameGradA" x1="0" y1="0" x2="1" y2="0">{stops_a}</linearGradient>
  <linearGradient id="nameGradB" x1="0" y1="0" x2="1" y2="0">{stops_b}</linearGradient>
  <filter id="tinyGlow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="1.4" result="blur"/>
    <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>"""


def common_styles(theme: str) -> str:
    p = PALETTES[theme]
    return f"""
text{{font-family:{MONO};}}
.mono{{font-family:{MONO};}}
.sans{{font-family:{SANS};}}
.serif{{font-family:{SERIF};}}
.muted{{fill:{p['muted']};}}
.cursor{{animation:blink 1.2s step-end infinite;}}
.status{{animation:status 2.6s ease-in-out infinite;}}
.wave-sweep{{stroke-dasharray:140 2000;animation:wavesweep 3s linear infinite;}}
.wave-fade{{animation:wavefade 3s linear infinite;}}
.cell-wave{{animation:cellwave 7s ease-in-out infinite;}}
.glyph-gather{{opacity:0;animation:gather 16s ease-in-out infinite;}}
.snow{{animation:snowfall 14s linear infinite;}}
@keyframes blink{{0%,45%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes status{{50%{{opacity:.35}}}}
@keyframes wavesweep{{from{{stroke-dashoffset:0}}to{{stroke-dashoffset:-1000}}}}
@keyframes wavefade{{0%{{opacity:0}}12%,84%{{opacity:1}}100%{{opacity:0}}}}
@keyframes cellwave{{0%,7%{{opacity:.35}}14%,86%{{opacity:1}}94%,100%{{opacity:.35}}}}
@keyframes gather{{0%{{opacity:0;transform:translate(var(--dx),var(--dy))}}12%,83%{{opacity:1;transform:translate(0,0)}}90%,100%{{opacity:0;transform:translate(var(--dx),var(--dy))}}}}
@keyframes snowfall{{0%{{transform:translate(0,-9px) rotate(0deg);opacity:0}}15%,65%{{opacity:.55}}100%{{transform:translate(-18px,44px) rotate(140deg);opacity:0}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}.motion{{display:none!important}}.wave-sweep{{display:none!important}}.wave-fade{{display:none!important}}.glyph-gather{{opacity:1!important}}.snow{{opacity:.45!important}}}}
"""


def svg_document(
    width: float,
    height: float,
    body: str,
    theme: str,
    title: str,
    description: str,
    extra_styles: str = "",
) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
        f'viewBox="0 0 {width:g} {height:g}" role="img" aria-labelledby="card-title card-desc">\n'
        f"<title id=\"card-title\">{escape(title)}</title>\n"
        f"<desc id=\"card-desc\">{escape(description)}</desc>\n"
        f"{defs(theme)}\n<style>{common_styles(theme)}{extra_styles}</style>\n"
        f"{body}\n</svg>\n"
    )


def terminal_frame(width: float, height: float, title: str, theme: str, meta: str = "utf-8") -> tuple[str, str]:
    """Return (chrome, content_origin_y)."""
    p = PALETTES[theme]
    chrome = rect(0.5, 0.5, width - 1, height - 1, p["paper"], p["line"], 12)
    chrome += (
        f'<path d="M0 12A12 12 0 0 1 12 0H{width - 12:g}A12 12 0 0 1 {width:g} 12V31H0Z" '
        f'fill="{p["wash"]}"/>'
    )
    chrome += f'<path d="M0 31H{width:g}" stroke="{p["line"]}"/>'
    for cx, color in [(18, p["chrome_red"]), (34, p["chrome_gold"]), (50, p["chrome_green"])]:
        chrome += f'<circle cx="{cx}" cy="16" r="4.2" fill="{color}" opacity=".92"/>'
    chrome += text(width / 2, 20, title, 9.5, p["muted"], "middle", cls="mono")
    chrome += text(width - 16, 20, meta, 8.5, p["faint"], "end", cls="mono")
    return chrome, 50


def prompt(x: float, y: float, command: str, theme: str, cursor: bool = True) -> str:
    p = PALETTES[theme]
    body = text(x, y, HANDLE, 10, p["accent"], weight=600, cls="mono")
    arrow_x = x + len(HANDLE) * 6.0 + 10
    body += text(arrow_x, y, "➜", 10, p["accent2"], cls="mono")
    body += text(arrow_x + 18, y, "~", 10, p["gold"], cls="mono")
    body += text(arrow_x + 30, y, "$", 10, p["faint"], cls="mono")
    body += text(arrow_x + 42, y, command, 10, p["muted"], cls="mono")
    if cursor:
        body += rect(arrow_x + 47 + len(command) * 6.0, y - 9, 5, 11, p["accent"], "none", 1, cls="cursor")
    return body


def center_ornament(theme: str, cx: float, cy: float) -> str:
    """Momoyeyu-style ASCII snowflake: characters gather into a star."""
    p = PALETTES[theme]
    cols = max(len(row) for row in SNOWFLAKE)
    col_w, row_h = 4.2, 11.0
    x0 = cx - (cols - 1) * col_w / 2
    y0 = cy - (len(SNOWFLAKE) - 1) * row_h / 2
    body = ""
    for row, line in enumerate(SNOWFLAKE):
        for col, char in enumerate(line):
            if char == " ":
                continue
            dx = ((row * 7 + col * 3) % 11 - 5) * 4
            dy = ((row * 3 + col * 5) % 9 - 4) * 4
            delay = (row + col) * .05
            body += (
                f'<g class="glyph-gather" style="--dx:{dx}px;--dy:{dy}px;animation-delay:{delay:.2f}s">'
                f'{text(x0 + col * col_w, y0 + row * row_h, char, 9, p["accent2"], "middle", cls="mono")}'
                f"</g>"
            )
    return body


def heartbeat(theme: str) -> str:
    """The horizontal pulse.svg waveform as a two-slot looping highlight queue."""
    p = PALETTES[theme]
    body = '<g transform="translate(0 -58)">'
    body += path(PULSE_WAVE, p["accent2"], "none", 1.4, 'opacity=".28"')
    for delay in (0.0, -1.5):
        style = f' style="animation-delay:{delay}s"' if delay else ""
        body += f'<g class="wave-fade"{style}>'
        body += path(
            PULSE_WAVE,
            p["accent2"],
            "none",
            5.2,
            f'pathLength="1000" class="wave-sweep" opacity=".10" stroke-linecap="round"{style}',
        )
        body += path(
            PULSE_WAVE,
            p["accent2"],
            "none",
            2.15,
            f'pathLength="1000" class="wave-sweep" filter="url(#tinyGlow)" stroke-linecap="round"{style}',
        )
        body += "</g>"
    body += "</g>"
    return body


def figlet_word(rows: list[str], x: float, y: float, size: float, gradient: str, theme: str, trim_right_shadow: bool = False) -> tuple[str, float]:
    """Render pyfiglet ansi_shadow rows: one gradient path + muted edge glyphs."""
    p = PALETTES[theme]
    cw, lh = size * .6, size * 1.32
    shadows: list[str] = []
    blocks: list[str] = []
    max_col = max(len(line) for line in rows)
    for row, line in enumerate(rows):
        for col, char in enumerate(line):
            if char == " ":
                continue
            px, py = x + col * cw, y + row * lh
            if char == "█":
                blocks.append(f"M{px:.2f} {py:.2f}h{cw + .08:.2f}v{lh + .08:.2f}h-{cw + .08:.2f}Z")
            else:
                if trim_right_shadow and col >= max_col - 2:
                    continue
                shadows.append(text(px, py + size * 1.02, char, size, p["muted"], cls="mono"))
    body = f'<g opacity=".72">{"".join(shadows)}</g>'
    body += f'<path d="{"".join(blocks)}" fill="url(#{gradient})"/>'
    width = max_col * cw
    return body, width


def snow(theme: str) -> str:
    """Small drifting snowflakes, matching the reference header's ambient motion."""
    p = PALETTES[theme]
    flake = "M0-4V4M-3.46-2 3.46 2M-3.46 2 3.46-2M0-4l-1 1M0-4l1 1M0 4l-1-1M0 4l1-1"
    body = ""
    for i in range(12):
        x = 42 + (i * 79) % 700
        y = 53 + (i * 37) % 178
        delay = -(i * 1.7)
        duration = 14 + i % 6
        scale = .65 + (i % 3) * .2
        color = p["accent2"] if i % 2 else p["accent"]
        body += (
            f'<g transform="translate({x} {y}) scale({scale:.2f})">'
            f'<g class="snow" style="animation-duration:{duration}s;animation-delay:{delay:.1f}s">'
            f'<path d="{flake}" fill="none" stroke="{color}" stroke-width=".8" stroke-linecap="round"/>'
            f"</g></g>"
        )
    return body


def header(theme: str) -> str:
    p = PALETTES[theme]
    w, h = 788, 330
    chrome, _ = terminal_frame(w, h, f"{HANDLE} — profile", theme, "utf-8 / tty01")
    body = chrome
    body += snow(theme)
    body += text(30, 58, HANDLE, 10, p["accent"], weight=600, cls="mono")
    arrow_x = 30 + len(HANDLE) * 6.0 + 10
    body += text(arrow_x, 58, "➜", 10, p["accent2"], cls="mono")
    body += text(arrow_x + 18, 58, "~", 10, p["gold"], cls="mono")
    body += rect(arrow_x + 32, 49, 6, 12, p["accent2"], "none", 1, cls="cursor")

    title_size = 10.5
    cw = title_size * .6
    word_a_w = max(len(line) for line in FIGLET_SHANE) * cw
    word_b_w = max(len(line) for line in FIGLET_LIU) * cw
    gap = 80.0
    total = word_a_w + gap + word_b_w
    start_x = (w - total) / 2
    top = 76.0
    word_a, _ = figlet_word(FIGLET_SHANE, start_x, top, title_size, "nameGradA", theme, trim_right_shadow=True)
    word_b, _ = figlet_word(FIGLET_LIU, start_x + word_a_w + gap, top, title_size, "nameGradB", theme)
    body += word_a + word_b
    # SHANE's inner ink edge lands half a cell inside its nominal box; offset the mark to match.
    gap_center = start_x + word_a_w + gap / 2 - cw / 2
    body += center_ornament(theme, gap_center, top + 3 * title_size * 1.32)
    body += text(w / 2, 184, "AI Engineer @ HUAWEI ADS", 10.5, p["ink"], "middle", 600, cls="sans")
    body += text(w / 2, 210, "SCUT · AI Undergraduate", 9.5, p["muted"], "middle", cls="mono")
    body += heartbeat(theme)
    body += text(w / 2, 312, "精力分配决定层次  ·  见路不走", 11, p["ink"], "middle", cls="sans")
    return svg_document(
        w,
        h,
        body,
        theme,
        f"Shane Liu — {HANDLE} — AI Engineer at HUAWEI ADS",
        "Pixel cover with an ASCII snowflake centre, SCUT AI undergraduate and a horizontal pulse waveform.",
    )


# ---------------------------------------------------------------------------
# GitHub stats + contribution trail
# ---------------------------------------------------------------------------


def month_positions(
    days: list[dict[str, object]], origin: date, step: float, x0: float, theme: str
) -> str:
    p = PALETTES[theme]
    body = ""
    last_month = None
    last_x = -99.0
    for row in days:
        current = date.fromisoformat(str(row["date"]))
        if current.month == last_month:
            continue
        last_month = current.month
        col = (current - origin).days // 7
        x = x0 + col * step
        if x - last_x < 21:
            continue
        last_x = x
        body += text(x, 222, calendar.month_abbr[current.month], 8, p["muted"], cls="mono")
    return body


def github_card(data: dict[str, object], theme: str) -> str:
    p = PALETTES[theme]
    w, h = 788, 386
    summary = data["summary"]
    assert isinstance(summary, dict)
    as_of = date.fromisoformat(str(data["asOf"]))
    year = str(data["asOf"])[:4]
    days = data["days"]
    assert isinstance(days, list)
    chrome, _ = terminal_frame(w, h, f"{HANDLE} — github", theme)
    body = chrome
    body += text(28, 58, "On GitHub", 13, p["ink"], weight=600, cls="sans")
    body += f'<circle cx="98" cy="54" r="2.4" fill="{p["green"]}" class="status"/>'
    body += text(760, 58, f"{year} · 截至 {as_of.month:02d}/{as_of.day:02d}", 8.5, p["muted"], "end", cls="mono")
    body += prompt(28, 86, f"git stats --year={year}", theme)
    # stats panel
    body += rect(20, 102, 748, 80, p["wash"], p["line"], 6, opacity=0.7)
    centers = [150, 394, 638]
    for x in [272, 516]:
        body += f'<path d="M{x} 116V168" stroke="{p["line"]}"/>'
    current_start = summary["currentStart"]
    if current_start:
        start = date.fromisoformat(str(current_start))
        end = date.fromisoformat(str(summary["currentEnd"]))
        span = f"{calendar.month_abbr[start.month]} {start.day:02d} – {calendar.month_abbr[end.month]} {end.day:02d}"
    else:
        span = "no active streak"
    stats = [
        (f'{int(summary["total"]):,}', "Contributions", year),
        (str(summary["currentStreak"]), "Current streak", span),
        (str(summary["longestStreak"]), "Longest streak", f"in {year}"),
    ]
    for center, (value, label, foot) in zip(centers, stats):
        body += text(center, 134, value, 23, p["ink"], "middle", 600, cls="mono")
        body += text(center, 154, label, 9.5, p["muted"], "middle", cls="mono")
        body += text(center, 171, foot, 8, p["faint"], "middle", cls="mono")
    # tiny icons
    body += f'<g stroke="{p["accent"]}" fill="none" stroke-width="1.1" transform="translate(87 120)"><rect width="5" height="5" rx="1"/><rect x="8" width="5" height="5" rx="1"/><rect y="8" width="5" height="5" rx="1"/><rect x="8" y="8" width="5" height="5" rx="1"/></g>'
    body += f'<path d="M334 119c1 2 2 4 2 6a5 5 0 0 1-10 0c0-2 1-4 2-6 0 2 1 3 2 4 1-2 3-3 4-4z" fill="{p["gold"]}" opacity=".9"/>'
    body += f'<g stroke="{p["accent2"]}" fill="none" stroke-width="1.2" transform="translate(577 119)"><path d="M0 10V4M5 10V0M10 10V6"/></g>'
    body += prompt(28, 208, f"git trail --year={year}", theme)
    # grid
    x0, y0 = 52.0, 238.0
    first = date.fromisoformat(str(days[0]["date"]))
    origin = first - timedelta(days=(first.weekday() + 1) % 7)
    last = date.fromisoformat(str(days[-1]["date"]))
    weeks = (last - origin).days // 7 + 1
    step = min(13.2, (w - 108) / weeks)
    cell = step - 2.4
    body += month_positions(days, origin, step, x0, theme)
    for label, row in [("M", 1), ("W", 3), ("F", 5)]:
        body += text(x0 - 12, y0 + row * step + 8, label, 7.5, p["faint"], cls="mono")
    active_cells = 0
    for row in days:
        current = date.fromisoformat(str(row["date"]))
        col = (current - origin).days // 7
        weekday = (current.weekday() + 1) % 7
        x = x0 + col * step
        y = y0 + weekday * step
        level = int(row["level"])
        count = int(row["count"])
        if count:
            active_cells += 1
            delay = -(col / max(weeks, 1)) * 7.0
            extra = f' class="cell-wave" style="animation-delay:{delay:.2f}s"'
        else:
            extra = ""
        body += (
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="{cell:.2f}" rx="2.2" '
            f'fill="{p["cells"][level]}"{extra}>'
            f'<title>{current.isoformat()}: {count} contributions</title></rect>'
        )
    # footer + legend
    body += text(26, 362, "Keep building, one commit at a time.", 8.5, p["muted"], cls="mono")
    body += text(650, 362, "Less", 7.5, p["faint"], cls="mono")
    for i, color in enumerate(p["cells"]):
        body += rect(674 + i * 11, 355, 7, 7, color, "none", 1)
    body += text(760, 362, "More", 7.5, p["faint"], "end", cls="mono")
    # small note
    body += text(760, 376, f"{active_cells} active days", 7, p["faint"], "end", cls="mono")
    return svg_document(
        w,
        h,
        body,
        theme,
        f"Shane Liu — GitHub {year}",
        f"{int(summary['total']):,} contributions, {summary['currentStreak']} day current streak, {summary['longestStreak']} day longest streak, and an animated contribution trail through {data['asOf']}.",
    )


# ---------------------------------------------------------------------------
# Badges
# ---------------------------------------------------------------------------


def badge_width(left: str, right: str) -> float:
    panel = 28 + len(left) * 5.8 + 8
    return panel + 10 + len(right) * 5.7 + 24


def badge(theme: str, left: str, right: str, icon: str) -> tuple[str, float]:
    p = PALETTES[theme]
    accent = {
        "github": p["accent2"],
        "repos": p["gold"],
        "leetcode": p["orange"],
        "red": p["red"],
    }.get(icon, p["accent"])
    width = badge_width(left, right)
    h = 32
    panel = 28 + len(left) * 5.8 + 8
    body = rect(0.5, 0.5, width - 1, h - 1, p["paper"], p["line"], 4)
    body += (
        f'<path d="M4 .5H{panel:g}V{h - .5}H4A3.5 3.5 0 0 1 .5 28.5V4A3.5 3.5 0 0 1 4 .5Z" '
        f'fill="{accent}" opacity=".10"/>'
    )
    body += (
        f'<g transform="translate(9 9)" fill="none" stroke="{accent}" stroke-width="1.25" '
        f'stroke-linecap="round" stroke-linejoin="round">'
    )
    if icon == "mail":
        body += '<rect x="1" y="2" width="12" height="9" rx="1.5"/><path d="M2 3l5 4 5-4"/>'
    elif icon == "code":
        body += '<path d="M4 2L1 6.5 4 11M10 2l3 4.5L10 11"/>'
    elif icon == "folder":
        body += '<path d="M1 3h4l1 1h5v7H1z"/><path d="M1 5h10"/>'
    elif icon == "red":
        body += '<path d="M7 11S2 8 2 4.8A2.5 2.5 0 0 1 7 3.6a2.5 2.5 0 0 1 5 1.2C12 8 7 11 7 11Z"/>'
    elif icon == "leetcode":
        body += '<rect x="1" y="1" width="12" height="12" rx="3"/><path d="M4.5 3.8V9.2H9.2"/><circle cx="9.4" cy="4.1" r="1" fill="' + accent + '" stroke="none"/>'
    else:
        body += '<circle cx="6" cy="6" r="4"/>'
    body += "</g>"
    body += text(28, 21, left, 9, accent, weight=600, cls="mono")
    body += text(panel + 10, 21, right, 9, p["ink"], cls="mono")
    body += (
        f'<path d="M{width - 13:g} 14L{width - 8:g} 9M{width - 11:g} 9H{width - 8:g}V12" '
        f'stroke="{accent}" stroke-width="1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return (
        svg_document(
            width,
            h,
            body,
            theme,
            f"{left}: {right}",
            f"{left} badge linking to {right}",
        ),
        width,
    )


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def write_assets(data: dict[str, object]) -> None:
    ASSETS.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    for theme in PALETTES:
        files = {
            f"header-{theme}.svg": header(theme),
            f"github-{theme}.svg": github_card(data, theme),
        }
        for name, value in files.items():
            (ASSETS / name).write_text(value, encoding="utf-8")
        for slug, left, right, icon in [
            ("email", "mail", "shaneliu04@foxmail.com", "mail"),
            ("leetcode", "leetcode", "ShaneLiu04", "leetcode"),
            ("xhs", "xhs", "ShaneLiu04", "red"),
        ]:
            value, _ = badge(theme, left, right, icon)
            (ASSETS / f"badge-{slug}-{theme}.svg").write_text(value, encoding="utf-8")
    (DATA / "contributions.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def validate_assets() -> None:
    expected = [
        *(f"{name}-{theme}.svg" for name in ("header", "github") for theme in PALETTES),
        *(f"badge-{slug}-{theme}.svg" for slug in ("email", "leetcode", "xhs") for theme in PALETTES),
    ]
    for name in expected:
        path = ASSETS / name
        value = path.read_text(encoding="utf-8")
        assert value.startswith("<svg"), f"{name} is not an SVG"
        assert "<script" not in value.lower(), f"{name} contains a script"
        assert "<foreignObject" not in value, f"{name} contains foreignObject"
        assert "http://" not in value.replace("http://www.w3.org/2000/svg", ""), f"{name} references an external URL"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, default=None)
    parser.add_argument("--snapshot", type=Path, default=None)
    args = parser.parse_args()

    as_of = args.as_of or datetime.now(TIMEZONE).date()
    if args.snapshot:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if not data.get("asOf"):
            data["asOf"] = data["days"][-1]["date"]
        data["summary"] = summarize(data["days"])
    else:
        try:
            data = fetch_calendar(as_of)
        except Exception as error:  # keep the last published cards if GitHub is unavailable
            snapshot = DATA / "contributions.json"
            if not snapshot.exists():
                raise
            print(f"calendar fetch failed ({error}); using {snapshot}", file=sys.stderr)
            data = json.loads(snapshot.read_text(encoding="utf-8"))
            data["summary"] = summarize(data["days"])

    write_assets(data)
    validate_assets()
    summary = data["summary"]
    print(
        f"Rendered profile cards through {data['asOf']}: "
        f"{summary['total']:,} contributions, current streak {summary['currentStreak']}, "
        f"longest streak {summary['longestStreak']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
