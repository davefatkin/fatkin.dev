import unittest

from support import build, page


def blocks(doc):
    return doc.find("main").find_all("div", class_="code")


class CodeBlocks(unittest.TestCase):
    def setUp(self):
        self.s = build("full")

    def test_language_label(self):
        b = blocks(page(self.s, "/writing/self-hosting-my-way-out-of-discord/"))
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0].attrs["data-lang"], "yaml")
        self.assertEqual(b[0].find("div", class_="code-head").find("span", class_="code-lang").text(), "YAML")
        pre = b[0].find("pre", class_="chroma")
        self.assertEqual(pre.attrs.get("tabindex"), "0")
        self.assertTrue(pre.find("span", class_="nt") or pre.find("span", class_="l"))

    def test_label_names(self):
        labels = [x.find("span", class_="code-lang") for x in blocks(page(self.s, "/writing/older-1/"))]
        self.assertEqual([x.text() if x else None for x in labels], ["Svelte", None, "Shell"])

    def test_no_language(self):
        b = blocks(page(self.s, "/writing/no-tags/"))
        self.assertEqual(len(b), 1)
        self.assertIsNone(b[0].find("span", class_="code-lang"))
        self.assertEqual(b[0].find("pre").text(), "plain block with no language")

    def test_title_and_label_attributes(self):
        got = []
        for b in blocks(page(self.s, "/writing/older-2/")):
            title, lang = b.find("span", class_="code-title"), b.find("span", class_="code-lang")
            got.append((title.text() if title else None, lang.text() if lang else None))
        self.assertEqual(got, [("compose.yml", "YAML"), (None, "Before"), ("notes.txt", None), ("main.go", "Go 1.25")])

    def test_copy_button_not_in_html(self):
        # The copy button needs JavaScript, so the script adds it; the HTML never ships a dead button.
        for url in ("/writing/self-hosting-my-way-out-of-discord/", "/writing/no-tags/"):
            self.assertIsNone(page(self.s, url).find("button", class_="code-copy"), url)


    def test_inline_code_wraps_cleanly(self):
        # Inline code is its own small box: short code moves to the next line
        # whole, long code wraps inside its box, and nothing hangs outside the
        # text column (Firefox drew split fragments past the left edge).
        css = next(build("full").glob("css/site.min.*.css")).read_text()
        rule = css.split(".prose :not(pre)>code{", 1)[1].split("}", 1)[0]
        for decl in ("display:inline-block", "max-width:100%", "overflow-wrap:anywhere"):
            self.assertIn(decl, rule)
        self.assertNotIn("box-decoration-break", rule)

if __name__ == "__main__":
    unittest.main()
