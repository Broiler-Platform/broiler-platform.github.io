"""Keep public downloads, web releases and translated pages in sync."""

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import previews


def release(tag, day, *assets, draft=False):
    return {
        "id": day, "tag_name": tag, "published_at": f"2026-12-{day:02}T00:00:00Z",
        "draft": draft, "assets": [{"name": name} for name in assets],
    }


class PreviewTests(unittest.TestCase):
    def test_select_by_publication_time_and_platform(self):
        history = [
            release("writer-v0.1.0-preview.11", 4, "app-arm64.apk", draft=True),
            release("writer-v0.1.0-preview.9", 1, "app-arm64.apk"),
            release("writer-web-v0.1.0-preview.2", 3, "app.web-artifact.json"),
            release("writer-v0.1.0-preview.10", 2, "app-win-x64-self-contained.zip",
                    "app.web-artifact.json"),
            release("unrelated-v0.1.0-preview.12", 5, "app-arm64.apk"),
            release("writer-v0.1.0-preview.13", 6, "source.zip"),
        ]
        self.assertEqual(previews.select("writer", history),
                         {"tag": "writer-v0.1.0-preview.10", "date": "2026-12-02"})
        self.assertEqual(previews.select("writer", history, web=True)["tag"],
                         "writer-web-v0.1.0-preview.2")

    def test_combined_release_can_supply_both(self):
        item = release("cells-v0.1.0-preview.4", 1, "app-linux-x64.zip", "app.web-artifact.json")
        self.assertEqual(previews.select("cells", [item])["tag"], item["tag_name"])
        self.assertEqual(previews.select("cells", [item], web=True)["tag"], item["tag_name"])

    def test_missing_release_is_explicit_in_both_languages(self):
        snapshot = {"writer-web": previews.select("writer", [], web=True)}
        self.assertEqual(previews.link("writer-web", snapshot, "en"), "No published release")
        self.assertEqual(previews.link("writer-web", snapshot, "de"), "Noch keine Veröffentlichung")

    def test_snapshot_matches_every_download_surface(self):
        snapshot = json.loads(previews.SNAPSHOT.read_text(encoding="utf-8"))
        shell = build.SHELL.read_text(encoding="utf-8")
        for lang in ("en", "de"):
            prefix = "" if lang == "en" else "de/"
            for page in ("applications", "status", "applications/browser", "applications/writer",
                         "applications/cells", "applications/plate"):
                path = prefix + page + ".html"
                meta, body = build.read_source(build.PAGES / path)
                html = build.render(shell, dict(meta, path=path, lang=lang), body)
                for key, row in snapshot.items():
                    if "/" in page and key.removesuffix("-web") != page.split("/")[1]:
                        continue
                    with self.subTest(path=path, key=key):
                        if row is None:
                            self.assertIn(previews.link(key, snapshot, lang), html)
                            continue
                        self.assertIn("/releases/tag/" + row["tag"] + '"', html)
                        self.assertIn(">" + row["tag"].split("-v")[1] + "</a>", html)
                        self.assertIn(row["date"], html)
