import unittest

from support import build, build_fails, page


MD_START = """# Fixture Person

Engineering manager

Springfield, IL · [fixture@example.org](mailto:fixture@example.org) · [example.org](https://example.org) · [github.com/fixture](https://github.com/fixture)

## Summary

Builds teams and tools.

## Experience

### [Acme](https://acme.example.org)

Remote

**Engineering manager**, January 2024 to November 2026

Lead.

- Did a thing.

**Developer**, February 2019 to December 2023

- Earlier thing.
"""


class Resume(unittest.TestCase):
    def setUp(self):
        self.s = build("full")
        self.d = page(self.s, "/resume/")


    def test_email_skips_cloudflare_obfuscation(self):
        # Cloudflare would rewrite the address to "[email protected]" and swap it
        # back with a script after load, so the email visibly flashes.
        html = (self.s / "resume/index.html").read_text()
        self.assertIn('<!--email_off--><a href="mailto:fixture@example.org">fixture@example.org</a><!--/email_off-->', html)
    def item(self, heading):
        return next(a for a in self.d.find("main").find_all("article", class_="resume-item")
                    if a.find("h3").text().removesuffix(" (opens in a new tab)") == heading)

    def lines(self, article):
        return [(p.find("span", class_="item-sub").text() if p.find("span", class_="item-sub") else "",
                 p.find("span", class_="item-date").text() if p.find("span", class_="item-date") else "")
                for p in article.find_all("p", class_="item-line")]

    def test_heading_and_contact(self):
        self.assertEqual(self.d.find("h1").text(), "Fixture Person")
        self.assertIn("surface-paper", self.d.find("body").attrs["class"].split())
        who = self.d.find("p", class_="who")
        self.assertEqual(who.text(),
                         "Engineering manager · Springfield, IL · fixture@example.org · example.org (opens in a new tab) · "
                         "github.com/fixture (opens in a new tab)")
        self.assertEqual(who.find("a", href="mailto:fixture@example.org").text(), "fixture@example.org")
        self.assertEqual(who.find("a", href="https://github.com/fixture").text(), "github.com/fixture (opens in a new tab)")

    def test_section_order_and_titles(self):
        titles = [s.find("h2").text() for s in self.d.find("main").find_all("section")]
        self.assertEqual(titles, ["Summary", "Experience", "Projects", "Skills", "Tooling", "Education", "Languages", "Awards"])
        summary = self.d.find("main").find("section")
        self.assertEqual(summary.find("p").text(), "Builds teams and tools.")

    def test_hidden_things_skipped(self):
        text = self.d.find("main").text()
        self.assertNotIn("Secret Corp", text)
        self.assertNotIn("French", text)

    def test_experience_item(self):
        acme = self.item("Acme")
        self.assertEqual(acme.find("h3").find("a").attrs["href"], "https://acme.example.org")
        self.assertEqual(acme.find("span", class_="item-location").text(), "Remote")
        self.assertEqual(self.lines(acme), [("Engineering manager", "January 2024 to November 2026"),
                                            ("Developer", "February 2019 to December 2023")])
        self.assertEqual([li.text() for li in acme.find_all("li")], ["Did a thing.", "Earlier thing."])

    def test_period_text_fallback(self):
        self.assertEqual(self.lines(self.item("Beta")), [("Web programmer", "May 2013 to May 2014")])
        main = (self.s / "resume/index.html").read_text().split("<main", 1)[1]
        self.assertNotRegex(main, "[\u2013\u2014]")

    def test_clean_html(self):
        html = (self.s / "resume/index.html").read_text()
        self.assertNotIn("data-resume", html)
        self.assertNotIn("<p></p>", html)
        self.assertIn("<li>Did a thing.</li>", html)

    def test_education_without_dates(self):
        lake = self.item("Lake College")
        self.assertEqual(self.lines(lake), [("Associate of Arts", "")])
        self.assertIsNone(lake.find("span", class_="item-date"))
        self.assertIn("Member, honor society", lake.text())

    def test_skills_keywords(self):
        self.assertEqual(self.item("Languages").find("p", class_="keywords").text(), "Go, Python")

    def test_unknown_section_uses_generic_fields(self):
        award = self.item("Best fixture")
        self.assertEqual(self.lines(award), [("Test Society", "")])
        self.assertIn("For testing.", award.text())

    def test_custom_section_in_layout(self):
        editors = self.item("Editors")
        self.assertEqual(self.lines(editors), [("Daily", "")])
        self.assertEqual(editors.find("p", class_="keywords").text(), "Neovim")
        self.assertIn("\n## Tooling\n\n### Editors\n\n**Daily**\n\nNeovim\n",
                      (self.s / "resume/dave-fatkin-resume.md").read_text())

    def test_languages_and_drafts(self):
        self.assertEqual(self.lines(self.item("Spanish")), [("Conversational", "")])
        for h3 in self.d.find("main").find_all("h3"):
            self.assertTrue(h3.text(), "empty heading")
        self.assertNotIn("Draft", self.d.find("main").text())
        self.assertNotIn("### \n", (self.s / "resume/dave-fatkin-resume.md").read_text())

    def test_date_text_fallback_has_no_dashes(self):
        self.assertEqual(self.lines(self.item("Runner up")), [("", "2019 to 2021")])
        for f in ("index.html", "dave-fatkin-resume.md", "dave-fatkin-resume.txt"):
            self.assertNotRegex((self.s / "resume" / f).read_text(), "[\u2013\u2014]", f)

    def test_nested_lists_stay_well_formed(self):
        html = (self.s / "resume/index.html").read_text()
        self.assertIn("<li>Second<ul><li>Nested child</li></ul></li>", html)
        self.assertNotRegex(html, r"<li>[^<]*</p>")

    def test_item_line_has_a_space_between_title_and_dates(self):
        p = self.item("Acme").find("p", class_="item-line")
        self.assertEqual(p.text(), "Engineering manager January 2024 to November 2026")

    def test_inline_formatting_in_text_download(self):
        txt = self.text()
        self.assertIn("  Front end work for big clients, mostly retail.", txt)
        self.assertNotRegex(txt, r" [,.;:]")

    def test_missing_json_fails(self):
        self.assertIn("resume.json is missing", build_fails("bad-resume-json"))

    def test_download_row(self):
        g = self.d.find("div", role="group")
        self.assertEqual(g.attrs["aria-label"], "Download resume")
        self.assertIn("downloads", g.attrs["class"].split())
        got = [(a.attrs["href"], a.attrs["download"], a.text()) for a in g.find_all("a")]
        self.assertEqual(got, [("/resume/dave-fatkin-resume.pdf", "dave-fatkin-resume.pdf", "PDF"),
                               ("/resume/dave-fatkin-resume.md", "dave-fatkin-resume.md", "Markdown"),
                               ("/resume/dave-fatkin-resume.txt", "dave-fatkin-resume.txt", "Text")])
        self.assertEqual([a.find("svg").attrs["data-icon"] for a in g.find_all("a")], ["file-pdf", "markdown", "file-text"])
        for href, *_ in got:
            self.assertTrue((self.s / href.lstrip("/")).is_file(), href)

    def test_updated(self):
        p = self.d.find("p", class_="updated")
        self.assertEqual(p.text(), "Updated January 2027")
        self.assertEqual(p.find("time").attrs["datetime"], "2027-01-15")

    def test_no_cv_redirect(self):
        self.assertFalse((self.s / "cv").exists())

    def test_nav_current(self):
        a = self.d.find("ul", class_="nav-wide").find("a", **{"aria-current": "page"})
        self.assertEqual(a.text(), "Resume")

    def test_resume_json_not_published(self):
        self.assertEqual(list(self.s.rglob("*.json")), [])

    def test_no_phone_anywhere(self):
        for f in self.s.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"555 0100", f.read_bytes(), f)

    def test_markdown_download(self):
        md = (self.s / "resume/dave-fatkin-resume.md").read_text()
        self.assertTrue(md.startswith(MD_START), md[:900])
        self.assertIn("\n## Awards\n\n### Best fixture\n\n**Test Society**\n\nFor testing.\n", md)
        self.assertIn("\n### Languages\n\nGo, Python\n", md)
        self.assertIn("\n### Beta\n\nShelbyville\n\n**Web programmer**, May 2013 to May 2014\n\n"
                      "Front end work for **big** clients, mostly *retail*.\n", md)
        self.assertTrue(md.rstrip("\n").endswith("Updated January 2027 · https://fatkin.dev/resume/"), md[-200:])
        for bad in ("<", "data-resume", "555 0100", "Secret Corp", "French", "\u2013", "\u2014", "\n\n\n"):
            self.assertNotIn(bad, md, bad)

    def text(self):
        return (self.s / "resume/dave-fatkin-resume.txt").read_text()

    def test_text_download_layout(self):
        lines = self.text().splitlines()
        self.assertEqual(lines[:12], ["Fixture Person", "Engineering manager", "Springfield, IL", "fixture@example.org",
                                      "https://example.org", "https://github.com/fixture", "", "Summary", "",
                                      "  Builds teams and tools.", "", "Experience"])
        block = self.text().split("\nExperience\n\n", 1)[1].split("\n\nBeta\n", 1)[0]
        self.assertEqual(block.splitlines(), [
            "Acme", "https://acme.example.org", "Remote", "Engineering manager, January 2024 to November 2026",
            "  Lead.", "", "  - Did a thing.", "Developer, February 2019 to December 2023", "  - Earlier thing."])
        self.assertTrue(self.text().rstrip("\n").endswith("Updated January 2027, https://fatkin.dev/resume/"))

    def test_text_wraps_at_80(self):
        lines = self.text().splitlines()
        self.assertTrue(all(len(line) <= 80 for line in lines), [l for l in lines if len(l) > 80])
        start = next(i for i, l in enumerate(lines) if l.startswith("  A small self-hosted"))
        desc = []
        for line in lines[start:]:
            if not line.startswith("  "):
                break
            desc.append(line)
        self.assertGreaterEqual(len(desc), 3)
        self.assertEqual(" ".join(l.strip() for l in desc),
                         "A small self-hosted tool that tracks things for people who like tracking things, built "
                         "with a handful of boring and dependable parts so that it keeps running for years without "
                         "anyone needing to look after it.")

    def test_text_has_no_dashes_or_markup(self):
        txt = self.text()
        self.assertNotRegex(txt, r"[#<>*_`]")
        for bad in ("data-resume", "555 0100", "Secret Corp", "French", "\u2013", "\u2014", "\n\n\n"):
            self.assertNotIn(bad, txt, bad)

    def test_missing_pdf_fails(self):
        self.assertIn("dave-fatkin-resume.pdf", build_fails("bad-resume-pdf"))


if __name__ == "__main__":
    unittest.main()
