import re
import unittest

from support import REPO, build, build_fails, hugo


class Urls(unittest.TestCase):
    def setUp(self):
        self.site = build("full")

    def exists(self, p):
        return (self.site / p.lstrip("/")).exists()

    def test_post_url_uses_filename(self):
        self.assertTrue(self.exists("/self-hosting-my-way-out-of-discord/index.html"))
        self.assertFalse(self.exists("/leaving-discord/"))

    def test_post_slug_overrides_filename(self):
        self.assertTrue(self.exists("/ein-made-me-do-it/index.html"))

    def test_section_urls(self):
        for p in ["/writing/index.html", "/projects/index.html", "/projects/einvault/index.html", "/about/index.html"]:
            self.assertTrue(self.exists(p), p)
        self.assertFalse(self.exists("/posts/"))
        self.assertFalse(self.exists("/tags/"))

    def test_tag_urls(self):
        self.assertTrue(self.exists("/tag/projects/index.html"))
        self.assertTrue(self.exists("/tag/personal/index.html"))

    def test_drafts_not_built(self):
        self.assertFalse(self.exists("/draft/"))
        self.assertFalse(self.exists("/projects/draft-thing/"))

    def test_rss_lists_posts_only(self):
        links = re.findall(r"<item>.*?<link>([^<]+)</link>", (self.site / "index.xml").read_text(), re.S)
        self.assertEqual(sorted(links), sorted("https://fatkin.dev/" + s + "/" for s in [
            "self-hosting-my-way-out-of-discord", "ein-made-me-do-it", "no-tags", "older-1", "older-2", "older-3"]))

    def test_no_section_or_term_feeds(self):
        self.assertFalse(self.exists("/writing/index.xml"))
        self.assertFalse(self.exists("/tag/projects/index.xml"))

    def test_reserved_slug_collision_fails(self):
        self.assertIn("Duplicate target paths", build_fails("bad-slug"))

    def test_reserved_slugs_fail_without_path_warnings(self):
        # CMS commits reach the server build without these tests, so the guard lives in the templates.
        for fixture, slug in [("bad-slug", "about"), ("bad-slug-cv", "cv"), ("bad-slug-tag", "tag")]:
            r = hugo("--contentDir", f"tests/fixtures/{fixture}", "--destination", f"tmp/test/plain-{fixture}")
            out = r.stdout + r.stderr
            self.assertNotEqual(r.returncode, 0, fixture)
            self.assertIn(f'slug "{slug}" is reserved', out, fixture)

    def test_production_build(self):
        r = hugo("--minify", "--gc", "--printPathWarnings", "--panicOnWarning", "--destination", "tmp/prod", "--cleanDestinationDir")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(list((REPO / "tmp/prod").rglob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
