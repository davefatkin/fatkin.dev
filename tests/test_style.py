import re
import unittest

from support import REPO, build, html_pages, page

SPEC = {
    "teal": "#0E4D4F", "teal-deep": "#0A3A3C", "paper": "#F2EFE6", "pink-on-teal": "#FF9CC2",
    "white": "#FFFFFF", "ink": "#1B1F24", "muted": "#5A6370", "rule": "#E6E8EB", "pink-on-white": "#B30C50",
}
# Literal syntax colors in chroma.css. Base text (paper) and comments (paper-muted) use tokens checked above.
CODE_COLORS = ["#FF9CC2", "#9FD9C9", "#F2D49B", "#A9D4F5", "#D4C2FF"]
FONT_FILES = [f"{n}.woff2" for n in (
    "bricolage-grotesque-600", "bricolage-grotesque-800", "newsreader-400", "newsreader-400-italic",
    "newsreader-500", "newsreader-600", "instrument-sans-400", "instrument-sans-500", "instrument-sans-600", "jetbrains-mono-400")]


def _rgb(h: str) -> list[int]:
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _lum(h: str) -> float:
    c = [x / 255 for x in _rgb(h)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix(fg: str, bg: str, alpha: float) -> str:
    return "#" + "".join(f"{round(alpha * f + (1 - alpha) * b):02X}" for f, b in zip(_rgb(fg), _rgb(bg)))


class Style(unittest.TestCase):
    def tokens(self):
        return dict(re.findall(r"--([a-z-]+):\s*(#[0-9A-Fa-f]{6});", (REPO / "assets/css/tokens.css").read_text()))

    def test_palette_matches_spec(self):
        t = self.tokens()
        self.assertEqual({k: v.upper() for k, v in t.items() if k in SPEC}, SPEC)

    def test_palette_contrast(self):
        t = self.tokens()
        pairs = [("paper", "teal"), ("paper", "teal-deep"), ("pink-on-teal", "teal"), ("pink-on-teal", "teal-deep"),
                 ("ink", "white"), ("muted", "white"), ("pink-on-white", "white"), ("teal", "white")]
        for fg, bg in pairs:
            self.assertGreaterEqual(contrast(t[fg], t[bg]), 4.5, (fg, bg))
        self.assertGreaterEqual(contrast(mix(t["paper"], t["teal"], .7), t["teal"]), 4.5)
        # Hover circles: icon colour on the accent it sits on.
        for fg, bg in [("teal", "pink-on-teal"), ("white", "pink-on-white")]:
            self.assertGreaterEqual(contrast(t[fg], t[bg]), 4.5, (fg, bg))

    def test_icon_hover_circle(self):
        css = built_css(build("full"))
        for sel in (".theme-toggle:hover", ".elsewhere a:hover", ".theme-toggle:focus-visible", ".elsewhere a:focus-visible"):
            self.assertIn(sel, css)
        rule = css.split(".elsewhere a:focus-visible{", 1)[1].split("}", 1)[0]
        self.assertIn("background-color:var(--accent)", rule)
        # A 36px circle inside the 44px tap target: 4px of padding, background
        # clipped to the content box.
        base = css.split(".theme-toggle,.elsewhere a{", 1)[1].split("}", 1)[0]
        self.assertIn("padding:4px", base)
        self.assertIn("background-clip:content-box", base)
        self.assertIn("color:var(--on-accent)", rule)
        tokens = (REPO / "assets/css/tokens.css").read_text()
        self.assertEqual(tokens.count("--on-accent:"), 3)  # light, dark (toggle), dark (system)
        self.assertIn("--on-accent:var(--teal)", css.split(".site-header{", 1)[1].split("}", 1)[0])

    def test_code_palette_contrast(self):
        css = (REPO / "assets/css/chroma.css").read_text().upper()
        for c in CODE_COLORS:
            self.assertIn(c, css)
            for bg in ("#0E4D4F", "#0A3A3C"):
                self.assertGreaterEqual(contrast(c, bg), 4.5, (c, bg))
        for c in set(re.findall(r"#[0-9A-F]{6}", css)):
            self.assertIn(c, CODE_COLORS + ["#0E4D4F", "#0A3A3C", "#F2EFE6"], "unchecked color in chroma.css")

    def test_banned_colors_absent(self):
        for f in list((REPO / "assets").rglob("*")) + list((REPO / "layouts").rglob("*")):
            if f.is_file():
                self.assertNotRegex(f.read_text().lower(), r"ff6fa5|ff1a75", f)

    def test_fonts_present(self):
        for name in FONT_FILES:
            self.assertEqual((REPO / "static/fonts" / name).read_bytes()[:4], b"wOF2", name)
        for fam in ["bricolage-grotesque", "newsreader", "instrument-sans", "jetbrains-mono"]:
            self.assertIn("SIL Open Font License", (REPO / f"static/fonts/OFL-{fam}.txt").read_text())

    def test_font_faces_swap_and_local(self):
        css = (REPO / "assets/css/fonts.css").read_text()
        self.assertEqual(css.count("@font-face"), 10)
        self.assertEqual(css.count("font-display: swap"), 10)
        self.assertNotIn("http", css)
        for name in FONT_FILES:
            self.assertIn(f"/fonts/{name}", css)

    def test_bold_body_text_uses_a_real_weight(self):
        # Newsreader ships 400/500/600 only; bold must ask for 600 or the browser fakes it.
        css = (REPO / "assets/css/base.css").read_text()
        rule = re.search(r"strong,\s*b\s*\{([^}]*)\}", css)
        self.assertIsNotNone(rule)
        self.assertIn("font-weight: 600", rule.group(1))
        fonts = (REPO / "assets/css/fonts.css").read_text()
        self.assertRegex(fonts, r'font-family: "Newsreader";\s*font-style: normal;\s*font-weight: 600;')

    def test_one_stylesheet_per_page(self):
        for url, doc in html_pages(build("full")):
            links = doc.find_all("link", rel="stylesheet")
            self.assertEqual(len(links), 1, url)
            self.assertRegex(links[0].attrs["href"], r"^/css/site\.min\.[0-9a-f]{64}\.css$")
            self.assertTrue(links[0].attrs.get("integrity"))

    def test_every_page_follows_the_theme(self):
        # Home, section and tag pages get the light theme too (Dave, 2026-11-20).
        s = build("full")
        for url in ["/", "/writing/", "/projects/", "/tag/personal/", "/writing/ein-made-me-do-it/",
                    "/projects/einvault/", "/about/", "/404.html"]:
            self.assertIn("surface-paper", page(s, url).find("body").attrs.get("class", "").split(), url)
        self.assertNotIn("surface-teal", built_css(s))



def built_css(site):
    return next(site.glob("css/site.min.*.css")).read_text()


if __name__ == "__main__":
    unittest.main()
