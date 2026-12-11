"""Refresh the static site's offline snapshot from public GitHub releases."""

import json
from pathlib import Path
import re

SNAPSHOT = Path(__file__).with_name("previews.json")
REPOS = {
    "browser": "Broiler.Browser",
    "writer": "Broiler.Writer",
    "cells": "Broiler.Cells",
    "plate": "Broiler.Plate",
    "launcher": "Broiler",
}


def select(product, releases, web=False):
    """Native and web builds may ship together or under separate tags."""
    pattern = product + (r"(?:-web)?" if web else "") + r"-v(\d+\.\d+\.\d+(?:-preview\.\d+)?)"
    candidates = []
    for release in releases:
        if release["draft"] or not release.get("published_at"):
            continue
        if not re.fullmatch(pattern, release["tag_name"]):
            continue
        names = [a["name"] for a in release["assets"]]
        if web:
            eligible = any(n.endswith(".web-artifact.json") for n in names)
        else:
            eligible = any(re.search(r"-(win|linux)-[^/]+\.zip$|\.apk$", n) for n in names)
        if eligible:
            candidates.append(release)
    if not candidates:
        return None
    latest = max(candidates, key=lambda r: (r["published_at"], r["id"]))
    return {"tag": latest["tag_name"], "date": latest["published_at"][:10]}


def link(key, snapshot, language):
    repo = REPOS[key.removesuffix("-web")]
    if snapshot[key] is None:
        return "Noch keine Veröffentlichung" if language == "de" else "No published release"
    tag = snapshot[key]["tag"]
    version = tag.split("-v", 1)[1]
    return (f'<a href="https://github.com/Broiler-Platform/{repo}/releases/tag/{tag}">'
            f'{version}</a> <span class="small">({snapshot[key]["date"]})</span>')


def refresh():
    from web_products import releases

    snapshot = {}
    for product, repo in REPOS.items():
        history = releases("Broiler-Platform/" + repo)
        if product != "launcher":
            snapshot[product] = select(product, history)
        if product != "browser":
            snapshot[product + "-web"] = select(product, history, web=True)
    SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    refresh()
