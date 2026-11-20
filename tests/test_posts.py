import unittest

from support import build, build_fails, page


class Posts(unittest.TestCase):
    def setUp(self):
        self.s = build("full")
        self.d = page(self.s, "/writing/self-hosting-my-way-out-of-discord/")

    def test_meta_line(self):
        m = self.d.find("p", class_="meta")
        self.assertEqual(m.find("time").attrs["datetime"], "2026-06-16")
        self.assertEqual(m.find("time").text(), "June 16, 2026")
        self.assertEqual([a.attrs["href"] for a in m.find_all("a")], ["/tag/projects/"])
        self.assertEqual(m.text(), "June 16, 2026 · Projects")

    def test_title_and_feature_image(self):
        self.assertEqual(self.d.find("h1").text(), "Leaving Discord")
        img = self.d.find("img", src="/content/images/2026/06/discord.png")
        self.assertEqual(img.attrs["alt"], "A chat window")

    def test_tag_list(self):
        sec = next(s for s in self.d.find_all("section") if s.find("h2") and s.find("h2").text() == "Tags")
        self.assertEqual([a.attrs["href"] for a in sec.find_all("a")], ["/tag/projects/", "/tag/personal/"])
        self.assertEqual(sec.attrs["aria-labelledby"], sec.find("h2").attrs["id"])

    def test_untagged_post(self):
        d = page(self.s, "/writing/no-tags/")
        m = d.find("p", class_="meta")
        self.assertEqual(m.find_all("a"), [])
        self.assertEqual(m.text(), "January 10, 2026")
        self.assertFalse([h for h in d.find_all("h2") if h.text() == "Tags"])
        self.assertIsNone(d.find("main").find("img"))

    def test_code_highlighting(self):
        pre = self.d.find("pre", class_="chroma")
        self.assertIsNotNone(pre)
        self.assertEqual(pre.attrs.get("tabindex"), "0")
        self.assertTrue(pre.find("span", class_="nt") or pre.find("span", class_="l"))

    def test_markdown_image(self):
        img = page(self.s, "/about/").find("main").find("img")
        self.assertEqual(img.attrs["alt"], "Ein asleep on the couch")
        self.assertEqual(img.attrs["loading"], "lazy")
        self.assertEqual(img.attrs["decoding"], "async")

    def test_about_page(self):
        d = page(self.s, "/about/")
        self.assertEqual(d.find("h1").text(), "About")
        self.assertIsNone(d.find("p", class_="meta"))

    def test_writing_index(self):
        d = page(self.s, "/writing/")
        self.assertEqual(d.find("h1").text(), "Writing")
        items = d.find("ol").find_all("li")
        self.assertEqual(len(items), 7)
        self.assertEqual(items[0].find("a").text(), "Leaving Discord")
        self.assertEqual(items[-1].find("a").text(), "Older three")
        self.assertEqual(items[0].find("time").text(), "June 16, 2026")
        self.assertEqual(items[0].find("span", class_="track-sub").text(), "June 16, 2026 · Projects, Personal")
        for li in items:
            self.assertEqual(len(li.find_all("a")), 1)  # tags are text, not links
        untagged = next(li for li in items if li.find("a").text() == "No tags here")
        self.assertEqual(untagged.find("span", class_="track-sub").text(), "January 10, 2026")

    def test_tag_page(self):
        d = page(self.s, "/tag/personal/")
        self.assertEqual(d.find("h1").text(), "Posts tagged Personal")
        self.assertEqual([a.text() for a in d.find("ol").find_all("a")], ["Leaving Discord", "Ein made me do it"])
        self.assertEqual(d.find("ol").find("span", class_="track-sub").text(), "June 16, 2026")

    def test_tables_scroll_inside_a_labelled_region(self):
        wrap = page(self.s, "/writing/older-3/").find("div", class_="table-wrap")
        self.assertIsNotNone(wrap)
        self.assertEqual((wrap.attrs.get("tabindex"), wrap.attrs.get("role"), wrap.attrs.get("aria-label")),
                         ("0", "region", "Table"))
        table = wrap.find("table")
        self.assertEqual([th.text() for th in table.find("thead").find_all("th")],
                         ["Host", "Role", "CPU", "Memory", "Disk", "Notes"])
        self.assertEqual(table.find("thead").find_all("th")[2].attrs.get("style"), "text-align: right")
        self.assertEqual(len(table.find("tbody").find_all("tr")), 2)

    def test_image_without_alt_fails(self):
        out = build_fails("bad-image-alt")
        self.assertIn("image_alt", out)
        self.assertIn("missing-alt.md", out)

    def test_whitespace_alt_fails(self):
        self.assertIn("space-alt.md", build_fails("bad-alt-space"))

    def test_remote_images_fail(self):
        # Third-party images would make readers' browsers call another site.
        self.assertIn("hotlink.md", build_fails("bad-remote-image"))
        self.assertIn("remote-feature.md", build_fails("bad-remote-feature"))

    def test_image_name_with_space_is_processed(self):
        # The admin writes a file named "My photo.png" as My%20photo.png.
        img = page(build("space-name"), "/writing/spaced/").find("div", class_="prose").find("img")
        self.assertIn("srcset", img.attrs)
        self.assertTrue(img.attrs["src"].endswith(".webp"), img.attrs["src"])

    def test_missing_bundle_image_fails(self):
        out = build_fails("bad-missing-image")
        self.assertIn("gone/index.md", out)
        self.assertIn("missing.png", out)

    def test_markdown_image_without_alt_fails(self):
        self.assertIn("no-alt.md", build_fails("bad-md-alt"))


if __name__ == "__main__":
    unittest.main()
