#!/usr/bin/env python3
"""Rewrite the GitHub activity section of README.md as plain text.

Reads public repositories from the GitHub API, using GITHUB_TOKEN when it is set.
"""
import json
import os
import re
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

README = Path(__file__).parent.parent / "README.md"
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "nguyenlongnhat238")

# Repositories shown under "Latest projects", in this order.
PROJECTS = ["keel", "flask-sample-project", "django-sample-project", "dockerize-everything"]
# GitHub counts keel's Markdown/JSON templates as "Go Template"; they are not code.
SKIP_LANGUAGES = {"Go Template", "Blade"}
ROWS, BAR = 5, 20


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    totals, projects = Counter(), {}
    for repo in get(f"/users/{USER}/repos?per_page=100&sort=pushed"):
        if repo["fork"] or repo["private"] or repo["name"] == USER or not repo["language"]:
            continue
        totals.update(get(f"/repos/{USER}/{repo['name']}/languages"))
        pushed = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
        projects[repo["name"]] = (f"**[{repo['name']}]({repo['html_url']})** "
                                  f"({repo['language']}, {pushed:%b %Y})")
    for language in SKIP_LANGUAGES:
        totals.pop(language, None)
    whole = sum(totals.values())
    if not whole:
        raise SystemExit("GitHub returned no language data; README left unchanged")

    top = [(name, size / whole) for name, size in totals.most_common(ROWS)]
    pad = max(len(name) for name, _ in top)
    lines = []
    for name, share in top:
        filled = max(round(share * BAR), 1)
        lines.append(f"{name:<{pad}}  {'█' * filled}{'░' * (BAR - filled)}  {share:>3.0%}")
    listed = [projects[name] for name in PROJECTS if name in projects]
    section = "```text\n" + "\n".join(lines) + "\n```\n"
    if listed:
        section += f"\nLatest projects: {', '.join(listed)}\n"

    text, count = re.subn(r"(<!-- activity:start -->\n).*?(<!-- activity:end -->)",
                          lambda m: m[1] + section + m[2], README.read_text(), flags=re.S)
    if count != 1:
        raise SystemExit("Activity markers not found in README.md")
    README.write_text(text)


if __name__ == "__main__":
    main()
