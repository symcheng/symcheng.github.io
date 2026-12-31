"""Integration tests against scripts/preview.py. Playwright is a test-only dependency."""
import argparse
from time import sleep
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

from check_gallery import check_viewer
from layout import PUBLIC, load
from render_blog import library
from render_publications import PAPERS

WIDTHS = (320, 375, 390, 680, 768, 800, 801, 920, 1024, 1280, 1440)


def check_lecture_links(covers, lang):
    links = covers.evaluate_all("""links => links.map(a => [
        a.getAttribute('href'),
        [...a.querySelectorAll('img')].map(img => img.getAttribute('src')),
        a.getAttribute('aria-label')
    ])""")
    lectures = load("lectures")
    assert len(links) == len(lectures) == 12
    for lesson, (href, images, label) in zip(lectures, links):
        assert href == f'assets/lectures/{lesson["file"]}'
        assert images == [f'assets/lectures/{lesson["number"]:02d}.webp']
        assert label and lesson["title" if lang == "en" else "title_zh"] in label, (lang, href, label)


def check_lecture_grid(covers, lang, width):
    positions = covers.evaluate_all("""links => links.map(a => {
        const box = a.getBoundingClientRect();
        return [Math.round(box.x), Math.round(box.y)];
    })""")
    columns = sorted({x for x, _ in positions})
    rows = sorted({y for _, y in positions})
    assert (len(rows), len(columns)) == (4, 3), (lang, width, positions)
    assert positions == [[x, y] for y in rows for x in columns], (lang, width, positions)


def check_career(page, lang, width):
    portraits = page.locator(".career .path li").evaluate_all("""rows => rows.map(row => {
        const img = row.querySelector('img.path-portrait');
        const box = img.getBoundingClientRect();
        const lines = ['.path-date', 'strong', '.path-place'].map(sel => row.querySelector(sel));
        const rects = lines.map(el => el.getBoundingClientRect());
        const [date, role, place] = rects;
        const overflow = lines.some(el => el.scrollWidth > el.clientWidth + 1);
        const aligned = rects.every(r => r.left >= box.right && Math.abs(r.left - date.left) <= 1);
        const stacked = date.bottom <= role.top + 1 && role.bottom <= place.top + 1;
        const offset = (box.top + box.bottom - date.top - place.bottom) / 2;
        return [row.id, lines[0].textContent.slice(0,4), img.getAttribute('src'), img.alt,
                box.width, overflow, aligned, stacked, offset];
    })""")
    expected = [("2010", 6), ("2014", 5), ("2019", 7), ("2020", 2), ("2025", 1)]
    assert len(portraits) == len(expected)
    for row, (year, number) in zip(portraits, expected):
        anchor, date, source, label, size, overflow, aligned, stacked, offset = row
        assert anchor == f"career-{year}" and date == year
        assert source == f"assets/career/{number}.webp", (year, source)
        assert label and ("程嵩" in label if lang == "zh-CN" else "Song Cheng" in label)
        assert 40 <= size <= 64 and not overflow, (lang, width, year, size, overflow)
        assert aligned and stacked and abs(offset) <= 1, (lang, width, year, aligned, stacked, offset)


def check_layout(page, base):
    total = 0
    articles = {v["slug"]: v["post"] for v in library() if v["kind"] == "article"}
    for path in sorted(PUBLIC.rglob("*.html")):
        url = urljoin(base, path.relative_to(PUBLIC).as_posix())
        response = page.goto(url)
        assert response.ok or response.status == 304, (url, response.status)
        page.evaluate("document.fonts.ready")
        assert page.locator("h1").count() == 1
        for lang in ["en", "zh-CN"]:
            assert page.locator("html").get_attribute("lang") == lang
            if path == PUBLIC / "index.html":
                covers = page.locator(".profile #teaching .lecture-covers a")
                check_lecture_links(covers, lang)
            if path.parent.name in articles:
                post = articles[path.parent.name]
                loaded = post if lang == "en" else post["translations"]["zh"]
                figure = next(s["figure"] for s in loaded["sections"] if "figure" in s)
                assert page.locator(".essay-figure img").get_attribute("alt") == figure["alt"]
                assert page.locator(".essay-figure figcaption").text_content() == figure["caption"]
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 830})
                size = page.evaluate("document.documentElement.scrollWidth")
                assert size <= width, (path, lang, width, size)
                if path == PUBLIC / "index.html":
                    check_lecture_grid(covers, lang, width)
                    check_career(page, lang, width)
                if path == PUBLIC / "publications/index.html":
                    space = page.locator('.search input').evaluate("""input => {
                        const font = getComputedStyle(input, '::placeholder');
                        const ctx = document.createElement('canvas').getContext('2d');
                        ctx.font = font.fontWeight + ' ' + font.fontSize + ' ' + font.fontFamily;
                        return input.clientWidth - ctx.measureText(input.placeholder).width;
                    }""")
                    assert space >= 20, ("Clipped search prompt", lang, width, space)
                total += 1
            page.locator(".language-toggle").click()
        # Changing loading can replace a pending image request. Wait for that
        # request to settle before calling decode(), including below the fold.
        page.evaluate("for (const img of document.images) img.loading = 'eager'")
        page.wait_for_function("[...document.images].every(img => img.complete)")
        broken = page.evaluate("""async () => {
            const failures = [];
            await Promise.all([...document.images].map(async img => {
                try { await img.decode(); }
                catch { failures.push(img.src); }
            }));
            return failures;
        }""")
        assert not broken, (path, broken)
    print(f"PASS: {total} page/language/width combinations, images decoded.")


def check_portrait(page, variant):
    visible = page.locator(".landscape img:visible")
    assert visible.count() == 1 and visible.get_attribute("class") == variant
    visible.evaluate("img => img.decode()")
    assert page.evaluate("""getComputedStyle(document.documentElement).getPropertyValue('--paper').trim()
        === document.querySelector('meta[name="theme-color"]').content""")


def check_highlight_playback(page, base, guides):
    frames = page.locator("#highlights .play-frame")
    videos = frames.locator("video")
    assert frames.count() == videos.count() == len(guides) == 3
    videos.evaluate_all("videos => videos.forEach(video => video.muted = true)")
    for index, guide in enumerate(guides):
        frames.nth(index).locator("button").click()
        page.wait_for_function("""index => [...document.querySelectorAll('#highlights .play-frame video')]
            .every((v, i) => i === index ? !v.paused && v.currentTime > .08 : v.paused)""", arg=index)
        assert videos.nth(index).evaluate("v => v.currentSrc") == urljoin(base, "assets/video/" + guide["file"])
    videos.last.evaluate("v => v.pause()")


def check_home_collections(page, base):
    videos = library()
    for section, kind, destination, selected in (
        ("#highlights", "paper", "blog/index.html?type=paper", "paper"),
        ("#blog", "article", "blog/index.html", ""),
    ):
        page.goto(base)
        cards = page.locator(f"{section} a.feature:visible")
        targets = cards.evaluate_all("cards => cards.map(a => a.getAttribute('href'))")
        expected = [item for item in videos if item["kind"] == kind]
        if kind == "paper":
            expected.sort(key=lambda item: item["edition_date"], reverse=True)
            check_highlight_playback(page, base, expected[:3])
        assert len(targets) == 3 and targets == [f'blog/{item["slug"]}/index.html' for item in expected[:3]]
        page.locator(f"{section} .more").click()
        page.wait_for_url(urljoin(base, destination))
        assert page.locator('[data-filter][aria-pressed="true"]').get_attribute("data-filter") == selected
        entries = page.locator(".blog-entry:visible").evaluate_all("els => els.map(el => el.dataset.key)")
        assert entries == [item["slug"] for item in videos if not selected or item["kind"] == selected]
    print("PASS: homepage guides play one at a time, essays, filtered and full blog navigation.")


def check_navigation(page, base):
    page.set_viewport_size({"width": 375, "height": 810})
    page.goto(base)
    assert page.locator("html").get_attribute("lang") == "en"
    assert page.locator("html").get_attribute("data-theme") == "dark"
    assert page.locator('a[href*="theme="]').count() == 0
    check_portrait(page, "night")
    teaching = page.locator(".profile #teaching")
    assert teaching.locator("h2").inner_text() == "Teaching"
    teaching.locator('a[href="teaching/index.html"]').click()
    page.wait_for_url("**/teaching/index.html")
    assert page.locator(".lecture").count() == 12
    page.goto(base)
    page.locator(".menu-toggle").click()
    assert page.locator(".navigation").is_visible()
    assert page.locator('.navigation a[href="#research"]').inner_text() == "Research Interest"
    assert page.locator("#research h2").inner_text() == "Research Interest"
    page.keyboard.press("Escape")
    assert not page.locator(".navigation").is_visible()
    page.locator(".language-toggle").click()
    page.locator(".theme-toggle").click()
    check_portrait(page, "day")
    assert teaching.locator("h2").inner_text() == "教学"
    assert teaching.locator('a[download], a[href*=".zip"]').count() == 0
    teaching.locator('a[href="teaching/index.html#archive"]').click()
    page.wait_for_url("**/teaching/index.html#archive")
    assert page.locator("#archive:target h2").inner_text() == "往期课程"
    page.goto(base)
    page.locator(".menu-toggle").click()
    page.locator(".navigation a", has_text="教学").click()
    page.wait_for_url("**/teaching/index.html*")
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    assert page.locator("html").get_attribute("data-theme") == "light"
    assert page.locator(".lecture").count() == 12
    assert all("?" not in u for u in page.locator("a[download]").evaluate_all("els=>els.map(el=>el.href)"))
    assert page.locator('.course-intro a[download], a[href*=".zip"]').count() == 0
    downloads = page.locator(".lecture [download]").all()
    lectures = load("lectures")
    assert len(downloads) == len(lectures) == 12
    for record, button in zip(lectures, downloads):
        # Chromium throttles bursts of downloads. Exercise one deliberate click at a time.
        sleep(0.24)
        with page.expect_download() as pdf:
            button.click()
        assert pdf.value.suggested_filename == record["file"]
        assert pdf.value.path().read_bytes() == (PUBLIC / "assets/lectures" / record["file"]).read_bytes()
    page.goto(base)
    assert page.locator("html").get_attribute("data-theme") == "light"
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    check_portrait(page, "day")
    page.locator(".theme-toggle").click()
    page.locator(".language-toggle").click()
    page.go_back()
    page.wait_for_function("document.documentElement.lang === 'en' && document.documentElement.dataset.theme === 'dark'")
    page.go_forward()
    assert page.locator('a[href*="theme=dark"]').count() == 0
    page.goto(urljoin(base, "?lang=zh&theme=light"))
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    assert page.locator(".landscape .day").is_visible()
    page.goto(base)
    assert page.locator("html").get_attribute("lang") == "en"
    assert page.locator(".landscape .night").is_visible()
    print("PASS: mobile navigation, teaching links, preferences, history and 12 individual PDF downloads.")


def check_artwork(page, base):
    dialog = page.locator("dialog.art-view")
    for path, width, records, language in (
        ("", 1440, PAPERS[:6], "en"),
        ("publications/index.html", 320, PAPERS, "zh"),
    ):
        page.set_viewport_size({"width": width, "height": 730})
        page.goto(urljoin(base, path) + "?lang=" + language)
        links = page.locator(".paper-art")
        assert links.count() == len(records)
        assert not page.evaluate("""performance.getEntriesByType('resource')
            .some(r => r.name.includes('/publications/full/'))""")
        for i, paper in enumerate(records):
            link = links.nth(i)
            link.focus()
            link.press("Enter")
            assert dialog.is_visible()
            expected = paper.get("title_zh", paper["title"]) if language == "zh" else paper["title"]
            assert dialog.locator("#art-title").text_content() == expected
            assert dialog.locator("figcaption").inner_text() == paper["art_alt_zh" if language == "zh" else "art_alt"]
            image = dialog.locator("img")
            image.evaluate("img => img.decode()")
            assert image.get_attribute("src") == urljoin(base, f'assets/publications/full/{paper["art"]}.webp')
            assert image.evaluate("img => img.naturalWidth === 1152 && img.naturalHeight === 768")
            assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth && el.offsetWidth <= innerWidth")
            if i % 2:
                dialog.locator("button").click()
            else:
                page.keyboard.press("Escape")
            assert not dialog.is_visible() and link.evaluate("a => a === document.activeElement")
    print("PASS: all paper illustrations, deferred large images, bilingual captions and keyboard focus.")


def check_filters(page, base):
    archive = urljoin(base, "publications/index.html")
    page.goto(archive)
    assert page.locator('a[rel="me"]').get_attribute("href") == "https://orcid.org/0000-0002-7652-9344"
    search = page.get_by_role("searchbox")
    records = page.locator(".publication:visible")
    assert page.locator("[data-filter], .result-count").count() == 0
    assert "18 / 18" not in page.locator("main").inner_text()
    assert records.count() == 18
    page.goto(archive + "?type=preprint")
    assert records.count() == 18
    search.fill("10.1038/s42005-026-02789-z")
    assert records.count() == 1 and "Communications Physics" in records.inner_text()
    page.reload()
    assert records.count() == 1 and search.input_value() == "10.1038/s42005-026-02789-z"
    page.evaluate("document.fonts.ready")
    title = page.locator("h1")
    top = title.evaluate("el => el.offsetTop")
    search.fill("no such paper")
    assert records.count() == 0 and page.locator(".empty").is_visible()
    assert title.evaluate("el => el.offsetTop") == top
    page.locator(".reset").click()
    assert records.count() == 18 and search.input_value() == ""
    assert page.locator(".empty").is_hidden()
    search.fill("10.1103/rjdm-yh13")
    assert records.count() == 1 and "Accepted by Physical Review Letters" in records.inner_text()
    search.fill("2304.08363")
    assert records.count() == 1 and 'ZX-calculus' in records.inner_text()
    search.fill("Zhenyu")
    assert records.count() == 2
    page.locator(".language-toggle").click()
    search.fill("量子纠缠")
    assert records.locator(".authors").inner_text() == "程嵩、陈靖、王磊"
    search.fill("2612.16862")
    page.locator(".publication:visible .references a").last.click()
    page.wait_for_url("**/blog/peps_bath/index.html*", wait_until="domcontentloaded")
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    page.locator(".back").click()
    page.wait_for_url("**/blog/index.html*")
    entries = page.locator(".blog-entry:visible")
    page.locator('[data-filter="article"]').click()
    assert entries.count() == 3
    assert page.locator(".result-count").inner_text() == f"3 / {len(library())}"
    page.locator('[data-filter="paper"]').click()
    assert entries.count() == sum(v["kind"] == "paper" for v in library())
    assert page.locator("[data-filter]").evaluate_all("tabs => tabs.map(t => t.dataset.filter)") == ["", "paper", "article"]
    page.locator(".toolbar select").select_option("Quantum computing")
    search.fill("泡利路径")
    assert entries.count() == 1
    page.reload()
    assert entries.count() == 1
    page.locator(".language-toggle").click()
    assert "Pauli paths" in entries.locator("h2").inner_text()
    search.fill("no such movie")
    page.locator(".reset").click()
    assert entries.count() == len(library())
    print("PASS: full publication list, bilingual search, blog filters, deep links.")


def check_chapters(page, base):
    # Emulate a very early click, before the browser has loaded the first byte.
    page.set_viewport_size({"width": 1350, "height": 910})
    page.goto(urljoin(base, "blog/matmul_nine_fourths/index.html"))
    first = page.locator("[data-seek]").first
    last = page.locator("[data-seek]").last
    assert first.get_attribute("aria-current") == "true"
    assert page.locator(".chapters").bounding_box()["height"] <= page.locator("video").bounding_box()["height"] + 10
    page.locator("summary").click()
    assert page.locator("details").bounding_box()["width"] >= page.locator("video").bounding_box()["width"] - 1
    page.evaluate("""() => {
        const v = document.querySelector("video");
        v.muted = true;
        v.preload = "none";
        v.load();
        if (v.readyState !== 0) throw new Error("Expected HAVE_NOTHING");
        document.querySelector("[data-seek]:last-child").click();
    }""")
    target = float(last.get_attribute("data-seek"))
    page.wait_for_function("""t => {
        const v = document.querySelector("video");
        return !v.paused && !v.seeking && v.currentTime >= t && v.currentTime < t + 5;
    }""", arg=target)
    assert last.get_attribute("aria-current") == "true"
    print("PASS: chapter click before metadata, scrollable list, expanded credits.")


def check_films(page, base):
    page.set_viewport_size({"width": 1280, "height": 900})
    played = captions = 0
    for film in library():
        page.goto(urljoin(base, f'blog/{film["slug"]}/index.html'))
        duration = page.evaluate("""async () => {
            const v = document.querySelector('video');
            v.muted = true;
            await v.play();
            return v.duration;
        }""")
        assert abs(duration - film["duration"]) < 1.1, (film["slug"], duration)
        page.wait_for_function("document.querySelector('video').currentTime > .08")
        played += 1
        if "chapters" in film:
            page.evaluate("document.querySelector('video').textTracks[0].mode = 'hidden'")
            page.wait_for_function("document.querySelector('video').textTracks[0].cues?.length > 0")
            track = PUBLIC / "assets/captions" / f'{film["slug"]}.zh.vtt'
            count = page.evaluate("document.querySelector('video').textTracks[0].cues.length")
            assert count == track.read_text().count(" --> "), ("Dropped subtitle cues", film["slug"], count)
            captions += 1
            buttons = page.locator("[data-seek]")
            assert buttons.count() == len(film["chapters"])
            assert page.locator("#chapter-title").inner_text() == f"{buttons.count()} chapters"
            assert buttons.first.get_attribute("aria-current") == "true"
            for index in (len(film["chapters"]) - 1, 1):
                start = film["chapters"][index][0]
                buttons.nth(index).click()
                page.wait_for_function("""t => {
                    const v = document.querySelector('video');
                    return !v.paused && !v.seeking && v.currentTime >= t && v.currentTime < t + 4;
                }""", arg=start)
                assert buttons.nth(index).get_attribute("aria-current") == "true"
        page.evaluate("const v = document.querySelector('video'); v.currentTime = v.duration - 2")
        page.wait_for_function("""() => {
            const v = document.querySelector("video");
            return v.readyState >= 2 && !v.seeking && !v.error && v.currentTime > v.duration - 1.9;
        }""")
        print(f'  {film["slug"]} {duration:.2f}s', flush=True)
    print(f"PASS: {played} films played including final credits, {captions} caption tracks decoded, chapter jumps verified.")


def run():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--base", default="http://127.0.0.1:4173/")
    args.add_argument("--channel", default="msedge", help="Chromium channel, firefox or webkit")
    opts = args.parse_args()
    with sync_playwright() as p:
        if opts.channel in ("firefox", "webkit"):
            browser = getattr(p, opts.channel).launch(headless=True)
        else:
            browser = p.chromium.launch(channel=opts.channel, headless=True)
        print(f"Testing {opts.channel} {browser.version}")
        page = browser.new_page(reduced_motion="reduce")
        page.set_default_timeout(12000)
        errors = []
        page.on("request", lambda req: errors.append(f"Unexpected request: {req.url}")
                if not req.url.removeprefix("blob:").startswith(opts.base) else None)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        # Navigation and changing filters can cancel a previous lazy poster request.
        # check_layout explicitly decodes every image in each document.
        def failed(request):
            if request.resource_type in ("image", "font", "stylesheet", "script", "document"):
                if request.resource_type == "image" and request.failure in (
                    "cancelled", "NS_BINDING_ABORTED", "net::ERR_ABORTED"
                ):
                    return
                errors.append(f"{request.failure} {request.url}")

        page.on("requestfailed", failed)
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        check_navigation(page, opts.base)
        check_home_collections(page, opts.base)
        check_artwork(page, opts.base)
        check_filters(page, opts.base)
        check_chapters(page, opts.base)
        check_films(page, opts.base)
        check_viewer(page, opts.base)
        check_layout(page, opts.base)
        assert not errors, errors[:10]
        print("PASS: no browser or HTTP errors.")
        browser.close()


if __name__ == "__main__":
    run()
