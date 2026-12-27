"""Show the site's illustration plates with links back to their original context."""
from pathlib import Path

from layout import attr, e, icon, load, page, text, tr
from render_blog import library
from render_publications import PAPERS

PORTRAITS = {"yanqi-night": "dark", "yanqi-day": "light"}
COLLECTIONS = {
    "landscapes": ("Landscapes", "山水", "features", 1536, 1024),
    "research": ("Research", "研究", "features", 960, 541),
    "papers": ("Papers", "论文", "publications", 480, 320),
    "lectures": ("Lectures", "课程", "lectures", 960, 541),
    "essays": ("Essays", "图文", "essays", 1200, 800),
    "films": ("Films", "视频", "posters", 1280, 721),
}


def plates():
    """Join short artwork titles to the same records used to render each page."""
    notes = load("gallery")
    for key, theme in PORTRAITS.items():
        yield "landscapes", key, notes["landscapes"][key], f"index.html?theme={theme}"
    for key, note in notes["research"].items():
        yield "research", key, note, f"index.html#topic-{key}"
    for paper in PAPERS:
        key = paper["art"]
        note = dict(notes["papers"][key], caption=paper["art_alt"], caption_zh=paper["art_alt_zh"])
        yield "papers", key, note, f"publications/index.html#paper-{key}"
    for lesson in load("lectures"):
        key = f'{lesson["number"]:02d}'
        yield "lectures", key, notes["lectures"][key], f"teaching/index.html#lecture-{key}"
    films = library()
    for film in films:
        if "post" in film:
            for n, section in enumerate(film["post"]["sections"], 1):
                if "figure" in section:
                    key = Path(section["figure"]["file"]).stem
                    yield "essays", key, notes["essays"][key], f'blog/{film["slug"]}/index.html#section-{n}'
    for film in films:
        key = film["slug"]
        yield "films", key, notes["films"][key], f"blog/{key}/index.html"


def figure(group, key, note, source):
    folder, width, height = COLLECTIONS[group][2:]
    base = f"../assets/{folder}/"
    filename = e(key) + ".webp"
    large = base + ("full/" if group == "papers" else "") + filename
    action = attr("aria-label", "Enlarge " + note["title"], "放大《" + note["title_zh"] + "》")
    destination = {
        "landscapes": ("View on the homepage", "在首页查看"),
        "research": ("Explore this research topic", "查看研究方向"),
        "papers": ("View the paper", "查看对应论文"),
        "lectures": (f"View lecture {key}", f"查看第 {key} 讲"),
        "essays": ("Read the essay", "阅读对应文章"),
        "films": ("Watch the film", "观看对应视频"),
    }
    action_en, action_zh = destination[group]
    source_label = attr("aria-label", f'{note["title"]} · {action_en}', f'{note["title_zh"]} · {action_zh}')
    source_label += " " + attr("title", action_en, action_zh)
    if group == "landscapes":
        source_label += f' data-portrait-theme="{PORTRAITS[key]}"'
    loading = "eager" if group == "landscapes" else "lazy"
    return f'''<figure class="gallery-item" data-collection="{group}">
  <a class="gallery-art" href="{large}" {action}>
    <img src="{base}{filename}" width="{width}" height="{height}" alt="" loading="{loading}">
    {icon("expand")}
  </a>
  <figcaption>
    <h2><a class="gallery-source" href="../{e(source)}" {source_label}>{text(note, "title")}{icon("east")}</a></h2>
    {text(note, "caption", "p")}
  </figcaption>
</figure>'''


def controls():
    groups = [("all", "All", "全部"), *((key, *value[:2]) for key, value in COLLECTIONS.items())]
    options = "".join(f'<button type="button" data-collection="{key}" aria-pressed="{str(key == "all").lower()}">'
                      f'{tr(en, zh)}</button>' for key, en, zh in groups)
    return f'''<header class="gallery-heading">
  {tr("Gallery", "画廊", "h1")}
  <div class="gallery-filters" role="group" {attr("aria-label", "Collections", "按类别浏览")} hidden>{options}</div>
</header>'''


def viewer():
    return f'''<dialog class="gallery-view" aria-labelledby="gallery-title" aria-describedby="gallery-note">
  <div class="gallery-reader">
    <div class="gallery-tools">
      <button type="button" class="gallery-close" {attr("aria-label", "Close", "关闭")} autofocus>{icon("close")}</button>
      <button type="button" class="gallery-prev" {attr("aria-label", "Previous image", "上一幅")}>{icon("back")}</button>
      <button type="button" class="gallery-next" {attr("aria-label", "Next image", "下一幅")}>{icon("east")}</button>
    </div>
    <figure aria-live="polite" aria-atomic="true"></figure>
  </div>
</dialog>'''


def render():
    items = [figure(*entry) for entry in plates()]
    description = ("Two views of Yanqi Lake from the same window, with illustrations from Song Cheng’s research, papers, lectures, essays and films.",
                   "从同一扇圆窗看雁栖湖的晨昏，浏览程嵩主页上的研究插画、论文配图、课程封面、博客插图与视频封面。")
    body = controls() + '\n<div class="gallery-grid">\n' + '\n'.join(items) + '\n</div>\n' + viewer()
    page("gallery/index.html", "gallery", ("Gallery", "画廊"), description, body)
    print(f"Rendered {len(items)} gallery illustrations.")


if __name__ == "__main__":
    render()
