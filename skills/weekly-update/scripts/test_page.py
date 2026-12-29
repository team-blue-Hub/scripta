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
        self.c["videos"][1].update(since="2027-01-01", changed_since="2027-01-08")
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

    def test_year_in_the_note_matches_the_figure(self):
        # The first normal run: 8 January measures from 28 December, the figure is 2027's.
        self.assertIn("With those, 2027 stands at €150", self.view(page.build(self.c), "week-2027-01"))
        self.c["weeks"][1]["arr"][-1]["name"] = "Year to date"
        with self.assertRaises(SystemExit):
            page.build(self.c)

    def test_trend_with_a_missing_figure_or_only_zeros(self):
        v = page.trend([["21 Dec", 1.2], ["28 Dec", None]])
        self.assertEqual(v.count("<rect"), 1)
        self.assertIn(">not available</text>", v)
        self.assertIn("28 Dec: not available", v)
        self.assertIn(">0k</text>", page.trend([["21 Dec", 0], ["28 Dec", 0]]))
        self.assertNotIn("<rect", page.trend([["21 Dec", None]]))

    def test_archive_leaves_out_working_notes(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "2026-10-09-week-41.md").write_text("---\ntitle: x\n---\n# Week 41\nDelivery: published\n\n## From the dailies (the Friday run deletes this section)\n\n### 2026-10-09 · Daily\n- Delivery: working note (Someone, 00:01:02: \"quote\")\n\n## Later part\nStill published", encoding="utf-8")
            html = page.build(self.c, d)
        self.assertIn("published", html)
        self.assertIn("Still published", html)
        self.assertNotIn("working note", html)
        self.assertNotIn("00:01:02", html)

    def test_access_keys_never_reach_the_page(self):
        for bad in ("https://example.com/a?sk=abc", "https://example.com/a?x=1&sk=abc", "https://example.com/go?to=https%3A%2F%2Fexample.org%2Fa%3Fsk%3Dabc", "https://example.com/go/a%253Fsk%253Dabc"):
            self.assertNotIn("abc", page.markdown(f"See {bad} and [doc]({bad})"))
            for change in (lambda w: w.update(entry_url=bad), lambda w: w["shipped"][0].update(link=["x", bad]), lambda w: w.update(decisions=[["x", bad]]), lambda w: w.update(highlights=[f"See {bad}"])):
                c = copy.deepcopy(self.c)
                change(c["weeks"][1])
                with self.assertRaises(SystemExit) as e:
                    page.build(c)
                self.assertNotIn("abc", str(e.exception))
        self.assertIn('href="https://example.com/a?task=1"', page.markdown("[doc](https://example.com/a?task=1)"))

    def test_past_weeks_keep_a_clip_as_it_was(self):
        self.c["videos"][0].update(live_since="2027-01-08", changed="new text.", changed_since="2027-01-15")
        html = page.build(self.c)
        self.assertIn("On staging only", self.view(html, "week-2027-53"))
        self.assertNotIn("Live for customers", self.view(html, "week-2027-53"))
        self.assertIn("Live for customers", self.view(html, "week-2027-01"))
        self.assertNotIn("new text.", html)

    def test_silent_mistakes_stop_the_build(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            page.build(self.c, d)
        for change in (lambda c: c["weeks"].append(c["weeks"][0]), lambda c: c["videos"][0].update(where="prod"), lambda c: c["changelog"]["internal"][0].update(state="done")):
            c = copy.deepcopy(self.c)
            change(c)
            with self.assertRaises(SystemExit):
                page.build(c)

    def test_gap_with_cents_is_rounded(self):
        self.assertEqual(page.plan_line(1234.56, 1300.1, "€"), "€65.54 below plan (€1,300.1)")

    def test_illustration_cannot_run_or_load_anything(self):
        for bad in ("<svg><script>x</script></svg>", '<svg onload="x"></svg>', '<img src="x">', '<svg><a href="javascript:x"></a></svg>', '<div style="background:url(https://example.com/x)"></div>', "<svg><foreignObject></foreignObject></svg>", "<style>*{}</style>", "<img src=x onerror=alert(1) ", "<!--><img src=x onerror=alert(1)>-->", '<img src=x onerror=alert(1) a=">', "<svg><title><img/></title></svg>", '<svg onLoad="x"></svg>', '<svg xmlns:xlink="http://www.w3.org/1999/xlink"><g xlink:href="https://example.com/x"/></svg>', "<svg><![CDATA[<img src=x onerror=alert(1)>]]></svg>", "</drawing><drawing>", "<b>x", r'<div style="background:u\72l(https://example.com/p.gif)"/>', '<div style="background:image-set(&quot;https://example.com/p.gif&quot; 1x)"/>', "<p>a & b</p>", "<p>a&nbsp;b</p>"):
            with self.assertRaises(SystemExit):
                page.drawing(bad)
        ok = '<div class="ill"><svg viewBox="0 0 1 1"><path d="M0 0" fill="url(#g)"/></svg><b>x</b></div>'
        gradient = '<svg xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g"/></defs></svg><p>x</p>'
        for good in (ok, gradient, "<p>a &amp; b</p>", ""):
            self.assertEqual(page.drawing(good), good)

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
