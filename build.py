#!/usr/bin/env python3
import datetime, html, re, shutil, sys, tomllib, unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "docs"
SOURCE = ROOT / "articles.toml"
IMAGES = ROOT / "images"
ID_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
FORBIDDEN_TAG_CHARS = set("+/\\?#%|")
NEW_TAB = "target=\"_blank\" rel=\"noopener\""

def fail(message):
    sys.exit(f"Error: {message}")

def read_articles():
    with open(SOURCE, "rb") as file:
        articles = tomllib.load(file).get("article", [])
    if not articles:
        fail(f"no [[article]] block found in {SOURCE.name}")
    return articles

def load_articles():
    articles = read_articles()
    for number, article in enumerate(articles, 1):
        validate_article(number, article)
    check_unique_ids(articles)
    return sorted(articles, key=lambda article: article["date"], reverse=True)

def validate_article(number, article):
    check_required_fields(number, article)
    check_list_field(article, "tags")
    check_list_field(article, "links")
    check_list_field(article, "images")
    article["tags"] = normalize_tags(article)
    check_links(article)
    check_images(article)

def check_required_fields(number, article):
    if not article.get("title") or type(article.get("date")) is not datetime.date:
        fail(f"article #{number}: 'title' and 'date' (YYYY-MM-DD) are required")
    if not ID_PATTERN.fullmatch(str(article.get("id", ""))):
        fail(f"{article['title']}: 'id' is required (lowercase without accents, digits, hyphens)")

def check_list_field(article, field):
    values = article.get(field, [])
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        fail(f"{article['title']}: '{field}' must be a list of strings")

def check_unique_ids(articles):
    for identifier, occurrences in Counter(article["id"] for article in articles).items():
        if occurrences > 1:
            fail(f"'id' used more than once: {identifier}")

def normalize_tags(article):
    tags = {unicodedata.normalize("NFC", tag.strip().lower()) for tag in article.get("tags", []) if tag.strip()}
    for tag in tags:
        if tag in (".", "..") or FORBIDDEN_TAG_CHARS & set(tag):
            fail(f"{article['title']}: invalid tag {tag!r}")
    return sorted(tags)

def check_links(article):
    for url in article.get("links", []):
        if not url.startswith(("http://", "https://")) or not urlsplit(url).netloc:
            fail(f"{article['title']}: invalid link {url!r}")

def check_images(article):
    for image in article.get("images", []):
        if not is_site_image(image):
            fail(f"{article['title']}: image must be a relative path to a file in images/: {image}")

def is_site_image(image):
    resolved = (ROOT / image).resolve()
    return not Path(image).is_absolute() and resolved.is_relative_to(IMAGES) and resolved.is_file()

def tag_link(tag, label, attributes=""):
    return f'<a class="tag" href="/tag/{quote(tag)}"{attributes}>{html.escape(label)}</a>'

def card_tag(tag):
    return tag_link(tag, f"#{tag}")

def article_path(article):
    return f"a/{article['id']}/"

def permalink_title(article):
    return f'<a href="/{article_path(article)}">{html.escape(article["title"])}</a>'

def link_list(urls):
    entries = "".join(
        f'<li><a href="{html.escape(url)}" {NEW_TAB}>{html.escape(urlsplit(url).netloc)}</a></li>'
        for url in urls)
    return f"<ul>{entries}</ul>"

def full_content(article):
    parts = []
    if article.get("description"):
        parts.append(f'<p class="desc">{html.escape(article["description"].strip())}</p>')
    parts.extend(zoomable_image(article, image) for image in article.get("images", []))
    return parts

def zoomable_image(article, image):
    url = f"/{quote(image)}"
    return f'<a href="{url}" {NEW_TAB}><img src="{url}" alt="{html.escape(article["title"])}" loading="lazy"></a>'

def date_line(article, note):
    return f'<time datetime="{article["date"]:%Y-%m-%d}">{article["date"]:%d/%m/%Y}</time>{note}'

IMAGE_SHAPES = '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="1.5"/><path d="m21 15-5-5L5 21"/>'
DESCRIPTION_SHAPES = '<path d="M4 6h16M4 12h16M4 18h10"/>'

def icon(label, shapes):
    return f'<svg class="icon" viewBox="0 0 24 24" role="img" aria-label="{label}"><title>{label}</title>{shapes}</svg>'

def indicators(article):
    description = icon("Avec description", DESCRIPTION_SHAPES) if article.get("description") else ""
    image = icon("Avec image", IMAGE_SHAPES) if article.get("images") else ""
    return description + image

def listing_card(article):
    return card(article, permalink_title(article), date_note=indicators(article))

def card(article, title, content=(), date_note=""):
    parts = ['<article>',
             f'<h2>{title}</h2>',
             date_line(article, date_note),
             *content]
    if article.get("links"):
        parts.append(link_list(article["links"]))
    parts.append("".join(map(card_tag, article["tags"])))
    return "\n".join(parts) + "</article>"

PAGE = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{color-scheme:light dark}
body{font:17px/1.6 system-ui,sans-serif;max-width:42rem;margin:auto;padding:1.5rem}
header{margin-bottom:1.5rem}h1{margin:0}h1 a,h2 a{color:inherit;text-decoration:none}
header p{margin:0;opacity:.6}
#cloud{text-align:center;margin-bottom:2rem}#cloud h2{font-size:1rem;opacity:.6}
h2 a:hover{cursor:pointer;text-decoration:underline}
button{font:inherit;background:none;border:1px solid currentColor;border-radius:99px;color:inherit;cursor:pointer;padding:0 .5rem}
article{border-top:1px solid #8885;padding:1rem 0}
h2{margin:0;font-size:1.3rem}time{opacity:.6;font-size:.85rem}
.icon{width:.85rem;height:.85rem;margin-left:.5rem;vertical-align:-.1rem;opacity:.5;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.desc{white-space:pre-line}img{display:block;max-width:100%;margin-top:1rem;border-radius:8px}
.tag{color:inherit;text-decoration:none;font-size:.85rem;opacity:.8;border:1px solid transparent;border-radius:99px;padding:0 .5rem}
#cloud .tag{opacity:1}
.tag[aria-current=page]{border-color:currentColor;font-weight:600}
#back{margin-bottom:1.5rem}
</style></head><body>
<header><h1><a href="/">LFI News</a></h1>
<p>Revue de presse sur La France Insoumise.</p></header>
__BODY__
</body></html>
"""

LIST_BODY = """<nav id="cloud" aria-labelledby="cloud-title"><h2 id="cloud-title">Tags</h2>__CLOUD__</nav>
<main>__CARDS__</main>"""

ARTICLE_BODY = """<nav id="back"><a href="/">Tous les articles</a></nav>
<main>__CARD__</main>
<button id="copy">Copier le lien</button> <span id="status" role="status"></span>
<script>
document.getElementById("copy").addEventListener("click", async () => {
  const status = document.getElementById("status");
  try {
    await navigator.clipboard.writeText(location.href);
    status.textContent = "Lien copié";
  } catch {
    status.textContent = "Échec de la copie";
  }
});
</script>"""

def page(title, body):
    return PAGE.replace("__TITLE__", html.escape(title)).replace("__BODY__", body)

def cloud_tag(tag, count, top_count, current_tag):
    size = 0.9 + 1.1 * (count - 1) / max(top_count - 1, 1)
    current = ' aria-current="page"' if tag == current_tag else ""
    return tag_link(tag, tag, f' style="font-size:{size:.2f}rem"{current}')

def tag_cloud(tag_counts, current_tag):
    top_count = max(tag_counts.values(), default=1)
    return " ".join(
        cloud_tag(tag, count, top_count, current_tag)
        for tag, count in sorted(tag_counts.items()) if count > 1)

def list_page(articles, tag_counts, current_tag=None):
    cards = "\n".join(map(listing_card, articles))
    return page("La France Insoumise", LIST_BODY.replace("__CLOUD__", tag_cloud(tag_counts, current_tag)).replace("__CARDS__", cards))

def article_page(article):
    body = ARTICLE_BODY.replace("__CARD__", card(article, html.escape(article["title"]), full_content(article)))
    return page(f"{article['title']} – LFI", body)

def write(relative_path, content):
    target = DIST / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

def reset_dist():
    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir()
    if IMAGES.is_dir():
        shutil.copytree(IMAGES, DIST / "images")

def write_home_pages(articles, tag_counts):
    listing = list_page(articles, tag_counts)
    for path in ["index.html", "404.html"]:
        write(path, listing)

def write_tag_pages(articles, tag_counts):
    for tag in tag_counts:
        tagged = [article for article in articles if tag in article["tags"]]
        write(f"tag/{tag}/index.html", list_page(tagged, tag_counts, tag))

def write_article_pages(articles):
    for article in articles:
        write(f"{article_path(article)}index.html", article_page(article))

def main():
    articles = load_articles()
    tag_counts = Counter(tag for article in articles for tag in article["tags"])
    reset_dist()
    write_home_pages(articles, tag_counts)
    write_tag_pages(articles, tag_counts)
    write_article_pages(articles)
    print(f"{len(articles)} articles, {len(tag_counts)} tags -> dist/")

if __name__ == "__main__":
    main()
