"""Shared static page chrome, translations, and inline symbols."""
import json
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "dist"
CONTENT = ROOT / "content"


def load(name):
    return json.loads((CONTENT / f"{name}.json").read_text())


def tr(en, zh, tag="span", attrs=""):
    return f'<{tag}{attrs} data-en="{e(en)}" data-zh="{e(zh)}">{e(en)}</{tag}>'


def text(item, key, *args):
    return tr(item[key], item[key + "_zh"], *args)


def attr(name, en, zh):
    return f'{name}="{e(en)}" data-{name}-en="{e(en)}" data-{name}-zh="{e(zh)}"'


SYMBOLS = {
    "east": "M3 12h18m-7-7 7 7-7 7",
    "back": "M21 12H3m7-7-7 7 7 7",
    "up": "M12 21V3m-7 7 7-7 7 7",
    "go": "M5 19 19 5M5 5h14v14",
    "mail": "M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2Zm-1 1 9 7 9-7",
    "book": "M2 5q5-2 10 1 5-3 10-1v14q-5-2-10 1-5-3-10-1Zm10 1v14",
    "paper": "M5 2h9l5 5v15H5ZM14 2v6h5M8 12h8M8 16h6",
    "play": "M7 4v16l13-8Z",
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
    "moon": "M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z",
    "sun": "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
    "menu": "M2 6h20M2 12h20M2 18h20",
    "close": "M5 5l14 14M5 19 19 5",
    "download": "M12 2v13m-5-5 5 5 5-5M4 15v6h16v-6",
    "expand": "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6",
    "globe": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20M12 2q-8 10 0 20 8-10 0-20Z",
    "pin": "M12 22S4 15 4 10a8 8 0 0 1 16 0c0 5-8 12-8 12ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
}


def icon(name):
    return f'<svg class="icon i-{name}" aria-hidden="true" viewBox="0 0 24 24"><path d="{SYMBOLS[name]}"/></svg>'


NAV = [
    ("home", "index.html", "Home", "首页"),
    ("research", "index.html#research", "Research Interest", "研究"),
    ("publications", "publications/index.html", "Publications", "论文"),
    ("teaching", "teaching/index.html", "Teaching", "教学"),
    ("blog", "blog/index.html", "Blog", "博客"),
    ("gallery", "gallery/index.html", "Gallery", "画廊"),
    ("join", "index.html#join", "Join us", "加入我们"),
]


def header(prefix, current):
    links = []
    for key, path, en, zh in NAV:
        url = path.removeprefix("index.html") if current == "home" and "#" in path else prefix + path
        active = ' aria-current="page"' if key == current else ''
        links.append(tr(en, zh, "a", f' href="{url}"{active}'))
    return f'''<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="{prefix}index.html"><img src="{prefix}assets/mark.svg" width="35" height="35" alt="">{tr("Song Cheng", "程嵩")}</a>
    <div class="controls">
      <button class="language-toggle" type="button" aria-label="Switch to Chinese">{icon("globe")}<span>中文</span></button>
      <button class="theme-toggle" type="button" aria-label="Switch to light mode">{icon("moon")}{icon("sun")}</button>
      <button class="menu-toggle" type="button" aria-controls="navigation" aria-expanded="false" {attr("aria-label", "Menu", "菜单")}>{icon("menu")}{icon("close")}</button>
    </div>
    <nav id="navigation" class="navigation" {attr("aria-label","Main navigation","主导航")}>{"".join(links)}</nav>
  </div>
</header>'''


def page(path, current, titles, descriptions, body, article=False):
    out = PUBLIC / path
    out.parent.mkdir(parents=True, exist_ok=True)
    prefix = "../" * (len(Path(path).parts) - 1)
    en, zh = titles
    if current != "home":
        en, zh = en + " · Song Cheng", zh + " · 程嵩"
    extra = ""
    if current == "gallery":
        extra = (f'\n  <link rel="stylesheet" href="{prefix}gallery.css">'
                 f'\n  <script defer src="{prefix}gallery.js"></script>')
    out.write_text(f'''<!doctype html>
<html lang="en" data-theme="dark" id="top">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#101f2c">
  <meta name="color-scheme" content="dark light">
  <script src="{prefix}theme-init.js"></script>
  {tr(en, zh, "title")}
  <meta name="description" {attr("content", *descriptions)}>
  <meta property="og:title" {attr("content", en, zh)}>
  <meta property="og:description" {attr("content", *descriptions)}>
  <meta property="og:type" content="{'article' if article else 'website'}">
  <link rel="icon" href="{prefix}assets/mark.svg" type="image/svg+xml">
  <link rel="preload" href="{prefix}assets/libre-caslon-display.ttf" as="font" type="font/ttf" crossorigin>
  <link rel="stylesheet" href="{prefix}styles.css">
  <link rel="stylesheet" href="{prefix}blog.css">
  <script defer src="{prefix}script.js"></script>{extra}
</head>
<body class="{current}-page">
{tr("Skip to content", "跳至正文", "a", ' class="skip-link" href="#main"')}
{header(prefix, current)}
<main class="wrap" id="main">
{body}
</main>
<footer class="wrap site-footer">
  <span>© 2026 {tr("Song Cheng", "程嵩")}</span>
  <a href="mailto:chengsong@bimsa.cn">chengsong@bimsa.cn</a>
  <a href="#top">{tr("Back to top", "回到顶部")}{icon("up")}</a>
</footer>
</body>
</html>
''')


def toolbar(options, prompt, select=None):
    """Client-side enhancements only. Without JS all records remain visible."""
    tabs = "".join(f'<button type="button" data-filter="{e(key)}" aria-pressed="{str(i == 0).lower()}">{tr(en, zh)}</button>'
                   for i, (key, en, zh) in enumerate(options))
    controls = []
    if tabs:
        controls.append(f'<div class="tabs">{tabs}</div>')
    if select:
        choices = "".join(tr(en, zh, "option", f' value="{e(val)}"') for val, en, zh in select)
        controls.append(f'<select {attr("aria-label",select[0][1],select[0][2])}>{choices}</select>')
    controls.append(f'<label class="search">{icon("search")}<input type="search" '
                    f'{attr("placeholder",*prompt)} {attr("aria-label",*prompt)}></label>')
    if tabs:
        controls.append('<span class="result-count" role="status"></span>')
    reset = ("Clear filters", "清空筛选") if tabs else ("Clear search", "清空搜索")
    controls.append(f'<div class="empty" hidden>{tr("No matches.", "没有找到匹配的结果。")}'
                    f'<button type="button" class="reset">{tr(*reset)}</button></div>')
    return '<div class="toolbar" hidden>\n  ' + '\n  '.join(controls) + '\n</div>'
