import unittest

from support import build, page


class Home(unittest.TestCase):
    def setUp(self):
        self.d = page(build("full"), "/")

    def side(self, label):
        return next(s for s in self.d.find_all("section") if s.find("h2") and s.find("h2").text() == label)

    def test_name_and_intro(self):
        h1 = self.d.find("h1")
        self.assertEqual(h1.text(), "Dave Fatkin")
        self.assertIn("name", h1.attrs["class"].split())
        self.assertTrue(self.d.find("main").find("a", href="/projects/"))

    def test_side_a_track_numbers(self):
        items = self.side("Side A: building").find_all("li")
        self.assertEqual([i.find("a").text() for i in items], ["EinVault", "Fluxer"])
        self.assertEqual([i.attrs["value"] for i in items], ["1", "3"])
        self.assertEqual(items[0].find("span", class_="track-sub").text(), "A self-hosted care tracker for our dog.")

    def test_side_b_latest_five(self):
        items = self.side("Side B: writing").find_all("li")
        self.assertEqual([i.find("a").text() for i in items],
                         ["Leaving Discord", "Ein made me do it", "No tags here", "Older one", "Older two"])
        self.assertEqual([i.attrs["value"] for i in items], ["1", "2", "3", "4", "5"])
        t = items[0].find("time")
        self.assertEqual(t.text(), "June 2026")
        self.assertEqual(t.attrs["datetime"], "2026-06-16")

    def test_sections_labelled(self):
        for s in self.d.find_all("section"):
            self.assertEqual(s.attrs["aria-labelledby"], s.find("h2").attrs["id"])

    def test_index_links(self):
        self.assertEqual(self.side("Side A: building").find("a", href="/projects/").text(), "All projects")
        self.assertEqual(self.side("Side B: writing").find("a", href="/writing/").text(), "All writing")

    def test_lists_are_lists(self):
        ols = self.d.find_all("ol")
        self.assertEqual(len(ols), 2)
        for ol in ols:
            self.assertEqual(ol.attrs.get("role"), "list")
            self.assertIn("tracks", ol.attrs["class"].split())

    def test_empty_site(self):
        d = page(build("empty"), "/")
        self.assertEqual(d.find("h1").text(), "Dave Fatkin")
        self.assertEqual(d.find_all("h2"), [])
        self.assertEqual(d.find_all("ol"), [])


if __name__ == "__main__":
    unittest.main()
