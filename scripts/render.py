#!/usr/bin/env python3
"""Draw the SVGs used in README.md. Standard library only.

    python3 scripts/render.py             draw everything
    python3 scripts/render.py --activity  only the GitHub activity panel

The activity panel reads public repositories from the GitHub API, using
GITHUB_TOKEN when it is set. Text is drawn as outlines (Onest, SIL OFL), so it
looks the same on every device.
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
ASSETS = HERE.parent / "assets"
FONTS = json.loads((HERE / "glyphs.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "nguyenlongnhat238")

THEMES = {
    "light": dict(text="#1F2328", muted="#59636E", line="#D1D9E0", accent="#1B3BDB"),
    "dark": dict(text="#F0F6FC", muted="#9198A1", line="#3D444D", accent="#8FA3FF"),
}

STACK = [
    ("AI", ["Claude", "Gemini", "Claude Code", "Cursor", "MCP servers", "AI agents"]),
    ("Backend", ["Python", "Django", "Flask", "Node.js", "Express", "GraphQL"]),
    ("Frontend", ["React", "Next.js", "TypeScript", "JavaScript", "HTML", "CSS"]),
    ("Data", ["PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "RabbitMQ", "Celery"]),
    ("Infrastructure", ["Docker", "Linux servers", "Azure", "GitLab CI/CD", "GitHub Actions", "Grafana"]),
]

# GitHub counts keel's Markdown/JSON templates as "Go Template"; they are not code.
SKIP_LANGUAGES = {"Go Template", "Blade"}
ROWS = 5

# Repositories shown under "Latest project", in this order.
PROJECTS = ["keel"]


class Canvas:
    def __init__(self, width):
        self.width, self.body, self.used = width, [], {}

    def add(self, markup):
        self.body.append(markup)

    def text(self, x, y, string, size, fill, weight=500, anchor="start", track=0):
        """Draw text with its baseline at y; returns the x where it ends."""
        width = measure(string, size, weight, track)
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        font, pen, uses = FONTS[str(weight)], 0, []
        scale = size / font["upem"]
        for i, char in enumerate(string):
            char = char if char in font["glyphs"] else "?"
            advance, path = font["glyphs"][char]
            if path:
                key = f"g{weight}-{ord(char)}"
                self.used[key] = path
                uses.append(f'<use href="#{key}" x="{round(pen)}"/>')
            pen += advance + track / scale + font["kern"].get(string[i:i + 2], 0)
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) '
                 f'scale({scale:.5f} -{scale:.5f})">{"".join(uses)}</g>')
        return x + width

    def rule(self, y, color):
        self.add(f'<path d="M0 {y + .5:.1f}H{self.width}" stroke="{color}"/>')

    def save(self, name, height, title, style=""):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in sorted(self.used.items()))
        style = f"<style>{style}</style>" if style else ""
        (ASSETS / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {height:g}" '
            f'width="{self.width}" height="{height:g}" role="img"><title>{escape(title)}</title>'
            f'{style}<defs>{defs}</defs>{"".join(self.body)}</svg>\n')


def measure(string, size, weight=500, track=0):
    font = FONTS[str(weight)]
    units = sum(font["glyphs"].get(c, font["glyphs"]["?"])[0] for c in string)
    units += sum(font["kern"].get(string[i:i + 2], 0) for i in range(len(string) - 1))
    return units * size / font["upem"] + track * len(string)


def fit(string, size, weight, limit):
    if measure(string, size, weight) <= limit:
        return string
    while string and measure(string + "...", size, weight) > limit:
        string = string[:-1]
    return string + "..."


# Banner: a request traced through the stack, the way a monitoring tool shows it.
def banner(name, width, height, title_lines, title_size, title_y, sub_size, spans, top, row, bar, label):
    ink, c = "#0E1B5E", Canvas(width)
    pad = 40 if width > 500 else 24
    c.add(f'<rect width="{width}" height="{height}" rx="14" fill="#1B3BDB"/>')
    y = title_y
    for line in title_lines:
        c.text(pad - title_size * .06, y, line, title_size, "#FFFFFF", 800, track=-title_size * .03)
        y += title_size * 1.02
    c.text(pad, y - title_size * 1.02 + sub_size * 2.05, "Full-stack developer and tech lead",
           sub_size, "#D5DDFF")
    for i, (text, level, start, end, color) in enumerate(spans):
        x, w = pad + start * (width - 2 * pad), (end - start) * (width - 2 * pad)
        y = top + level * row
        c.add(f'<g class="s" style="animation-delay:{.15 + i * .13:.2f}s">'
              f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bar}" rx="5" fill="{color}"/>')
        c.text(x + 9, y + bar / 2 + label * .35, text, label,
               "#FFFFFF" if color == "#4460EE" else ink, 700)
        c.add("</g>")
    c.save(name, height, "Nguyen Long Nhat, full-stack developer and tech lead",
           ".s{animation:s .7s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes s{from{opacity:.4;transform:translateX(-18px)}}"
           "@media (prefers-reduced-motion:reduce){.s{animation:none}}")


def stack(theme, wide):
    t, c = THEMES[theme], Canvas(846 if wide else 400)
    size, icon, gap = 15, 17, 18
    left = 112 if wide else 0
    y = 0
    for i, (group, items) in enumerate(STACK):
        if i:
            c.rule(y, t["line"])
        y += 30
        c.text(0, y, group, size, t["muted"] if wide else t["text"], 500 if wide else 700)
        if not wide:
            y += 31
        x = left
        for item in items:
            w = icon + 7 + measure(item, size)
            if x > left and x + w > c.width:
                x, y = left, y + 30
            c.add(f'<path fill="{t["accent"]}" transform="translate({x:.1f} {y - 14:.1f}) '
                  f'scale({icon / 24:.4f})" d="{ICONS[item]}"/>')
            c.text(x + icon + 7, y, item, size, t["text"])
            x += w + gap
        y += 20
    title = ". ".join(f"{g}: {', '.join(items)}" for g, items in STACK)
    c.save(f"stack-{'wide' if wide else 'narrow'}-{theme}.svg", y, title)


def wrap(string, size, weight, limit):
    lines = [""]
    for word in string.split():
        line = f"{lines[-1]} {word}".strip()
        if lines[-1] and measure(line, size, weight) > limit:
            lines.append(word)
        else:
            lines[-1] = line
    return lines


def fetch():
    """Language shares across public, non-fork repositories, and the listed projects."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    def get(path):
        request = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    totals, projects = Counter(), {}
    for repo in get(f"/users/{USER}/repos?per_page=100&sort=pushed"):
        if repo["fork"] or repo["private"] or repo["name"] == USER or not repo["language"]:
            continue
        totals.update(get(f"/repos/{USER}/{repo['name']}/languages"))
        projects[repo["name"]] = (repo["name"], repo["language"], repo["description"] or "",
                                  datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00")))
    for language in SKIP_LANGUAGES:
        totals.pop(language, None)
    whole = sum(totals.values())
    if not whole:
        raise SystemExit("GitHub returned no language data; keeping the current panel")
    return [(n, v / whole * 100) for n, v in totals.most_common(ROWS)], [projects[p] for p in PROJECTS if p in projects]


def activity(theme, wide, languages, latest):
    t, c = THEMES[theme], Canvas(846 if wide else 400)
    size, row, column = 15, 36, 384 if wide else 400

    def heading(x, y, title, note):
        end = c.text(x, y, title, 17, t["text"], 700)
        c.text(end + 10, y, note, 13, t["muted"])

    heading(0, 22, "Languages", "public repos, templates excluded")
    bar_x, bar_max = 104, column - 104 - 52
    for i, (name, share) in enumerate(languages):
        y = 64 + i * row
        c.text(0, y, fit(name, size, 500, bar_x - 10), size, t["text"])
        w = max(share / languages[0][1] * bar_max, 3)
        r = min(4, w / 2)
        c.add(f'<path fill="{t["accent"]}" d="M{bar_x} {y - 12}h{w - r:.1f}a{r:.1f} {r:.1f} 0 0 1 {r:.1f} {r:.1f}'
              f'v{14 - 2 * r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}H{bar_x}z"/>')
        c.text(bar_x + w + 9, y, "<1%" if share < 1 else f"{share:.0f}%", 14, t["muted"])

    x0, top = (c.width - column, 0) if wide else (0, 64 + len(languages) * row + 10)
    heading(x0, top + 22, "Latest project" if len(latest) == 1 else "Latest projects", "")
    y = top + 64
    for i, (name, language, about, pushed) in enumerate(latest):
        if i:
            c.add(f'<path d="M{x0} {y - 32.5:.1f}h{column}" stroke="{t["line"]}"/>')
        c.text(x0, y, fit(name, 20, 700, 230), 20, t["text"], 700)
        c.text(x0 + column, y, f"{language}, {pushed:%b %Y}", 14, t["muted"], anchor="end")
        y += 30
        for line in wrap(about, size, 500, column):
            c.text(x0, y, line, size, t["muted"])
            y += 23
        y += 32

    title = ("Languages: " + ", ".join(f"{n} {s:.0f}%" for n, s in languages)
             + ". Latest projects: " + ", ".join(p[0] for p in latest))
    left_end = 64 + (len(languages) - 1) * row + 18
    c.save(f"activity-{'wide' if wide else 'narrow'}-{theme}.svg",
           max(left_end, y - 42), title)


def main():
    if "--activity" not in sys.argv:
        frame, app, store, job, model = "#4460EE", "#D5DDFF", "#93A6FF", "#FFC94A", "#FF8F70"
        banner("banner-wide.svg", 846, 336, ["Nguyen Long Nhat"], 84, 106, 25, [
            ("Next.js", 0, 0, 1, frame), ("Django", 1, .06, .74, app),
            ("Redis", 2, .1, .2, store), ("PostgreSQL", 2, .215, .44, store),
            ("Celery", 3, .4, .95, job), ("Claude", 4, .47, .86, model)], 188, 25, 20, 12)
        banner("banner-narrow.svg", 400, 336, ["Nguyen", "Long Nhat"], 62, 70, 19, [
            ("Next.js", 0, 0, 1, frame), ("Django", 1, .06, .74, app),
            ("Redis", 2, .1, .27, store), ("PostgreSQL", 2, .285, .57, store),
            ("Celery", 3, .4, .95, job), ("Claude", 4, .47, .86, model)], 192, 25, 20, 12)
    data = fetch()
    for theme in THEMES:
        for wide in (True, False):
            if "--activity" not in sys.argv:
                stack(theme, wide)
            activity(theme, wide, *data)


if __name__ == "__main__":
    main()
