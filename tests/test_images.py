import re
import struct
import unittest

from support import build, build_fails, page

POST = "/writing/ein-made-me-do-it/"


def jpeg_size(data: bytes) -> tuple[int, int]:
    i = 2
    while i < len(data):
        marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + length
    raise ValueError("no SOF marker")


def srcset(img) -> list[tuple[str, int]]:
    return [(u, int(w[:-1])) for u, w in (part.split() for part in img.attrs["srcset"].split(","))]


class Images(unittest.TestCase):
    def setUp(self):
        self.s = build("full")
        self.d = page(self.s, POST)

    def published(self, url):
        return (self.s / url.lstrip("/")).is_file()

    def test_feature_image_is_cropped_to_3_by_2(self):
        img = self.d.find("img", class_="feature")
        self.assertEqual([w for _, w in srcset(img)], [480, 720, 960, 1440])
        for url, _ in srcset(img):
            self.assertTrue(url.startswith(POST) and url.endswith(".webp"), url)
            self.assertTrue(self.published(url), url)
        self.assertEqual((img.attrs["width"], img.attrs["height"]), ("1440", "960"))
        self.assertTrue(img.attrs["src"].endswith(".webp"))
        self.assertIn("sizes", img.attrs)
        self.assertNotIn("loading", img.attrs)

    def test_anchor_override_changes_the_crop(self):
        # second/ sets image_anchor: top; the default smart crop would produce different files.
        top = [u.rsplit("/", 1)[1] for u, _ in srcset(self.d.find("img", class_="feature"))]
        smart = [u.rsplit("/", 1)[1] for u, _ in srcset(page(self.s, "/writing/no-anchor/").find("img", class_="feature"))]
        self.assertTrue(set(top).isdisjoint(smart))

    def test_unknown_anchor_fails(self):
        self.assertIn("image_anchor", build_fails("bad-anchor"))

    def test_small_image_is_not_upscaled(self):
        img = self.d.find("img", alt="A diagram")
        self.assertEqual([w for _, w in srcset(img)], [20])
        self.assertEqual((img.attrs["width"], img.attrs["height"]), ("20", "20"))
        self.assertEqual(img.attrs["loading"], "lazy")

    def test_svg_served_as_is(self):
        img = self.d.find("img", alt="A small logo")
        self.assertEqual(img.attrs["src"], POST + "logo.svg")
        self.assertNotIn("srcset", img.attrs)
        self.assertTrue(self.published(POST + "logo.svg"))

    def test_originals_are_not_published(self):
        # Originals can carry camera metadata such as GPS; only processed copies ship.
        for name in ("cover.png", "diagram.png"):
            self.assertFalse(self.published(POST + name), name)

    def test_share_image_is_a_1200x630_jpeg(self):
        og = self.d.find("meta", property="og:image").attrs["content"]
        self.assertTrue(og.startswith("https://fatkin.dev" + POST) and og.endswith(".jpg"), og)
        data = (self.s / og.removeprefix("https://fatkin.dev/")).read_bytes()
        self.assertEqual(jpeg_size(data), (1200, 630))

    def test_linked_files_in_the_post_folder_publish(self):
        links = {a.text(): a.attrs["href"] for a in self.d.find("div", class_="prose").find_all("a")}
        self.assertEqual(links["The notes"], POST + "notes.pdf")
        self.assertTrue(self.published(POST + "notes.pdf"))
        self.assertEqual(links["an outside link (opens in a new tab)"], "https://example.org/")

    def test_svg_feature_falls_back_for_sharing(self):
        d = page(self.s, "/writing/older-3/")
        self.assertEqual(d.find("meta", property="og:image").attrs["content"], "https://fatkin.dev/images/share.png")
        self.assertEqual(d.find("img", class_="feature").attrs["src"], "/writing/older-3/logo.svg")

    def test_feature_image_has_backdrop(self):
        css = next((self.s / "css").glob("site.min.*.css")).read_text()
        rule = re.search(r"\.feature\{([^}]*)\}", css)
        self.assertIsNotNone(rule)
        self.assertIn("background", rule.group(1))

    def test_non_bundle_image_unchanged(self):
        img = page(self.s, "/about/").find("main").find("img")
        self.assertEqual(img.attrs["src"], "/content/images/ein.jpg")
        self.assertNotIn("srcset", img.attrs)



class Portrait(unittest.TestCase):
    def test_portrait_renders_square_before_the_text(self):
        d = page(build("portrait"), "/about/")
        img = d.find("img", class_="portrait")
        self.assertIsNotNone(img)
        self.assertEqual(img.attrs["alt"], "Dave Fatkin smiling")
        self.assertEqual(img.attrs["width"], img.attrs["height"])
        self.assertTrue(all(u.split()[0].endswith(".webp") for u in img.attrs["srcset"].split(",")))
        prose = d.find("div", class_="prose")
        first = [c for c in prose.children if not isinstance(c, str)][0]
        self.assertEqual((first.tag, first.attrs.get("class")), ("img", "portrait"))
        self.assertFalse((build("portrait") / "about/me.jpg").exists())  # original not published

    def test_portrait_shortcode_floats_right_in_its_paragraph(self):
        d = page(build("portrait"), "/about/")
        paras = d.find("div", class_="prose").find_all("p")
        second = paras[1]
        img = second.find("img")
        self.assertEqual(img.attrs["class"], "portrait portrait-right")
        self.assertEqual(img.attrs["alt"], "A dog")
        self.assertEqual(img.attrs["width"], img.attrs["height"])
        self.assertIn("Second paragraph.", second.text())

    def test_portrait_shortcode_needs_alt(self):
        self.assertIn("pet.jpg", build_fails("bad-portrait-shortcode-alt"))

    def test_portrait_needs_alt(self):
        self.assertIn("portrait_alt", build_fails("bad-portrait-alt"))

    def test_no_portrait_by_default(self):
        self.assertIsNone(page(build("full"), "/about/").find("img", class_="portrait"))

if __name__ == "__main__":
    unittest.main()
