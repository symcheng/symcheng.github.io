"""Render the bilingual film library, standalone players and long reads."""
import json
import re

from layout import CONTENT, PUBLIC, attr, e, icon, load, page, text, toolbar, tr


def library():
    # Keep guides in release order on both the homepage and the filtered library.
    films = sorted(load("films"), key=lambda v: v["edition_date"], reverse=True)
    for path in sorted((CONTENT / "posts").glob("*.json")):
        post = json.loads(path.read_text())
        zh = post["translations"]["zh"]
        video = post["video"]
        physics = post["slug"] == "high-temperature-superconductivity"
        films.append({
            "slug": post["slug"], "title": post["title"], "title_zh": zh["title"],
            "category": "Physics" if physics else "Quantum information",
            "category_zh": "物理" if physics else "量子信息",
            "summary": post["description"], "summary_zh": zh["description"],
            "duration": video["minutes"] * 60 + video["seconds"],
            "file": video["file"],
            "post": post,
        })
    for film in films:
        film["poster"] = "posters/" + film["slug"] + ".webp"
        film["kind"] = "article" if "post" in film else "paper"
    return films


def timecode(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, seconds = divmod(rest, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02d}:{seconds:02d}"


def tile(v, prefix="", tag="h2"):
    kind = v["kind"]
    href = prefix + v["slug"] + "/index.html"
    badge = {"article": ("Video + essay", "视频与文章"), "paper": ("Paper guide", "论文解读")}
    return f'''<article class="blog-entry" data-kind="{kind}" data-topic="{e(v["category"])}" data-key="{v["slug"]}">
  <a href="{href}">
    <div class="plate">
      <img src="{prefix}../assets/{v["poster"]}" width="1280" height="721" alt="" loading="lazy">
      <span class="runtime">{icon("play")}{timecode(v["duration"])}</span>
    </div>
    <div class="entry-meta">{text(v,"category")}<span>{tr(*badge[kind])}{icon("east")}</span></div>
    {text(v, "title", tag)}
    {text(v, "summary", "p")}
  </a>
</article>'''


def player(v, assets="../../assets/"):
    src = assets + "video/" + v["file"]
    track = ""
    if "post" not in v:
        kind = "subtitles" if v.get("audio_lang") == "en" else "captions"
        track = f'<track kind="{kind}" label="中文" srclang="zh" src="{assets}captions/{v["slug"]}.zh.vtt">'
    return f'''<video controls preload="none" playsinline width="1920" height="1080"
  poster="{assets}{v["poster"]}" {attr("aria-label", v["title"], v["title_zh"])}>
  <source src="{src}" type="video/mp4">{track}
  <a href="{src}">{tr("Open video", "打开视频")}</a>
</video>'''


def chapters(v):
    count = len(v["chapters"])
    buttons = "".join(f'<button type="button" data-seek="{t}"><span>{timecode(t)}</span>{tr(en,zh)}</button>'
                      for t, en, zh in v["chapters"])
    return f'''<section class="chapters" aria-labelledby="chapter-title" hidden>
  {tr(f"{count} chapters", f"共 {count} 章", "h2", ' id="chapter-title"')}<div>{buttons}</div>
</section>'''


def links(v):
    actions = []
    if "paper_url" in v:
        actions.append(f'<a href="{e(v["paper_url"])}">{icon("paper")}{tr("Read the paper","阅读原文")}{icon("go")}</a>')
    if "reading" in v:
        sources = "".join(f'<li><a href="{e(url)}">{tr(en,zh)}{icon("go")}</a></li>'
                          for url, en, zh in v["reading"])
        actions.append(f'<details class="reading-list"><summary>{tr("References", "参考文献")}</summary><ol>{sources}</ol></details>')
    if "credits" in v:
        credit = "".join(f'<li>{e(credit)}</li>' for credit in v["credits"])
        actions.append(f'<details><summary>{tr("Credits & sources (in Chinese)", "制作与来源")}</summary><ul lang="zh-CN">{credit}</ul></details>')
    if "post" in v:
        actions.append(tr("Made with Claude", "由 Claude 制作"))
    return f'<div class="film-actions">{"".join(actions)}</div>'


def paragraph(en, zh):
    """Keep both versions of typeset paragraphs static. Allow only bare math tags."""
    def typeset(value):
        return re.sub(r"&lt;(/?(?:sub|sup))&gt;", r"<\1>", e(value))

    if "<" not in en and "<" not in zh:
        return tr(en, zh, "p")
    return f'<p lang="en">{typeset(en)}</p><p lang="zh-CN">{typeset(zh)}</p>'


def illustration(fig, zh):
    description = attr("alt", fig["alt"], zh["alt"])
    return f'''<figure class="essay-figure">
  <img src="../../assets/essays/{e(fig["file"])}" width="1200" height="800" loading="lazy" {description}>
  {tr(fig["caption"], zh["caption"], "figcaption")}
</figure>'''


def essay(v):
    post = v["post"]
    zh = post["translations"]["zh"]
    navigation, sections = [], []
    for n, (a, b) in enumerate(zip(post["sections"], zh["sections"]), 1):
        navigation.append(f'<li><a href="#section-{n}">{tr(a["heading"],b["heading"])}</a></li>')
        paragraphs = [paragraph(en, cn) for en, cn in zip(a["paragraphs"], b["paragraphs"])]
        if "figure" in a:
            paragraphs.insert(a["figure"]["after"], illustration(a["figure"], b["figure"]))
        sections.append(f'<section id="section-{n}">{tr(a["heading"], b["heading"], "h2")}{"".join(paragraphs)}</section>')
    sources = "".join(f'<li><a href="{e(s["url"])}">{e(s["label"])} {icon("go")}</a></li>' for s in post["sources"])
    description = tr(post["video"]["caption"], zh["videoCaption"], "p", ' class="caption"')
    return f'''<div class="reading">
  <nav class="toc" {attr("aria-label", "Contents", "文章目录")}>
    {tr("In this article","本文目录","h2")}<ol>{"".join(navigation)}</ol>
  </nav>
  <div class="prose">
    {player(v)}
    {description}{links(v)}
    {"".join(sections)}
    {tr("Papers & further reading", "论文与延伸阅读", "h2")}<ol>{sources}</ol>
  </div>
</div>'''


def detail(v, films):
    related = sorted([f for f in films if f != v],
                     key=lambda f: (f["category"] != v["category"], f["kind"] != v["kind"]))[:3]
    more = "".join(tile(f, "../", "h3") for f in related)
    if "post" in v:
        post = v["post"]
        zh = post["translations"]["zh"]
        meta = tr(f'Song Cheng · {post["readingMinutes"]} min read', f'程嵩 · 阅读约 {zh["readingMinutes"]} 分钟')
        content = essay(v)
    else:
        meta = (tr("In English · Chinese subtitles", "英文讲解 · 可选中文字幕")
                if v.get("audio_lang") == "en" else tr("In Mandarin", "中文讲解"))
        menu = chapters(v)
        content = f'<div class="screen"><div>{player(v)}{links(v)}</div>{menu}</div>'
    body = f'''<article class="story">
  <header class="intro">
    <a class="back" href="../index.html">{icon("back")}{tr("All posts","全部内容")}</a>
    <p class="kicker">{text(v,"category")} · {timecode(v["duration"])} · {meta}</p>
    {text(v,"title","h1")}
    {text(v,"summary","p")}
  </header>
  {content}
</article>
<section class="section related">
  {tr("More to explore","继续探索","h2")}
  <div class="grid">{more}</div>
</section>'''
    page(f'blog/{v["slug"]}/index.html', "blog", (v["title"],v["title_zh"]),
         (v["summary"],v["summary_zh"]), body, article=True)


def render():
    films = library()
    topics = sorted({(v["category"], v["category"], v["category_zh"]) for v in films})
    search = toolbar([("", "All", "全部"), ("paper", "Papers", "论文解读"),
                      ("article", "Essays", "图文")],
                     ("Search…", "搜索博客…"), [("", "All topics", "全部主题")] + topics)
    description = ("Watch paper guides in English or Mandarin, or read the bilingual essays that accompany three short films.",
                   "论文解读配有双语章节和可选中文字幕。三部短片各附一篇中英文文章。")
    entries = "\n".join(map(tile, films))
    body = f'''<header class="intro">
  <p class="kicker">{tr("Physics & mathematics", "物理与数学")}</p>
  {tr("Blog", "博客", "h1")}
  {tr(*description, "p")}
</header>
{search}
<div class="grid library">{entries}</div>'''
    page("blog/index.html", "blog", ("Blog", "博客"), description, body)
    for film in films:
        detail(film, films)
    print(f"Rendered {len(films)} blog entries with local players.")


if __name__ == "__main__":
    render()
