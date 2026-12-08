import re
import unittest

from support import REPO, build, html_pages, page


def current(doc):
    return doc.find("ul", class_="nav-wide").find("a", **{"aria-current": "page"})


class Frame(unittest.TestCase):
    def setUp(self):
        self.s = build("full")

    def test_landmarks_and_headings(self):
        for url, d in html_pages(self.s):
            self.assertEqual(len(d.find_all("h1")), 1, url)
            self.assertEqual(len(d.find_all("main", id="main")), 1, url)
            for t in ("header", "footer"):
                self.assertEqual(len(d.find_all(t)), 1, (url, t))
            levels = [int(n.tag[1]) for n in d.find_all() if re.fullmatch(r"h[1-6]", n.tag)]
            self.assertTrue(all(b <= a + 1 for a, b in zip(levels, levels[1:])), (url, levels))

    def test_skip_link_first(self):
        for url, d in html_pages(self.s):
            first = d.find("body").find_all("a")[0]
            self.assertEqual(first.attrs["href"], "#main", url)
            self.assertEqual(first.text(), "Skip to content", url)

    def test_nav(self):
        d = page(self.s, "/projects/einvault/")
        nav = d.find("nav", **{"aria-label": "Main"})
        wide = nav.find("ul", class_="nav-wide")
        self.assertEqual([(a.text(), a.attrs["href"]) for a in wide.find_all("a")],
                         [("Projects", "/projects/"), ("Writing", "/writing/"), ("About", "/about/"), ("Resume", "/resume/")])
        self.assertEqual(current(d).text(), "Projects")
        menu = nav.find("details", class_="nav-menu")
        self.assertEqual(menu.find("summary").text(), "Menu")
        self.assertEqual([a.attrs["href"] for a in menu.find_all("a")], ["/projects/", "/writing/", "/about/", "/resume/"])
        for url, want in [("/writing/ein-made-me-do-it/", "Writing"), ("/writing/", "Writing"), ("/about/", "About"),
                          ("/projects/", "Projects")]:
            self.assertEqual(current(page(self.s, url)).text(), want, url)
        self.assertIsNone(current(page(self.s, "/")))
        hrefs = [a.attrs["href"] for a in page(build("empty"), "/").find("ul", class_="nav-wide").find_all("a")]
        self.assertEqual(hrefs, ["/projects/", "/writing/", "/about/", "/resume/"])

    def test_brand_link_on_reading_pages_only(self):
        self.assertEqual(page(self.s, "/about/").find("header").find("a", href="/").text(), "Dave Fatkin")
        self.assertIsNone(page(self.s, "/").find("header").find("a", href="/"))

    def test_theme_toggle(self):
        b = page(self.s, "/").find("button", class_="theme-toggle")
        # It takes its space from the first paint (no shift when the script
        # loads) and stays invisible and unfocusable until scripts run.
        self.assertNotIn("hidden", b.attrs)
        self.assertEqual(b.attrs["type"], "button")
        self.assertEqual(b.attrs["aria-label"], "Switch to dark theme")
        self.assertEqual({s.attrs["data-icon"] for s in b.find_all("svg")}, {"sun", "moon"})

    def test_scripts(self):
        for url, d in html_pages(self.s):
            scripts = d.find_all("script")
            inline = [x for x in scripts if "src" not in x.attrs]
            ext = [x for x in scripts if "src" in x.attrs]
            self.assertEqual(len(inline), 1, url)
            self.assertEqual(len(ext), 1, url)
            self.assertRegex(ext[0].attrs["src"], r"^/js/site\.min\.[0-9a-f]{64}\.js$")
            self.assertIn("defer", ext[0].attrs)
            self.assertTrue(ext[0].attrs.get("integrity"))

    def test_toggle_hidden_without_scripts(self):
        script = "".join(c for c in page(self.s, "/").find("head").find("script").children if isinstance(c, str))
        self.assertIn('classList.add("js")', script)
        css = next(self.s.glob("css/site.min.*.css")).read_text()
        self.assertRegex(css, r"html:not\(\.js\) \.theme-toggle\{visibility:hidden\}")

    def test_toggle_icon_set_by_css_before_scripts(self):
        # The icon follows the theme the head script already set, so dark mode
        # shows the sun from the first paint instead of flashing the moon.
        css = next(self.s.glob("css/site.min.*.css")).read_text()
        self.assertIn("html[data-theme=dark] .theme-toggle [data-icon=sun]{display:block}", css)
        self.assertRegex(css, r"@media ?\(prefers-color-scheme:dark\)\{html:not\(\[data-theme=light\]\) \.theme-toggle \[data-icon=moon\]\{display:none\}")
        self.assertNotIn("data-current", css)

    def test_first_paint_has_the_page_background(self):
        # Before the stylesheet applies, the browser would paint its own default
        # canvas (near black in dark mode); an inline style sets the real one.
        style = page(self.s, "/").find("head").find("style")
        self.assertIsNotNone(style)
        css = "".join(c for c in style.children if isinstance(c, str))
        tokens = (REPO / "assets/css/tokens.css").read_text()
        teal = re.search(r"--teal:\s*(#[0-9A-Fa-f]{6})", tokens).group(1)
        white = re.search(r"--white:\s*(#[0-9A-Fa-f]{6})", tokens).group(1)
        self.assertIn(f"html{{background:{white}}}", css)
        self.assertIn(f"html[data-theme=dark]{{background:{teal}}}", css)
        self.assertIn(f"@media(prefers-color-scheme:dark){{html:not([data-theme=light]){{background:{teal}}}}}", css)

    def test_inline_theme_script_small(self):
        head = page(self.s, "/").find("head")
        script = head.find("script")
        self.assertIsNotNone(script)
        self.assertLess(len("".join(c for c in script.children if isinstance(c, str))), 300)

    def test_back_to_top_on_reading_pages(self):
        for url in ["/writing/ein-made-me-do-it/", "/projects/einvault/", "/about/"]:
            d = page(self.s, url)
            link = d.find("footer").find("a", class_="to-top")
            self.assertIsNotNone(link, url)
            self.assertEqual(link.attrs["href"], "#top", url)
            self.assertEqual(link.text(), "Back to top", url)
            target = d.find(id="top")
            self.assertIsNotNone(target, url)
            self.assertEqual(target.tag, "header", url)
            self.assertEqual(target.attrs.get("tabindex"), "-1", url)

    def test_no_back_to_top_on_short_list_pages(self):
        for url in ["/", "/writing/", "/projects/", "/tag/personal/"]:
            self.assertIsNone(page(self.s, url).find("footer").find("a", class_="to-top"), url)

    def test_smooth_scroll_only_without_reduced_motion(self):
        css = next(self.s.glob("css/site.min.*.css")).read_text()
        self.assertRegex(css, r"@media ?\(prefers-reduced-motion:no-preference\)\{html\{scroll-behavior:smooth\}\}")

    def test_footer_links(self):
        f = page(self.s, "/").find("footer")
        got = {a.attrs["aria-label"]: a.attrs["href"] for a in f.find_all("a")}
        self.assertEqual(got, {"Bluesky (opens in a new tab)": "https://bsky.app/profile/fatkin.dev",
                               "GitHub (opens in a new tab)": "https://github.com/davefatkin",
                               "LinkedIn (opens in a new tab)": "https://www.linkedin.com/in/davefatkin/"})
        self.assertEqual([a.attrs["aria-label"].split(" (")[0] for a in f.find("ul").find_all("a")],
                         ["LinkedIn", "GitHub", "Bluesky"])
        for a in f.find_all("a"):
            self.assertIn("me", a.attrs.get("rel").split())
        self.assertEqual(f.find("ul").attrs.get("aria-label"), "Elsewhere")

    def test_svgs_hidden(self):
        for url, d in html_pages(self.s):
            for svg in d.find_all("svg"):
                self.assertEqual(svg.attrs.get("aria-hidden"), "true", url)
                self.assertEqual(svg.attrs.get("focusable"), "false", url)

    def test_404(self):
        d = page(self.s, "/404.html")
        self.assertEqual(d.find("h1").text(), "Page not found")
        hrefs = {a.attrs["href"] for a in d.find("main").find_all("a")}
        self.assertTrue({"/", "/projects/", "/writing/"} <= hrefs)


if __name__ == "__main__":
    unittest.main()
