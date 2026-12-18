import unittest

from support import build, build_fails, page


class Projects(unittest.TestCase):
    def setUp(self):
        self.s = build("full")

    def test_track_line(self):
        for slug, n in [("einvault", 1), ("homelab", 2), ("fluxer", 3)]:
            self.assertEqual(page(self.s, f"/projects/{slug}/").find("p", class_="track").text(), f"Side A, track {n}")

    def test_title_and_paper_surface(self):
        d = page(self.s, "/projects/einvault/")
        self.assertEqual(d.find("h1").text(), "EinVault")
        self.assertIn("surface-paper", d.find("body").attrs["class"].split())

    def test_lede_and_facts(self):
        d = page(self.s, "/projects/einvault/")
        self.assertEqual(d.find("p", class_="lede").text(), "A self-hosted care tracker for our dog.")
        dl = d.find("dl", class_="facts")
        self.assertEqual([x.text() for x in dl.find_all("dt")], ["Role", "When", "Built with"])
        self.assertEqual([x.text() for x in dl.find_all("dd")],
                         ["Solo: design to deploy", "2025 to now", "SvelteKit, SQLite, Docker"])

    def test_buttons(self):
        a = page(self.s, "/projects/einvault/").find("ul", class_="buttons").find_all("a")
        self.assertEqual([x.text() for x in a], ["View on GitHub (opens in a new tab)", "Try the demo (opens in a new tab)"])
        self.assertEqual([x.attrs["href"] for x in a], ["https://github.com/davefatkin/einvault", "https://demo.example.org/"])
        self.assertIn("button-primary", a[0].attrs["class"].split())
        self.assertIn("button-secondary", a[1].attrs["class"].split())
        self.assertEqual([x.find("svg").attrs["data-icon"] for x in a], ["github", "external"])

    def test_unknown_kind_gets_external_icon(self):
        a = page(self.s, "/projects/fluxer/").find("ul", class_="buttons").find("a")
        self.assertEqual(a.find("svg").attrs["data-icon"], "external")

    def test_project_without_links_or_facts(self):
        d = page(self.s, "/projects/homelab/")
        self.assertIsNone(d.find("ul", class_="buttons"))
        self.assertIsNone(d.find("dl", class_="facts"))
        self.assertEqual(d.find("p", class_="lede").text(), "Services and hosts at home.")

    def test_cover_image(self):
        d = page(self.s, "/projects/einvault/")
        img = d.find("article").find("img", class_="feature")
        self.assertEqual(img.attrs["alt"], "The EinVault login page")
        # 1000x600 source: the widest 3:2 crop is 900, which joins the steps below it.
        widths = [int(part.split()[1][:-1]) for part in img.attrs["srcset"].split(",")]
        self.assertEqual(widths, [480, 720, 900])
        self.assertEqual((img.attrs["width"], img.attrs["height"]), ("900", "600"))
        main = d.find("main")
        order = [n for n in main.iter() if n.tag == "img" or (n.tag == "ul" and "buttons" in n.attrs.get("class", ""))
                 or (n.tag == "div" and "project-body" in n.attrs.get("class", ""))]
        self.assertEqual([n.tag for n in order], ["ul", "img", "div"])

    def test_no_cover_without_image(self):
        self.assertIsNone(page(self.s, "/projects/homelab/").find("img", class_="feature"))

    def test_body_rendered(self):
        d = page(self.s, "/projects/einvault/")
        self.assertEqual(d.find("main").find("h2").text(), "The problem")

    def test_list_pages_name_their_side(self):
        for url, side in (("/projects/", "Side A"), ("/writing/", "Side B")):
            d = page(self.s, url)
            label = d.find("p", class_="track")
            self.assertEqual(label.text(), side, url)
            main = d.find("main")
            order = [n.tag for n in main.iter() if n.tag in ("p", "h1") and (n.tag == "h1" or "track" in n.attrs.get("class", ""))]
            self.assertEqual(order[:2], ["p", "h1"], url)

    def test_index(self):
        d = page(self.s, "/projects/")
        self.assertEqual(d.find("h1").text(), "Projects")
        self.assertIn("surface-paper", d.find("body").attrs["class"].split())
        items = d.find("ol").find_all("li")
        self.assertEqual([i.find("a").text() for i in items], ["EinVault", "Homelab platform", "Fluxer"])
        self.assertEqual([i.attrs["value"] for i in items], ["1", "2", "3"])
        self.assertEqual(items[1].find("span", class_="track-sub").text(), "Services and hosts at home.")

    def test_projects_intro(self):
        d = page(self.s, "/projects/")
        intro = d.find("div", class_="intro")
        self.assertEqual(intro.find("del").text(), "strike")
        main = d.find("main")
        kids = [c for c in main.find("div", class_="listing").children if not isinstance(c, str)]
        self.assertEqual([c.tag for c in kids[:4]], ["p", "h1", "div", "ol"])

    def test_writing_without_intro_has_no_empty_div(self):
        self.assertIsNone(page(self.s, "/writing/").find("div", class_="intro"))

    def test_project_image_without_alt_fails(self):
        self.assertIn("image_alt", build_fails("bad-project-alt"))


if __name__ == "__main__":
    unittest.main()
