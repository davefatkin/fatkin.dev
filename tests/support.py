"""Build helpers shared by the site tests."""
import os
import shlex
import subprocess
from functools import cache
from pathlib import Path

from htmlq import Node, parse

REPO = Path(__file__).resolve().parent.parent


def hugo(*args: str) -> subprocess.CompletedProcess:
    cmd = shlex.split(os.environ.get("HUGO", str(REPO / "scripts/hugo")))
    return subprocess.run([*cmd, *args], cwd=REPO, capture_output=True, text=True)


def _run(fixture: str) -> subprocess.CompletedProcess:
    dest = f"tmp/test/{fixture}"
    return hugo(
        "--contentDir", f"tests/fixtures/{fixture}",
        "--destination", dest,
        "--cleanDestinationDir", "--printPathWarnings", "--panicOnWarning",
    )


@cache
def build(fixture: str) -> Path:
    r = _run(fixture)
    if r.returncode != 0:
        raise RuntimeError(f"hugo build of {fixture} failed:\n{r.stdout}{r.stderr}")
    return REPO / "tmp/test" / fixture


@cache
def build_fails(fixture: str) -> str:
    r = _run(fixture)
    out = r.stdout + r.stderr
    if r.returncode == 0:
        raise AssertionError(f"hugo build of {fixture} succeeded but should fail:\n{out}")
    return out


def page(site: Path, url: str) -> Node:
    rel = url.lstrip("/")
    path = site / rel / "index.html" if url.endswith("/") else site / rel
    return parse(path.read_text())


def html_pages(site: Path) -> list[tuple[str, Node]]:
    pages = []
    for f in sorted(site.rglob("*.html")):
        text = f.read_text()
        if 'http-equiv="refresh"' in text or "http-equiv=refresh" in text:
            continue
        url = "/" + str(f.relative_to(site))
        if url.endswith("index.html"):
            url = url[: -len("index.html")]
        pages.append((url, parse(text)))
    return pages
