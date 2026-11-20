"""A tiny DOM over html.parser, enough to query built pages in tests."""
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag: str, attrs: dict | None = None, parent: "Node | None" = None):
        self.tag = tag
        self.attrs: dict[str, str | None] = attrs or {}
        self.children: list["Node | str"] = []
        self.parent = parent

    def _matches(self, tag, attrs) -> bool:
        if tag is not None and self.tag != tag:
            return False
        for key, want in attrs.items():
            name = "class" if key == "class_" else key
            have = self.attrs.get(name)
            if want is True:
                if name not in self.attrs:
                    return False
            elif name == "class":
                if want not in (have or "").split():
                    return False
            elif have != want:
                return False
        return True

    def iter(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.iter()

    def find_all(self, tag: str | None = None, **attrs) -> list["Node"]:
        return [n for n in self.iter() if n._matches(tag, attrs)]

    def find(self, tag: str | None = None, **attrs) -> "Node | None":
        return next((n for n in self.iter() if n._matches(tag, attrs)), None)

    def text(self) -> str:
        """Visible text as assistive tech gets it: skips script, style and aria-hidden subtrees."""
        parts = []

        def walk(node):
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                elif child.tag not in ("script", "style") and child.attrs.get("aria-hidden") != "true":
                    walk(child)

        walk(self)
        return " ".join("".join(parts).split())

    def __repr__(self) -> str:
        return f"<{self.tag} {self.attrs}>"


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, dict(attrs), self.cur))

    def handle_endtag(self, tag):
        node = self.cur
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.cur = node.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(markup: str) -> Node:
    b = _Builder()
    b.feed(markup)
    b.close()
    return b.root
