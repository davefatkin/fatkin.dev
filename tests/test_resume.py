import unittest

from support import build, build_fails, page


class Resume(unittest.TestCase):
    def setUp(self):
        self.s = build("full")
        self.d = page(self.s, "/resume/")

    def test_heading(self):
        self.assertEqual(self.d.find("h1").text(), "Dave Fatkin")
        self.assertIn("surface-paper", self.d.find("body").attrs["class"].split())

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

    def test_cv_alias(self):
        self.assertIn("url=https://fatkin.dev/resume/", (self.s / "cv/index.html").read_text())

    def test_nav_current(self):
        a = self.d.find("ul", class_="nav-wide").find("a", **{"aria-current": "page"})
        self.assertEqual(a.text(), "Resume")

    def test_resume_json_not_published(self):
        self.assertEqual(list(self.s.rglob("*.json")), [])

    def test_no_phone_anywhere(self):
        for f in self.s.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"555 0100", f.read_bytes(), f)

    def test_text_downloads_clean(self):
        md = (self.s / "resume/dave-fatkin-resume.md").read_text()
        txt = (self.s / "resume/dave-fatkin-resume.txt").read_text()
        self.assertTrue(md.startswith("# Dave Fatkin\n"), md)
        self.assertIn("Updated January 2027", md)
        self.assertIn("https://fatkin.dev/resume/", md)
        self.assertTrue(txt.startswith("Dave Fatkin\n"), txt)
        self.assertIn("https://fatkin.dev/resume/", txt)
        self.assertNotRegex(txt, r"[#<>*_`]")
        self.assertTrue(all(len(line) <= 80 for line in txt.splitlines()))

    def test_missing_pdf_fails(self):
        self.assertIn("dave-fatkin-resume.pdf", build_fails("bad-resume-pdf"))


if __name__ == "__main__":
    unittest.main()
