"""Check a generated handbook and optionally its upstream links."""

import argparse
from collections import deque
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from build import REPO, ROOT, SITE, all_pages


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.resources = []
        self.alternates = {}
        self.canonical = None
        self.lang = None
        self.headings = 0
        self.diagrams = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            assert a["id"] not in self.ids, f"Duplicate ID {a['id']}"
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a["lang"]
        if tag == "h1":
            self.headings += 1
        if tag == "a":
            self.links.append(a["href"])
        if tag == "link":
            if a["rel"] == "canonical":
                self.canonical = a["href"]
            elif a["rel"] == "alternate":
                assert a["hreflang"] not in self.alternates
                self.alternates[a["hreflang"]] = a["href"]
            else:
                self.resources.append(a["href"])
        if tag in {"img", "script", "iframe", "source"}:
            self.resources.append(a.get("src", a.get("srcset")))
        if tag == "meta" and a.get("property") == "og:image":
            self.resources.append(a["content"].removeprefix(SITE))
        if tag == "svg" and a.get("role") == "img":
            self.diagrams.append(a["aria-labelledby"].split())


def static_path(root, url_path):
    path = root / url_path.lstrip("/")
    return path / "index.html" if url_path.endswith("/") else path


def load_pages(output, site):
    pages = {}
    for route, expected in all_pages():
        actual = static_path(output, route).read_bytes().decode("utf-8")
        assert actual == expected, f"Stale generated page {route}"
        page = Page(actual)
        language = "pt-BR" if route.startswith("/pt-br/") else "en"
        assert page.lang == language and page.headings == 1, route
        assert page.canonical == SITE + route, route
        assert page.alternates.keys() == {"en", "pt-BR"}, route
        assert page.alternates[page.lang] == page.canonical, route

        svg = re.findall(r'<svg [^>]+role="img".*?</svg>', actual, flags=re.S)
        assert len(svg) == len(page.diagrams), route
        for raw, ids in zip(svg, page.diagrams):
            tree = ElementTree.fromstring(raw)
            title, desc = tree.find("title"), tree.find("desc")
            assert [title.attrib["id"], desc.attrib["id"]] == ids, route
            assert title.text.strip() and desc.text.strip(), route
            assert tree.attrib["viewBox"].split()[:2] == ["0", "0"], route
            assert tree.findall("text"), route

        for resource in page.resources:
            assert resource and resource.startswith("/") and not resource.startswith("//"), resource
            assert any(static_path(root, resource).is_file() for root in (output, site)), resource

        pages[route] = page
    css = "docs/assets/handbook.css"
    assert (output / css).read_bytes() == (ROOT / "handbook.css").read_bytes(), f"Stale {css}"
    for stylesheet in (output / css, site / "site.css"):
        for _, target in re.findall(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)", stylesheet.read_text(encoding="utf-8")):
            assert not urlsplit(target).netloc and not urlsplit(target).scheme, target
            assert (stylesheet.parent / target).is_file(), target
    return pages


def check_links(pages, site):
    allowed_external = {
        "github.com",
        "hl7.org",
        "ucum.org",
    }
    upstream = set()
    for route, page in pages.items():
        for alternate in page.alternates.values():
            assert alternate.startswith(SITE + "/"), alternate
            target = pages[alternate.removeprefix(SITE)]
            assert target.alternates == page.alternates, alternate
        for url in page.links:
            parts = urlsplit(url)
            if parts.scheme:
                assert parts.scheme == "https" and parts.netloc in allowed_external, url
                if url.startswith(REPO + "/"):
                    upstream.add(url)
                continue
            assert not parts.netloc and not parts.query, url
            target = parts.path or route
            if target in pages:
                assert not parts.fragment or unquote(parts.fragment) in pages[target].ids, url
            else:
                home = "/pt-br/" if page.lang == "pt-BR" else "/"
                assert target == home and static_path(site, target).is_file(), url

    for route in ("/docs/", "/pt-br/docs/"):
        visited = set()
        remaining = deque([route])
        while remaining:
            current = remaining.popleft()
            if current not in visited:
                visited.add(current)
                remaining.extend(url for url in pages[current].links if url.startswith(route))
        unreachable = {url for url in pages if url.startswith(route)} - visited
        assert not unreachable, unreachable
    return upstream


def check_upstream(urls, repository, source_ref):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repository), *args], text=True)

    tracked = set(git("ls-tree", "-r", "--name-only", source_ref).splitlines())

    @lru_cache
    def contents(path):
        return git("show", f"{source_ref}:{path}").splitlines()

    for url in sorted(urls):
        relative = url.removeprefix(REPO + "/")
        kind, branch, raw_path = relative.split("/", 2)
        path = urlsplit(raw_path)
        assert branch == "main", url
        if kind == "tree":
            assert any(name.startswith(path.path.rstrip("/") + "/") for name in tracked), url
        else:
            assert kind == "blob" and path.path in tracked, url
        if path.fragment.startswith("L") and path.fragment[1:].isdigit():
            assert int(path.fragment[1:]) <= len(contents(path.path)), url
        elif path.fragment:
            headings = (
                re.sub(r"[^\w -]", "", line.lstrip("# ").lower()).replace(" ", "-")
                for line in contents(path.path)
                if line.startswith("#")
            )
            assert path.fragment in headings, url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT.parent.parent / "docs")
    parser.add_argument("--site", type=Path, help="Published site root, if separate from the handbook output")
    parser.add_argument("--source-repo", type=Path, help="Optional local Helseark Git clone for checking upstream paths")
    parser.add_argument("--source-ref", default="origin/main")
    args = parser.parse_args()
    site = args.site or args.output
    pages = load_pages(args.output, site)
    upstream = check_links(pages, site)
    diagrams = sum(len(page.diagrams) for page in pages.values())
    summary = f"{len(pages)} pages and {diagrams} accessible diagrams checked"
    if args.source_repo:
        check_upstream(upstream, args.source_repo, args.source_ref)
        summary += f", {len(upstream)} repository links checked at {args.source_ref}"
    print(summary)


if __name__ == "__main__":
    main()
