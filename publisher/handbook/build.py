"""Render the bilingual Helseark handbook with the Python standard library."""

import argparse
import sys
from html import escape
from pathlib import Path
import re

import en
import pt_br


ROOT = Path(__file__).resolve().parent
SITE = "https://helseark.com"
REPO = "https://github.com/ricardocabral/helseark"
EDITIONS = (en, pt_br)
SECTIONS = {
    "tutorials": ("first-record", "validate-example"),
    "how-to": ("install", "import-report", "review-draft", "query-records", "correct-record", "review-coding"),
    "reference": ("files-and-schemas", "portable-tools", "fhir-model", "terminology", "experimental-cli"),
    "explanation": ("evidence-and-review", "privacy"),
}
FIRST_RECORD = "tutorials/first-record"
ICONS = {
    "tutorials": "M3 4h18v16H3z M7 9l3 3-3 3 M13 15h4",
    "how-to": "M5 6l1.5 1.5L9 5 M5 12l1.5 1.5L9 11 M5 18l1.5 1.5L9 17 M12 6h7 M12 12h7 M12 18h7",
    "reference": "M4 5h5a3 3 0 0 1 3 3v13a3 3 0 0 0-3-3H4z M12 8a3 3 0 0 1 3-3h5v13h-5a3 3 0 0 0-3 3",
    "explanation": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M15.5 8.5l-2 5-5 2 2-5z",
}


def route(edition, slug=""):
    return f"{edition.PREFIX}{slug}/" if slug else edition.PREFIX


def repo_path(path):
    # Explicit syntax keeps public links auditable and preserves GitHub’s file anchors.
    return f"{REPO}/{path}"


def resolve_links(body, edition):
    body = re.sub(r'href="doc:([^"]*)"', lambda m: f'href="{route(edition, m[1])}"', body)
    return re.sub(r'href="repo:([^"]+)"', lambda m: f'href="{repo_path(m[1])}"', body)


def link(href, title, current=False):
    marker = ' aria-current="page"' if current else ""
    return f'<a href="{escape(href, quote=True)}"{marker}>{escape(title)}</a>'


def flow_boxes(stages):
    parts = []
    for index, stage in enumerate(stages):
        y = 4 + 48 * index
        if index:
            parts.append(f'<path d="M160 {y - 13}v11m-4-4 4 4 4-4" class="diagram-arrow"/>')
        parts.append(
            f'<rect x="2" y="{y}" width="316" height="34" rx="6"/>'
            f'<text x="160" y="{y + 22}">{escape(stage)}</text>'
        )
    return 48 * len(stages) - 6, "".join(parts)


def quantity_boxes(rows):
    parts = []
    for index, (source, target) in enumerate(rows):
        y = 4 + 40 * index
        parts.append(f"""
    <rect x="2" y="{y}" width="80" height="32" rx="6"/>
    <text class="diagram-code" x="42" y="{y + 21}">{escape(source)}</text>
    <path class="diagram-arrow" d="M91 {y + 16}h24m-5-5 5 5-5 5"/>
    <rect x="124" y="{y}" width="194" height="32" rx="6"/>
    <text class="diagram-code" x="221" y="{y + 21}">{escape(target)}</text>""")
    return 40 * len(rows), "".join(parts)


def diagram(edition, name):
    title, caption, stages = edition.DIAGRAMS[name]
    height, boxes = quantity_boxes(stages) if name == "quantity" else flow_boxes(stages)
    return f"""
<figure class="handbook-diagram">
  <svg viewBox="0 0 320 {height}" width="320" height="{height}" role="img"
       aria-labelledby="diagram-{name}-title diagram-{name}-description">
    <title id="diagram-{name}-title">{escape(title)}</title>
    <desc id="diagram-{name}-description">{escape(caption)}</desc>
    {boxes.strip()}
  </svg>
  <figcaption aria-hidden="true">{escape(caption)}</figcaption>
</figure>"""


def overview(edition):
    cards = []
    for section, articles in SECTIONS.items():
        title, summary = edition.SECTIONS[section]
        links = "".join(
            f"<li>{link(route(edition, f'{section}/{article}'), edition.ARTICLES[article][0])}</li>"
            for article in articles
            if article != "experimental-cli"
        )
        cards.append(f"""
<section class="handbook-card">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[section]}"/></svg>
  <h2>{link(route(edition, section), title)} <span aria-hidden="true">→</span></h2>
  <p>{escape(summary)}</p>
  <ul>{links}</ul>
</section>""")
    return f"""
<div class="handbook-hero">
  <div>
    <h1>{escape(edition.HANDBOOK)}</h1>
    <p class="handbook-lead">{escape(edition.DESCRIPTION)}</p>
  </div>
  <div class="handbook-start">
    <h2>{escape(edition.START)}</h2>
    <p>{escape(edition.START_DESCRIPTION)}</p>
    <a class="primary" href="{route(edition, FIRST_RECORD)}">
      {escape(edition.ARTICLES["first-record"][0])} <span aria-hidden="true">→</span>
    </a>
  </div>
</div>
<div class="handbook-cards">{''.join(cards)}</div>
"""


def section_index(edition, section):
    title, intro = edition.SECTIONS[section]
    items = []
    for key in SECTIONS[section]:
        article_title, summary, _ = edition.ARTICLES[key]
        items.append(f"""
<li>
  <h2>{link(route(edition, f'{section}/{key}'), article_title)}</h2>
  <p>{escape(summary)}</p>
</li>""")
    return f"""
<h1>{escape(title)}</h1>
<p class="handbook-lead">{escape(intro)}</p>
<ul class="handbook-entries">{''.join(items)}</ul>
"""


def article_page(edition, key):
    title, intro, body = edition.ARTICLES[key]
    body = re.sub(r"\{\{([\w-]+)\}\}", lambda m: diagram(edition, m[1]), body)
    return f"""
<h1>{escape(title)}</h1>
<p class="handbook-lead">{escape(intro)}</p>
{resolve_links(body, edition)}
"""


def article_layout(edition, section, slug, content):
    nav = []
    for group, articles in SECTIONS.items():
        nav.append(f"<li>{link(route(edition, group), edition.SECTIONS[group][0], slug == group)}")
        if group == section:
            items = "".join(
                f"<li>{link(route(edition, f'{group}/{key}'), edition.ARTICLES[key][0], slug == f'{group}/{key}')}</li>"
                for key in articles
            )
            nav.append(f"<ul>{items}</ul>")
        nav.append("</li>")
    crumbs = f"<li>{link(route(edition), edition.HANDBOOK)}</li>"
    if section != slug:
        crumbs += f"<li>{link(route(edition, section), edition.SECTIONS[section][0])}</li>"
    return f"""
<nav class="handbook-breadcrumb" aria-label="{edition.BREADCRUMB}">
  <ul>{crumbs}</ul>
</nav>
<div class="handbook-layout">
  <article class="handbook-article">{content}</article>
  <nav class="handbook-sidebar" aria-label="{edition.DOC_NAV}">
    <ul>{''.join(nav)}</ul>
  </nav>
</div>
"""


def page(edition, slug, title, description, content):
    alternate = pt_br if edition is en else en
    canonical = SITE + route(edition, slug)
    title = escape(f"{title} · Helseark", quote=True)
    description = escape(description, quote=True)
    return f"""<!doctype html>
<html lang="{edition.LANG}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <meta name="referrer" content="no-referrer">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en" href="{SITE}{route(en, slug)}">
  <link rel="alternate" hreflang="pt-BR" href="{SITE}{route(pt_br, slug)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Helseark">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE}/assets/helseark-social-light.png">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon/favicon.svg">
  <link rel="stylesheet" href="/site.css">
  <link rel="stylesheet" href="/docs/assets/handbook.css">
</head>
<body class="handbook">
  <a class="handbook-skip" href="#content">{edition.SKIP}</a>
  <header>
    <a class="brand" href="{edition.HOME}"><img src="/assets/helseark-horizontal-color.svg" width="172" height="43" alt="Helseark"></a>
    <nav class="handbook-header-nav" aria-label="{edition.MAIN_NAV}">
      {link(route(edition), edition.HANDBOOK, not slug)}
      <a href="{route(alternate, slug)}" lang="{alternate.LANG}" hreflang="{alternate.LANG}">{alternate.LANG_NAME}</a>
    </nav>
  </header>
  <main id="content" tabindex="-1">{content}</main>
  <footer>
    {link(f"{REPO}/blob/main/SUPPORT.md", edition.SUPPORT)}
    {link(f"{REPO}/blob/main/SECURITY.md", edition.SECURITY)}
    {link(f"{REPO}/blob/main/LICENSE", edition.LICENSE)}
    {link(REPO, "GitHub")}
  </footer>
</body>
</html>
"""


def all_pages():
    article_keys = {key for articles in SECTIONS.values() for key in articles}
    for edition in EDITIONS:
        if edition.ARTICLES.keys() != article_keys or edition.SECTIONS.keys() != SECTIONS.keys():
            raise ValueError(f"Check the article and section inventory for {edition.LANG}")
        yield route(edition), page(edition, "", edition.HANDBOOK, edition.DESCRIPTION, overview(edition))
        for section, articles in SECTIONS.items():
            title, intro = edition.SECTIONS[section]
            yield route(edition, section), page(
                edition, section, title, intro,
                article_layout(edition, section, section, section_index(edition, section)),
            )
            for key in articles:
                slug = f"{section}/{key}"
                title, intro, _ = edition.ARTICLES[key]
                yield route(edition, slug), page(
                    edition, slug, title, intro,
                    article_layout(edition, section, slug, article_page(edition, key)),
                )


def build(output):
    # Only write managed files. The surrounding site and its assets have a separate publisher.
    pages = dict(all_pages())
    for url, html in pages.items():
        path = output / url.strip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8", newline="\n")
    css = output / "docs" / "assets" / "handbook.css"
    css.parent.mkdir(parents=True, exist_ok=True)
    css.write_text((ROOT / "handbook.css").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    return len(pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT.parent.parent / "docs")
    parser.add_argument("--list-urls", action="store_true", help="Print canonical page URLs without writing files")
    args = parser.parse_args()
    if args.list_urls:
        sys.stdout.writelines(f"{SITE}{url}\n" for url, _ in all_pages())
    else:
        print(f"Built {build(args.output)} handbook pages in {args.output}")


if __name__ == "__main__":
    main()
