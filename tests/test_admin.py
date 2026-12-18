"""The Sveltia admin config stays in step with the site's front matter."""
import json
import re
import unittest
from pathlib import Path

from htmlq import parse
from support import REPO, build

ADMIN = REPO / "admin"
POST_KEYS = {"title", "date", "tags", "summary", "image", "image_alt", "image_anchor", "draft", "body"}
PROJECT_KEYS = {"title", "summary", "role", "when", "stack", "links", "weight", "featured", "image", "image_alt", "image_anchor", "draft", "body"}
PRESERVED = {"aliases", "lastmod"}
HAS_CONTENT = (REPO / "content/posts").is_dir()
PAGES = {"content/about/index.md", "content/_index.md", "content/posts/_index.md", "content/projects/_index.md"}


def config() -> dict:
    return json.loads((ADMIN / "config.json").read_text())


def collection(name: str) -> dict:
    return next(c for c in config()["collections"] if c["name"] == name)


def fields(name: str) -> dict:
    return {f["name"]: f for f in collection(name)["fields"]}


def front_matter(path: Path) -> str:
    return path.read_text().split("---\n")[1]


def fm_keys(path: Path) -> set:
    return set(re.findall(r"^([A-Za-z_]+):", front_matter(path), re.M))


def norm(s: str) -> str:
    return re.sub(r"[\s_-]", "", s.lower())


class AdminConfig(unittest.TestCase):
    def test_index_loads_local_script_and_json_config(self):
        d = parse((ADMIN / "index.html").read_text())
        scripts = d.find_all("script")
        # cover-crop.js registers a field type, so it must run after the CMS
        # script and before DOMContentLoaded, when Sveltia starts: a plain,
        # blocking script, not a module, defer or async one.
        self.assertEqual([s.attrs.get("src") for s in scripts], ["sveltia-cms.js", "cover-crop.js"])
        for s in scripts:
            for attr in ("type", "defer", "async"):
                self.assertNotIn(attr, s.attrs, s.attrs.get("src"))
        link = d.find("link", rel="cms-config-url")
        self.assertEqual((link.attrs["type"], link.attrs["href"]), ("application/json", "config.json"))

    def test_backend_is_forgejo(self):
        b = config()["backend"]
        self.assertEqual({k: b.get(k) for k in ("name", "repo", "branch", "api_root")},
                         {"name": "forgejo", "repo": "dave/blog", "branch": "main",
                          "api_root": "https://git.example.com/api/v1"})
        self.assertFalse(b.get("signoff_commits", False))

    def test_backend_has_app_id(self):
        self.assertRegex(config()["backend"].get("app_id", ""),
                         r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

    def test_post_fields_match_archetype(self):
        self.assertEqual(set(fields("posts")), POST_KEYS)
        self.assertEqual(fm_keys(REPO / "archetypes/posts.md") | {"body"}, POST_KEYS)

    def test_project_fields_match_archetype(self):
        self.assertEqual(set(fields("projects")), PROJECT_KEYS)
        self.assertEqual(fm_keys(REPO / "archetypes/projects.md") | {"body"}, PROJECT_KEYS)

    @unittest.skipUnless(HAS_CONTENT, "content/ not in this checkout (public mirror)")
    def test_real_content_keys_are_known(self):
        posts = sorted(REPO.glob("content/posts/*/index.md"))
        projects = sorted(REPO.glob("content/projects/*/index.md"))
        self.assertTrue(posts and projects)
        for p in posts:
            self.assertLessEqual(fm_keys(p), POST_KEYS | PRESERVED, p)
        for p in projects:
            self.assertLessEqual(fm_keys(p), PROJECT_KEYS | PRESERVED, p)

    @unittest.skipUnless(HAS_CONTENT, "content/ not in this checkout (public mirror)")
    def test_published_entries_say_draft_false(self):
        # Sveltia fills a missing field with its default when an existing entry
        # is opened, and draft defaults to true, so a published entry without
        # an explicit draft: false would be unpublished by its next save.
        for p in sorted(REPO.glob("content/posts/*/index.md")) + sorted(REPO.glob("content/projects/*/index.md")):
            self.assertRegex(front_matter(p), r"(?m)^draft: (true|false)$", p)

    def test_posts_require_cover_and_alt(self):
        # Sveltia cannot require the alt only when a cover is set, and a cover
        # without alt fails the whole site build, so posts need both.
        f = fields("posts")
        for name in ("image", "image_alt"):
            self.assertIsNot(f[name].get("required", True), False, name)

    def test_collections_are_bundles(self):
        for name, folder in (("posts", "content/posts"), ("projects", "content/projects")):
            c = collection(name)
            self.assertEqual(
                {k: c.get(k) for k in ("folder", "path", "media_folder", "public_folder", "format", "create")},
                {"folder": folder, "path": "{{slug}}/index", "media_folder": "", "public_folder": "",
                 "format": "yaml-frontmatter", "create": True}, name)

    def test_new_entries_are_drafts(self):
        for name in ("posts", "projects"):
            d = fields(name)["draft"]
            self.assertEqual((d["widget"], d.get("default")), ("boolean", True), name)

    def test_anchor_options_match_template(self):
        tpl = (REPO / "layouts/_partials/feature-anchor.html").read_text()
        names = re.search(r"\$names := dict(.*?)-\}\}", tpl, re.S).group(1)
        keys = set(re.findall(r'"([a-z]+)" "[A-Za-z]+"', names))
        self.assertEqual(len(keys), 10)
        for name in ("posts", "projects"):
            self.assertEqual({norm(o) for o in fields(name)["image_anchor"]["options"]}, keys, name)

    def test_cover_crop_picker_is_registered_and_used(self):
        js = (ADMIN / "cover-crop.js").read_text()
        self.assertRegex(js, r'registerFieldType\(\{\s*name: "cover-crop"')
        for name in ("posts", "projects"):
            a = fields(name)["image_anchor"]
            self.assertEqual((a["widget"], a.get("required")), ("cover-crop", False), name)

    def test_dates_keep_offset(self):
        d = fields("posts")["date"]
        self.assertEqual((d["widget"], d.get("input_timezone")), ("datetime", "America/New_York"))
        self.assertNotIn("output_utc", d)
        self.assertNotIn("format", d)

    def test_uploads_are_webp_and_capped(self):
        self.assertEqual(config()["media_libraries"]["all"]["transformations"],
                         {"raster_image": {"format": "webp", "quality": 85, "width": 2400, "height": 2400}})

    def test_upload_names_are_slugified(self):
        self.assertIs(config()["media_libraries"]["all"].get("slugify_filename"), True)

    def test_bodies_open_in_markdown_mode(self):
        # Rich text rewrites some Markdown on save (bare code fences get a
        # language, for one), so bodies open as plain Markdown.
        bodies = [f for c in config()["collections"] for f in c.get("fields", []) if f["name"] == "body"]
        bodies += [f for c in config()["collections"] for x in c.get("files", []) for f in x["fields"] if f["name"] == "body"]
        self.assertEqual(len(bodies), 6)
        for f in bodies:
            self.assertEqual(f.get("modes"), ["raw", "rich_text"])

    def test_image_fields_upload_only(self):
        # The build rejects images hosted elsewhere, so the admin must not
        # offer picking one by URL.
        imgs = []
        for c in config()["collections"]:
            for f in c.get("fields", []) + [x for fl in c.get("files", []) for x in fl["fields"]]:
                if f.get("widget") == "image":
                    imgs.append(f)
        self.assertGreaterEqual(len(imgs), 3)
        for f in imgs:
            self.assertIs(f.get("choose_url"), False, f["name"])

    def test_commit_messages_are_plain(self):
        msgs = config()["backend"]["commit_messages"]
        self.assertLessEqual({"create", "update", "delete", "uploadMedia", "deleteMedia"}, set(msgs))
        for key, m in msgs.items():
            self.assertNotRegex(m, re.compile(r"sveltia|cms|co-authored|signed-off", re.I), key)

    def test_pages_are_the_four_files(self):
        files = collection("pages")["files"]
        self.assertEqual({f["file"] for f in files}, PAGES)
        for f in files:
            self.assertEqual((f.get("media_folder"), f.get("public_folder")), ("", ""), f["file"])

    def test_page_bodies_are_optional(self):
        # content/posts/_index.md has no body; a required body blocks saving its title.
        for f in collection("pages")["files"]:
            body = next(x for x in f["fields"] if x["name"] == "body")
            self.assertIs(body.get("required"), False, f["file"])

    def test_slugs_are_ascii(self):
        self.assertEqual(config()["slug"], {"encoding": "ascii", "clean_accents": True, "lowercase": True})

    def test_no_secrets_or_internal_hosts(self):
        allowed = {"git.example.com", "blog-admin.example.com", "fatkin.dev"}
        for f in sorted(p for p in ADMIN.rglob("*") if p.is_file()):
            text = f.read_text()
            self.assertNotRegex(text, r"\b(10|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d+\.\d+", f)
            self.assertNotRegex(text, re.compile(r"secret|password", re.I), f)
            hosts = set(re.findall(r"[a-z0-9.-]*fatkin\.(?:com|dev|me)", text))
            self.assertLessEqual(hosts, allowed, f)

    def test_site_does_not_publish_admin(self):
        self.assertFalse((build("full") / "admin").exists())


if __name__ == "__main__":
    unittest.main()
