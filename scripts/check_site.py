"""Dependency-free checks for static files and internal navigation."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from check_gallery import check_catalog

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "dist"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.references = []
        self.links = []
        self.headings = 0

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "html":
            assert attrs.get("lang") == "en" and attrs.get("data-theme") == "dark"
        assert tag not in ("iframe", "embed", "object"), "Only local media players are supported"
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a":
            self.links.append(attrs)
        if tag == "h1":
            self.headings += 1
        for name in ("src", "href", "poster"):
            if attrs.get(name):
                parsed = urlsplit(attrs[name])
                if name != "href" or tag != "a":
                    assert not (parsed.scheme or parsed.netloc), f"External resource: {attrs[name]}"
                self.references.append(attrs[name])
        if tag == "img":
            assert "alt" in attrs, "Image missing alt text"
        if "data-en" in attrs:
            assert attrs.get("data-zh"), "Missing Chinese translation"


pages = {}
for path in PUBLIC.rglob("*.html"):
    page = Page()
    page.feed(path.read_text())
    assert page.headings == 1, f"Expected one primary heading: {path}"
    assert len(page.ids) == len(set(page.ids)), f"Duplicate element IDs: {path}"
    pages[path.resolve()] = page

references = 0
for path, page in pages.items():
    for reference in page.references:
        references += 1
        parsed = urlsplit(reference)
        if parsed.scheme or parsed.netloc:
            scholarly = {"www.bimsa.cn", "www.cpsjournals.cn", "www.mathjobs.org", "github.com",
                         "doi.org", "arxiv.org", "orcid.org"}
            assert parsed.scheme == "mailto" or (
                parsed.scheme == "https" and parsed.hostname in scholarly), f"Review destination: {reference}"
            continue
        target = path
        if parsed.path:
            assert not parsed.path.startswith("/"), f"Root-relative URL breaks project Pages: {reference}"
            target = (path.parent / unquote(parsed.path)).resolve()
            assert not target.is_dir(), f"Link targets a directory instead of a page: {reference} in {path}"
            assert target.is_relative_to(PUBLIC.resolve()) and target.is_file(), f"Missing local asset: {reference} in {path}. For films, see README.md."
        if parsed.fragment:
            assert target in pages and parsed.fragment in pages[target].ids, f"Missing anchor: {reference} in {path}"

for font in re.findall(r"url\(['\"]?([^'\")]+)", (PUBLIC / "styles.css").read_text()):
    assert (PUBLIC / font).is_file(), f"Missing CSS asset: {font}"

home = pages[(PUBLIC / "index.html").resolve()]
home_refs = set(home.references)
assert "teaching" in home.ids and "grants" not in home.ids
assert home.ids.index("highlights") < home.ids.index("about") < home.ids.index("blog")
more_links = {a["href"] for a in home.links if "more" in a.get("class", "").split()}
assert {"blog/index.html?type=paper", "blog/index.html"} <= more_links
assert {"teaching/index.html", "teaching/index.html#archive"} <= home_refs

papers = json.loads((ROOT / "content/publications.json").read_text())
# Count research once while preserving the journal/accepted paper and arXiv links.
titles = [paper["title"].casefold() for paper in papers]
assert len(set(titles)) == len(titles), "Duplicate paper title"
archive = (PUBLIC / "publications/index.html").read_text()
links = [link for paper in papers for _, link in paper["links"]]
assert len(links) == len(set(links)), "Duplicate paper links"
assert all(re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", paper["date"]) for paper in papers), "Paper dates must be YYYY-MM or YYYY-MM-DD"
assert len(papers) == archive.count('class="publication"'), "Render publications after updating JSON"
dates = re.findall(r'<time\b[^>]*\bdatetime="([^"]+)"', archive)
assert dates == sorted((paper["date"] for paper in papers), reverse=True), "List all papers newest first"
assert 'type="search"' in archive and "data-filter=" not in archive and "result-count" not in archive
artwork = [p["art"] for p in sorted(papers, key=lambda p: p["date"], reverse=True)]
images = PUBLIC / "assets/publications"
for size in (images, images / "full"):
    paths = list(size.glob("*.webp"))
    assert {p.stem for p in paths} == set(artwork)
    assert len({hashlib.sha256(p.read_bytes()).digest() for p in paths}) == len(papers)
for path, subset in ((PUBLIC / "index.html", artwork[:6]), (PUBLIC / "publications/index.html", artwork)):
    page = pages[path.resolve()]
    assert [Path(a["href"]).stem for a in page.links if a.get("class") == "paper-art"] == subset
    assert all(any(ref.endswith(f"assets/publications/{name}.webp") for ref in page.references) for name in subset)
for paper in papers:
    assert paper["art_alt"].strip() and paper["art_alt_zh"].strip()
    assert "Song Cheng" in paper["authors"] or "程嵩" in paper["authors"]
    if paper["venue"] == "Preprint":
        assert len(paper["links"]) == 1 and paper["links"][0][0].startswith("arXiv:")
    if "preprint_date" in paper:
        assert "arxiv.org/abs/" in paper["links"][1][1]
    if "related_title" in paper:
        assert paper["related_title"] in archive and "Related preprint" in archive
    for _, link in paper["links"]:
        expected = 2 if link == paper["links"][0][1] else 1  # title also points to the primary URL
        assert archive.count(f'href="{link}"') == expected, f"Lost or repeated reference: {link}"
        assert urlsplit(link).scheme == "https", f"Invalid paper URL: {link}"

assert (PUBLIC / ".nojekyll").is_file()
posts = sorted((ROOT / "content/posts").glob("*.json"))
essay_art = set()
for post in posts:
    data = json.loads(post.read_text())
    article = (PUBLIC / "blog" / data["slug"] / "index.html").read_text()
    translated = data["translations"]["zh"]
    for key in ("title", "description", "category"):
        assert translated[key].strip(), f"Missing Chinese {key}: {post}"
    assert len(translated["sections"]) == len(data["sections"]), f"Incomplete translated sections: {post}"
    assert article.count('class="essay-figure"') == 1
    for section, chinese in zip(data["sections"], translated["sections"]):
        assert section["paragraphs"], f"Empty article section: {post}"
        assert ("figure" in section) == ("figure" in chinese)
        if "figure" in section:
            fig = section["figure"]
            assert 1 <= fig["after"] <= len(section["paragraphs"])
            assert all(s["figure"][k].strip() for s in (section, chinese) for k in ("alt", "caption"))
            assert f'assets/essays/{fig["file"]}' in article
            essay_art.add(fig["file"])
        for para in section["paragraphs"] + chinese["paragraphs"]:
            assert not re.search(r"[_^{}]", para), f"Untypeset math in {post}"
            for tag in ("sup", "sub"):
                assert para.count(f"<{tag}>") == para.count(f"</{tag}>")
        assert chinese["heading"].strip(), f"Missing translated heading: {post}"
        assert len(chinese["paragraphs"]) == len(section["paragraphs"]), f"Incomplete translated paragraphs: {post}"
        assert all(text.strip() for text in chinese["paragraphs"]), f"Empty translated paragraph: {post}"
    assert 'class="language-toggle"' in article, "Missing language control"
assert len(essay_art) == len(posts)
assert essay_art == {p.name for p in (PUBLIC / "assets/essays").glob("*.webp")}

lectures = json.loads((ROOT / "content/lectures.json").read_text())
resources = PUBLIC / "assets/lectures"
course = (PUBLIC / "teaching/index.html").read_text()
assert [a["number"] for a in lectures] == list(range(1, 13))
covers = set()
assert not (resources / "part1-lite.zip").exists(), "Remove the retired slides bundle from the public directory"
teaching = pages[(PUBLIC / "teaching/index.html").resolve()]
assert [a["href"] for a in teaching.links if "download" in a] == [
    "../assets/lectures/" + lesson["file"] for lesson in lectures]
for lesson in lectures:
    name = lesson["file"]
    assert name.startswith(f'L{lesson["number"]}_lite_') and name in course
    pdf = (resources / name).read_bytes()
    assert pdf.startswith(b"%PDF-") and hashlib.sha256(pdf).hexdigest() == lesson["sha256"]
    cover = f'{lesson["number"]:02d}.webp'
    assert f"lectures/{cover}" in course
    assert {f"assets/lectures/{name}", f"assets/lectures/{cover}"} <= home_refs
    covers.add(hashlib.sha256((resources / cover).read_bytes()).digest())
assert len(covers) == len(lectures)
films = json.loads((ROOT / "content/films.json").read_text())
blog = (PUBLIC / "blog/index.html").read_text()
assert "data-filter=" in blog and "result-count" in blog
articles = [json.loads(p.read_text()) for p in posts]
assert all(film.get("paper_url") for film in films), "Every video outside an essay must have a paper"
assert re.findall('data-filter="([^"]*)"', blog) == ["", "paper", "article"]
guides = list(films)
assert len(guides) >= 3 and len(articles) >= 3
assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", guide["edition_date"]) for guide in guides)
guides.sort(key=lambda guide: guide["edition_date"], reverse=True)
features = [a["href"] for a in home.links if "feature" in a.get("class", "").split()]
assert features == [f'blog/{item["slug"]}/index.html' for item in guides[:3] + articles[:3]]
slugs = {v["slug"] for v in films + articles}
clips = {v["file"] for v in films} | {v["video"]["file"] for v in articles}
assets = PUBLIC / "assets"
assert blog.count('class="blog-entry"') == len(slugs) == len(clips) == len(films) + len(posts)
assert slugs == {p.name for p in (PUBLIC / "blog").iterdir() if p.is_dir()}
assert slugs == {p.stem for p in (assets / "posters").glob("*.webp")}
assert clips == {p.name for p in (assets / "video").glob("*.mp4")}
assert {f'{v["slug"]}.zh.vtt' for v in films} == {p.name for p in (assets / "captions").glob("*.vtt")}
for v in films + articles:
    slug = v["slug"]
    filename = v["video"]["file"] if "video" in v else v["file"]
    html = (PUBLIC / "blog" / slug / "index.html").read_text()
    assert f'href="{slug}/index.html"' in blog and f'/posters/{slug}.webp' in blog
    assert html.count("<video ") == html.count("<source ") == 1 and f'video/{filename}"' in html
    assert f'poster="../../assets/posters/{slug}.webp"' in html
for film in films:
    slug = film["slug"]
    assert all(film[k] for k in ("title", "title_zh", "summary", "summary_zh", "category", "category_zh"))
    path = PUBLIC / "blog" / slug / "index.html"
    player = path.read_text()
    assert f'captions/{slug}.zh.vtt' in player and film["file"] == slug + ".mp4"
    if "paper_url" in film:
        assert film["paper_url"] in player
        if film["paper_url"] in links:
            assert f'href="../blog/{slug}/index.html"' in archive, f"No paper link to {slug}"
    if film.get("audio_lang") == "en":
        assert 'kind="subtitles"' in player and "In English" in player
    for url, en, zh in film.get("reading", []):
        assert en and zh and f'href="{url}"' in player and urlsplit(url).hostname == "arxiv.org"
    marks = [c[0] for c in film["chapters"]]
    assert marks == sorted(set(marks)) and 0 == marks[0] < marks[-1] < film["duration"]
    assert all(en and zh and f'data-seek="{t}"' in player for t, en, zh in film["chapters"])

for path in pages:
    html = path.read_text()
    assert "/Users/" not in html and "file:///" not in html and "localhost:" not in html
    assert not re.search(r'<(?:img|script|source|track) [^>]*src="https?://', html)
    if path != PUBLIC / "index.html":
        assert any(path == (referrer.parent / urlsplit(href).path).resolve()
                   for referrer, data in pages.items() if referrer != path
                   for href in data.references if not urlsplit(href).scheme), f"Orphan page: {path}"
check_catalog(PUBLIC)
print(f"PASS: {len(pages)} pages, {references} references, {len(papers)} illustrated publications, "
      f"{len(lectures)} unique covers and release PDFs, {len(posts)} bilingual essays, "
      f"{len(clips)} local videos and {sum(len(v.get('chapters', [])) for v in films)} chapter links.")
