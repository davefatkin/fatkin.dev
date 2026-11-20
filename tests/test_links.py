"""External links open in a new tab and say so to assistive tech; internal ones do not."""
import unittest

from support import build, page

HINT = "(opens in a new tab)"


def is_new_tab(a):
    return a.attrs.get("target") == "_blank" and "noopener" in (a.attrs.get("rel") or "").split()


class Links(unittest.TestCase):
    def setUp(self):
        self.s = build("full")

    def by_href(self, doc, href):
        return doc.find("a", href=href)

    def test_content_links(self):
        prose = page(self.s, "/writing/ein-made-me-do-it/").find("div", class_="prose")
        ext = self.by_href(prose, "https://example.org/")
        self.assertTrue(is_new_tab(ext))
        self.assertEqual(ext.find("span", class_="visually-hidden").text(), HINT)
        for href in ("https://fatkin.dev/about/", "mailto:fixture@example.org", "/writing/ein-made-me-do-it/notes.pdf"):
            a = self.by_href(prose, href)
            self.assertIsNotNone(a, href)
            self.assertNotIn("target", a.attrs, href)
            self.assertNotIn(HINT, a.text(), href)

    def test_project_buttons(self):
        for a in page(self.s, "/projects/einvault/").find("ul", class_="buttons").find_all("a"):
            self.assertTrue(is_new_tab(a), a.attrs["href"])
            self.assertTrue(a.text().endswith(HINT), a.text())

    def test_footer_icons(self):
        for a in page(self.s, "/").find("footer").find_all("a"):
            self.assertTrue(is_new_tab(a), a.attrs["href"])
            self.assertIn("me", a.attrs["rel"].split())
            self.assertTrue(a.attrs["aria-label"].endswith(f" {HINT}"), a.attrs["aria-label"])

    def test_resume_links(self):
        d = page(self.s, "/resume/")
        self.assertTrue(is_new_tab(self.by_href(d, "https://github.com/fixture")))
        self.assertTrue(is_new_tab(self.by_href(d, "https://acme.example.org")))
        self.assertNotIn("target", self.by_href(d, "mailto:fixture@example.org").attrs)
        for a in d.find("div", class_="downloads").find_all("a"):
            self.assertNotIn("target", a.attrs)

    def test_internal_navigation_untouched(self):
        for a in page(self.s, "/").find("header").find_all("a"):
            self.assertNotIn("target", a.attrs)


if __name__ == "__main__":
    unittest.main()
