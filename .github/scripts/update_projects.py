#!/usr/bin/env python3
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

import yaml

USER = os.environ.get("GH_USER", "darkterminal")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{USER}/{USER}.github.io")
OUTPUT = os.environ.get("OUTPUT_PATH", "_data/projects.yml")
LIMIT = int(os.environ.get("PROJECT_LIMIT", "10"))


def api_get(url):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "darkterminal-profile-updater")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_repos():
    repos = []
    page = 1
    while len(repos) < 100:
        url = f"https://api.github.com/users/{USER}/repos?sort=updated&per_page=100&page={page}&type=owner"
        batch = api_get(url)
        if not batch:
            break
        for r in batch:
            if r.get("fork") or r.get("archived") or r.get("private"):
                continue
            if r.get("name") == f"{USER}.github.io":
                continue
            repos.append(r)
        if len(batch) < 100:
            break
        page += 1
    repos.sort(key=lambda r: r.get("updated_at") or "", reverse=True)
    return repos[:LIMIT]


def display_name(name):
    return name.replace("-", " ").replace("_", " ").strip().title()


def clean_text(value, fallback=""):
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def build_entry(r):
    updated = (r.get("pushed_at") or r.get("updated_at") or "")[:10]
    desc = clean_text(r.get("description"), "Open-source project maintained by darkterminal.")
    homepage = clean_text(r.get("homepage"), "")
    topics = r.get("topics") or []
    if not isinstance(topics, list):
        topics = []
    topics = [str(t).strip() for t in topics if str(t).strip()][:6]
    return {
        "name": r.get("name", ""),
        "display": display_name(r.get("name", "Project")),
        "description": desc,
        "url": r.get("html_url", ""),
        "homepage": homepage,
        "language": clean_text(r.get("language"), "Mixed"),
        "stars": int(r.get("stargazers_count") or 0),
        "forks": int(r.get("forks_count") or 0),
        "updated": updated,
        "topics": topics,
        "activity": f"Last pushed on {updated}. {desc}" if updated else desc,
    }


def main():
    repos = pick_repos()
    data = [build_entry(r) for r in repos]
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=1000)
    print(f"Wrote {len(data)} projects to {OUTPUT}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
