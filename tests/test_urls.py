import re
import unittest

from support import REPO, build, build_fails, hugo


class Urls(unittest.TestCase):
    def setUp(self):
        self.site = build("full")

    def exists(self, p):
        return (self.site / p.lstrip("/")).exists()

    def test_post_url_uses_filename(self):
        self.assertTrue(self.exists("/writing/self-hosting-my-way-out-of-discord/index.html"))
        self.assertFalse(self.exists("/writing/leaving-discord/"))

    def test_post_slug_overrides_filename(self):
        self.assertTrue(self.exists("/writing/ein-made-me-do-it/index.html"))

    def test_old_ghost_urls_redirect(self):
        # Ghost served posts at the site root; migrated posts list that path in aliases.
        html = (self.site / "self-hosting-my-way-out-of-discord/index.html").read_text()
        self.assertIn("url=https://fatkin.dev/writing/self-hosting-my-way-out-of-discord/", html)

    def test_section_urls(self):
        for p in ["/writing/index.html", "/projects/index.html", "/projects/einvault/index.html", "/about/index.html"]:
            self.assertTrue(self.exists(p), p)
        self.assertFalse(self.exists("/posts/"))
        self.assertFalse(self.exists("/tags/"))

    def test_tag_urls(self):
        self.assertTrue(self.exists("/tag/projects/index.html"))
        self.assertTrue(self.exists("/tag/personal/index.html"))

    def test_drafts_not_built(self):
        self.assertFalse(self.exists("/writing/draft/"))
        self.assertFalse(self.exists("/projects/draft-thing/"))

    def test_rss_lists_posts_only(self):
        links = re.findall(r"<item>.*?<link>([^<]+)</link>", (self.site / "index.xml").read_text(), re.S)
        self.assertEqual(sorted(links), sorted("https://fatkin.dev/writing/" + s + "/" for s in [
            "self-hosting-my-way-out-of-discord", "ein-made-me-do-it", "no-tags", "older-1", "older-2", "older-3", "no-anchor"]))

    def test_no_section_or_term_feeds(self):
        self.assertFalse(self.exists("/writing/index.xml"))
        self.assertFalse(self.exists("/tag/projects/index.xml"))

    def test_post_named_like_a_page_does_not_collide(self):
        site = build("post-named-about")
        self.assertIn("About page.", (site / "about/index.html").read_text())
        self.assertIn("Clash.", (site / "writing/about/index.html").read_text())

    def test_production_build(self):
        r = hugo("--minify", "--gc", "--printPathWarnings", "--panicOnWarning", "--destination", "tmp/prod", "--cleanDestinationDir")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(list((REPO / "tmp/prod").rglob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
