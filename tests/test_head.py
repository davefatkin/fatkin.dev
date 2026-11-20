import unittest

from support import build, html_pages, page


def meta(doc, key):
    n = doc.find("meta", property=key) or doc.find("meta", name=key)
    return n and n.attrs["content"]


class Head(unittest.TestCase):
    def setUp(self):
        self.s = build("full")

    def test_titles_unique(self):
        titles = [d.find("title").text() for _, d in html_pages(self.s)]
        self.assertEqual(len(titles), len(set(titles)), titles)
        self.assertEqual(page(self.s, "/").find("title").text(), "Dave Fatkin")
        self.assertEqual(page(self.s, "/about/").find("title").text(), "About · Dave Fatkin")
        self.assertEqual(page(self.s, "/tag/projects/").find("title").text(), "Posts tagged Projects · Dave Fatkin")

    def test_description(self):
        self.assertEqual(meta(page(self.s, "/writing/self-hosting-my-way-out-of-discord/"), "description"),
                         "How we moved a group chat off Discord.")
        for url, d in html_pages(self.s):
            self.assertTrue(meta(d, "description"), url)

    def test_description_falls_back_to_site(self):
        d = page(self.s, "/tag/personal/")
        self.assertTrue(meta(d, "description").startswith("Dave Fatkin is an engineer"))

    def test_canonical_and_lang(self):
        d = page(self.s, "/projects/einvault/")
        self.assertEqual(d.find("link", rel="canonical").attrs["href"], "https://fatkin.dev/projects/einvault/")
        self.assertEqual(d.find("html").attrs["lang"], "en-US")
        self.assertEqual(meta(d, "theme-color"), "#0E4D4F")

    def test_social(self):
        d = page(self.s, "/writing/self-hosting-my-way-out-of-discord/")
        self.assertEqual(meta(d, "og:image"), "https://fatkin.dev/content/images/2026/06/discord.png")
        self.assertEqual(meta(d, "og:image:alt"), "A chat window")
        self.assertEqual(meta(d, "og:type"), "article")
        self.assertEqual(meta(d, "og:title"), "Leaving Discord")
        self.assertEqual(meta(d, "og:url"), "https://fatkin.dev/writing/self-hosting-my-way-out-of-discord/")
        self.assertTrue(meta(d, "article:published_time").startswith("2026-06-16"))
        self.assertEqual(meta(d, "twitter:card"), "summary_large_image")
        about = page(self.s, "/about/")
        self.assertEqual(meta(about, "og:image"), "https://fatkin.dev/images/share.png")
        self.assertEqual(meta(about, "og:image:alt"), "Dave Fatkin")
        self.assertIsNone(meta(about, "article:published_time"))
        self.assertEqual(meta(page(self.s, "/"), "og:type"), "website")

    def test_bundle_feature_image_shares_with_full_url(self):
        d = page(self.s, "/writing/ein-made-me-do-it/")
        self.assertEqual(meta(d, "og:image"), "https://fatkin.dev/writing/ein-made-me-do-it/cover.png")

    def test_rss_autodiscovery(self):
        link = page(self.s, "/").find("link", type="application/rss+xml")
        self.assertEqual(link.attrs["href"], "https://fatkin.dev/index.xml")

    def test_icons(self):
        d = page(self.s, "/")
        self.assertEqual(d.find("link", rel="icon").attrs["href"], "/favicon.ico")
        self.assertEqual(d.find("link", rel="apple-touch-icon").attrs["href"], "/apple-touch-icon.png")

    def test_no_third_party_requests(self):
        for f in self.s.rglob("*"):
            if f.suffix not in (".html", ".css"):
                continue
            t = f.read_text()
            self.assertNotRegex(t, r"""(?:src|srcset)=["']?https?://(?!fatkin\.dev/)""", f)
            self.assertNotRegex(
                t, r"""<link[^>]+rel=["']?(?:stylesheet|preload|icon|modulepreload)[^>]+href=["']?https?://(?!fatkin\.dev/)""", f)
            self.assertNotRegex(t, r"url\(\s*['\"]?https?://|@import", f)


if __name__ == "__main__":
    unittest.main()
