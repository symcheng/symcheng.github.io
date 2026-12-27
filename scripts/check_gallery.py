"""Check the gallery against published pages, then exercise its local viewer."""
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

COLLECTIONS = {"landscapes", "research", "papers", "lectures", "films", "essays"}


class Pictures(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.folder = path.parent
        self.images = set()
        self.links = set()
        self.filters = set()
        self.art = {}
        self.sources = {}
        self.collection = self.large = self.thumbnail = None
        self.feed(path.read_text())
        self.close()

    def target(self, url):
        return (self.folder / unquote(urlsplit(url).path)).resolve()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        classes = attrs.get("class", "").split()
        if tag == "button" and "data-collection" in attrs:
            self.filters.add(attrs["data-collection"])
        if tag == "a" and "href" in attrs:
            self.links.add(attrs["href"])
        if tag == "figure" and "gallery-item" in classes:
            self.collection = attrs["data-collection"]
        if tag == "a" and "gallery-art" in classes:
            self.large = self.target(attrs["href"])
        if tag == "a" and "gallery-source" in classes:
            assert self.thumbnail and self.thumbnail not in self.sources
            self.sources[self.thumbnail] = self.target(attrs["href"])
        if tag not in ("img", "video"):
            return
        ref = attrs.get("src" if tag == "img" else "poster")
        if ref:
            image = self.target(ref)
            self.images.add(image)
            if self.large:
                assert image not in self.art, f"Duplicate gallery image: {image}"
                self.art[image] = (self.collection, self.large)
                self.thumbnail = image

    def handle_endtag(self, tag):
        if tag == "a":
            self.large = None
        if tag == "figure":
            self.collection = self.thumbnail = None


def check_catalog(public):
    public = public.resolve()
    gallery = public / "gallery/index.html"
    # The five homepage avatars and the brand mark are outside the gallery.
    pages = {path: Pictures(path).images for path in public.rglob("*.html") if path != gallery}
    career = public / "assets/career"
    assert sum(image.parent == career for image in pages[public / "index.html"]) == 5
    expected = {image for image in set().union(*pages.values())
                if image != public / "assets/mark.svg" and not image.is_relative_to(career)}
    catalog = Pictures(gallery)
    assert catalog.filters == COLLECTIONS | {"all"}, catalog.filters
    assert not any(image.is_relative_to(career) for image in catalog.images)
    for href in catalog.links:
        assert not catalog.target(href).is_relative_to(career), href
        assert not unquote(urlsplit(href).fragment).startswith("career-"), href
    art = catalog.art
    assert expected == art.keys(), ("Missing", expected - art.keys(), "Extra", art.keys() - expected)
    assert {image.name for image, (group, _) in art.items() if group == "landscapes"} == {
        "yanqi-day.webp", "yanqi-night.webp"}
    for image, (collection, large) in art.items():
        source = catalog.sources.get(image)
        assert source in pages and image in pages[source], f"Gallery source does not show {image}: {source}"
        folder = image.parent.name
        if folder == "features":
            group = "landscapes" if image.stem.startswith("yanqi-") else "research"
        else:
            group = {"publications": "papers", "posters": "films"}.get(folder, folder)
        assert collection == group, (image, collection, group)
        target = image.parent / "full" / image.name if group == "papers" else image
        assert large == target and large.is_file(), (image, large, target)
    print(f"PASS: {len(art)} distinct gallery images match the site and their full-size originals.")


def check_viewer(page, base):
    url = urljoin(base, "gallery/index.html")
    page.set_viewport_size({"width": 1280, "height": 820})
    page.goto(url)
    buttons = ".gallery-filters button[data-collection]"
    items = page.locator("figure.gallery-item[data-collection]")
    visible = page.locator("figure.gallery-item:visible")
    groups = items.evaluate_all("els => els.map(el => el.dataset.collection)")
    assert set(groups) == COLLECTIONS
    filters = [*sorted(set(groups)), "all"]
    assert page.locator(buttons).count() == len(filters)

    def check_selection(group):
        assert page.locator(buttons + '[aria-pressed="true"]').get_attribute("data-collection") == group
        assert page.locator(buttons + '[aria-pressed="false"]').count() == len(filters) - 1
        selected = visible.evaluate_all("els => els.map(el => el.dataset.collection)")
        assert selected == [g for g in groups if group == "all" or g == group], (group, selected)
        assert parse_qs(urlsplit(page.url).query).get("collection", ["all"]) == [group]

    check_selection("all")
    for group in filters:
        page.locator(f'{buttons}[data-collection="{group}"]').click()
        check_selection(group)

    page.goto(url + "?collection=career&lang=zh&theme=light")
    check_selection("all")
    assert parse_qs(urlsplit(page.url).query, keep_blank_values=True) == {"lang": ["zh"], "theme": ["light"]}
    assert page.locator('html[lang="zh-CN"][data-theme="light"]').count() == 1
    assert page.locator('[data-collection="career"], [src*="assets/career/"], '
                        '[href*="assets/career/"], [href*="#career-"]').count() == 0

    def captions():
        rows = items.evaluate_all("""els => els.map(el => [
            el.querySelector('a.gallery-art[href]').href,
            el.querySelector('figcaption h2 a.gallery-source[href]').textContent.trim(),
            el.querySelector('figcaption p').textContent.trim(),
            el.querySelector('figcaption h2 a.gallery-source[href]').href
        ])""")
        assert all(all(row) for row in rows)
        return rows

    dialog = page.locator("dialog.gallery-view")
    link = visible.first.locator("a.gallery-art")

    def check_image(row):
        href, title, caption, source = row
        assert dialog.is_visible()
        image = dialog.locator("img")
        image.evaluate("img => img.decode()")
        assert image.evaluate("img => img.currentSrc") == href
        assert dialog.locator("a.gallery-source").evaluate("a => a.href") == source
        text = dialog.inner_text()
        assert title in text and caption in text, (href, text)

    page.goto(url + "?collection=papers")
    check_selection("papers")
    assert page.locator("html").get_attribute("lang") == "en"
    english = captions()
    papers = [row for group, row in zip(groups, english) if group == "papers"]
    link.press("Enter")
    check_image(papers[0])
    page.keyboard.press("ArrowRight")
    check_image(papers[1])
    page.keyboard.press("ArrowLeft")
    check_image(papers[0])
    page.keyboard.press("ArrowLeft")
    check_image(papers[-1])
    page.keyboard.press("ArrowRight")
    check_image(papers[0])
    page.keyboard.press("Escape")
    assert dialog.is_hidden() and link.evaluate("a => a === document.activeElement")

    page.set_viewport_size({"width": 375, "height": 810})
    page.locator(".language-toggle").click()
    check_selection("papers")
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    chinese = captions()
    assert all(en[2] != zh[2] for en, zh in zip(english, chinese)), "Untranslated gallery caption"
    page.locator(f'{buttons}[data-collection="landscapes"]').click()
    check_selection("landscapes")
    landscapes = [row for group, row in zip(groups, chinese) if group == "landscapes"]
    assert [(urlsplit(image).path.rsplit("/", 1)[-1], title, parse_qs(urlsplit(source).query).get("theme"))
            for image, title, _, source in landscapes] == [
        ("yanqi-night.webp", "山窗推演", ["dark"]),
        ("yanqi-day.webp", "山窗晨光", ["light"]),
    ]
    link.focus()
    link.click()
    check_image(landscapes[0])
    dialog.locator(".gallery-next").click()
    check_image(landscapes[1])
    dialog.locator(".gallery-prev").click()
    check_image(landscapes[0])
    dialog.locator(".gallery-close").click()
    assert dialog.is_hidden() and link.evaluate("a => a === document.activeElement")
    page.locator(".language-toggle").click()
    assert page.locator('html[lang="en"][data-theme="dark"]').count() == 1
    print("PASS: gallery filters, deep link, bilingual captions, large images and keyboard focus.")
