"""Build the handbook and verify the published pages and their shared sitemap."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "docs"
BASE = "https://helseark.com"
SITEMAP = PUBLIC / "sitemap.xml"
HOMES = {"en": BASE + "/", "pt-BR": BASE + "/pt-br/"}


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.language = None
        self.canonicals = []
        self.alternates = {}
        self.targets = []
        self.ids = set()
        self.headings = 0
        self.feed(file.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "html":
            self.language = attrs.get("lang")
        if tag == "h1":
            self.headings += 1
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(f"Duplicate id {attrs['id']}")
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        if tag == "link" and attrs.get("rel") == "alternate" and "hreflang" in attrs:
            if attrs["hreflang"] in self.alternates:
                raise ValueError(f"Duplicate hreflang {attrs['hreflang']}")
            self.alternates[attrs["hreflang"]] = attrs["href"]
        if tag == "meta" and attrs.get("property") == "og:image":
            self.targets.append(attrs["content"])
        self.targets.extend(attrs[key] for key in ("href", "src") if key in attrs)


def validate(pages):
    """Check both directions of language links, including in-page fragments."""
    for lang, home in HOMES.items():
        page = pages[home]
        if page.language != lang or page.alternates != {**HOMES, "x-default": HOMES["en"]}:
            raise ValueError(f"Incorrect homepage language or alternates for {home}")
    for url, page in pages.items():
        if page.canonicals != [url] or page.headings != 1:
            raise ValueError(f"{url} needs one matching canonical and one h1")
        if page.language not in ("pt-BR", "en") or page.alternates.get(page.language) != url:
            raise ValueError(f"{url} must link to itself in its own language")
        for lang in ("pt-BR", "en"):
            other = pages.get(page.alternates.get(lang))
            if not other or other.language != lang or other.alternates.get(page.language) != url:
                raise ValueError(f"{url} has an invalid alternate for {lang}")
        for ref in page.targets:
            target = urlsplit(urljoin(url, ref))
            if target.scheme != "https":
                raise ValueError(f"{url} uses an insecure link to {ref}")
            if target.netloc != "helseark.com":
                continue
            dest = BASE + target.path
            if dest in pages:
                if target.fragment and unquote(target.fragment) not in pages[dest].ids:
                    raise ValueError(f"{url} has a broken anchor to {ref}")
            elif not (PUBLIC / unquote(target.path).lstrip("/")).is_file():
                raise ValueError(f"{url} has a broken link to {ref}")


def sitemap(pages):
    root = ET.Element("urlset", {
        "xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "xmlns:xhtml": "http://www.w3.org/1999/xhtml",
    })
    for url, page in sorted(pages.items()):
        entry = ET.SubElement(root, "url")
        ET.SubElement(entry, "loc").text = url
        for lang, href in page.alternates.items():
            ET.SubElement(entry, "xhtml:link", rel="alternate", hreflang=lang, href=href)
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check existing output without writing")
    args = parser.parse_args()
    command = [sys.executable, "-B", str(ROOT / "publisher/handbook/build.py")]
    if not args.check:
        subprocess.run(command + ["--output", str(PUBLIC)], check=True)
    subprocess.run([sys.executable, "-B", str(ROOT / "publisher/handbook/check.py")], check=True)
    expected = set(HOMES.values())
    expected.update(subprocess.check_output(command + ["--list-urls"], text=True).splitlines())
    # Keep the previous English URL reachable, but out of the sitemap.
    redirect = PUBLIC / "en.html"
    if Page(redirect).canonicals != [HOMES["en"]]:
        raise ValueError("The former English homepage must point to the root")
    pages = {
        BASE + "/" + file.relative_to(PUBLIC).as_posix().removesuffix("index.html"): Page(file)
        for file in PUBLIC.rglob("*.html")
        if file != redirect
    }
    if pages.keys() != expected:
        raise ValueError(f"Missing or stale HTML pages: {pages.keys() ^ expected}")
    validate(pages)
    data = sitemap(pages)
    if args.check:
        if SITEMAP.read_bytes() != data:
            raise ValueError("Rebuild sitemap.xml with publisher/site.py")
    else:
        SITEMAP.write_bytes(data)
    print(f"Checked {len(pages)} pages and {sum(len(p.targets) for p in pages.values())} link targets")


if __name__ == "__main__":
    main()
