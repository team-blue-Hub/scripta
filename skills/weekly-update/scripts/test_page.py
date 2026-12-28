"""Tests for page.py. Run: python3 -m unittest discover -s skills/weekly-update/scripts -p 'test_*.py'"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import page  # noqa: E402


class PageTest(unittest.TestCase):
    def setUp(self):
        self.c = json.loads((HERE / "example-page.json").read_text(encoding="utf-8"))

    def view(self, html, i):
        return html.split(f'<main id="{i}"', 1)[1].split("</main>", 1)[0]

    def test_newest_week_comes_first_across_new_year(self):
        html = page.build(self.c)
        # Week 53 (1 January) is older than week 1 (8 January).
        self.assertLess(html.index('<main id="week-2027-01"'), html.index('<main id="week-2027-53"'))
        self.assertIn('<a href="#week-2027-01" aria-current=page>Latest update</a>', html)

    def test_missing_figure_is_not_zero(self):
        v = self.view(page.build(self.c), "week-2027-01")
        self.assertIn("<span>Hubert sign-ups</span><b>not available</b>", v)

    def test_gap_against_plan_is_absolute(self):
        self.assertEqual(page.plan_line(100, 120, "€"), "€20 below plan (€120)")
        self.assertEqual(page.plan_line(1500, 1400), "100 above plan (1,400)")
        self.assertEqual(page.plan_line(10, 10), "On plan (10)")

    def test_live_and_staging_clips_are_apart(self):
        html = page.build(self.c)
        new, old = self.view(html, "week-2027-01"), self.view(html, "week-2027-53")
        live, staging = new.split('class="pan staging"')
        self.assertIn("Example live clip", live)
        self.assertIn("Same clip since week 53", live)
        self.assertIn("Example staging clip", staging)
        self.assertIn("New this week", staging)
        self.assertNotIn("Example staging clip", old)

    def test_new_clip_replaces_the_old_one_from_its_week_on(self):
        old = self.c["videos"][0]
        self.c["videos"].append({**old, "file": "newer", "title": "Newer clip", "since": "2027-01-08", "replaces": old["file"], "recorded": "9 January"})
        html = page.build(self.c)
        new, before = self.view(html, "week-2027-01"), self.view(html, "week-2027-53")
        self.assertIn("Newer clip", new)
        self.assertIn("New, recorded 9 January", new)
        self.assertNotIn(old["title"], new)
        self.assertIn(old["title"], before)
        self.assertNotIn("Newer clip", before)

    def test_change_shows_only_after_the_clip_week(self):
        self.c["videos"][1]["since"] = "2027-01-01"
        html = page.build(self.c)
        self.assertIn("Changed on staging since this clip", self.view(html, "week-2027-01"))
        self.assertNotIn("Changed on staging since this clip", self.view(html, "week-2027-53"))

    def test_text_is_escaped_and_bad_links_stop_the_build(self):
        c = copy.deepcopy(self.c)
        c["weeks"][1]["highlights"] = ["<script>x</script>"]
        self.assertNotIn("<script>x", page.build(c))
        c["weeks"][1]["entry_url"] = "javascript:alert(1)"
        with self.assertRaises(SystemExit):
            page.build(c)

    def test_archive_keeps_years_apart_and_drops_keyed_links(self):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("2025-12-12-week-50.md", "- Old [doc](https://example.com/a?sk=abc)"), ("2026-12-11-week-50.md", "Delivery: one / two"), ("2027-01-08-week-01.md", "Has a page")):
                (Path(d) / name).write_text("---\ntitle: x\n---\n" + text, encoding="utf-8")
            html = page.build(self.c, d)
        self.assertIn('id="week-2025-50"', html)
        self.assertIn('id="week-2026-50"', html)
        self.assertNotIn("sk=abc", html)
        self.assertNotIn("Has a page", html)

    def test_changelog_sections_have_buttons_with_counts(self):
        v = self.view(page.build(self.c), "changelog")
        for key, *_ in page.STATES:
            self.assertIn(f'href="#changelog-{key}"', v)
            self.assertIn(f'<section id="changelog-{key}">', v)
        self.assertIn("Live<b>1</b>", v)

    def test_missing_media_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("media/live-clip.mp4", page.missing_media(page.build(self.c), Path(d)))


if __name__ == "__main__":
    unittest.main()
