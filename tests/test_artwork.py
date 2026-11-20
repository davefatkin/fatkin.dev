import struct
import unittest
from pathlib import Path

from support import REPO, build, page


def png_size(p: Path) -> tuple[int, int]:
    b = p.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", p
    return struct.unpack(">II", b[16:24])


class Artwork(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(png_size(REPO / "static/images/share.png"), (1200, 630))
        self.assertEqual(png_size(REPO / "static/apple-touch-icon.png"), (180, 180))
        ico = (REPO / "static/favicon.ico").read_bytes()
        self.assertEqual(ico[:4], b"\x00\x00\x01\x00")
        self.assertGreaterEqual(struct.unpack("<H", ico[4:6])[0], 1)

    def test_head_links_resolve(self):
        s = build("full")
        d = page(s, "/")
        hrefs = [d.find("link", rel="icon").attrs["href"], d.find("link", rel="apple-touch-icon").attrs["href"],
                 "/images/share.png"]
        for href in hrefs:
            self.assertTrue((s / href.lstrip("/")).is_file(), href)


if __name__ == "__main__":
    unittest.main()
