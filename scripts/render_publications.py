"""Publication archive and homepage excerpts."""
from datetime import date

from layout import attr, e, icon, load, page, text, toolbar, tr

PAPERS = sorted(load("publications"), key=lambda p: p["date"], reverse=True)
# Leave the original bylines in the data and search index.
DISPLAY_NAME = {"Haidong Xie": "Hai-Dong Xie", "Z. Y. Xie": "Zhi-Yuan Xie"}


def byline(paper):
    names = []
    for i, author in enumerate(paper["authors"]):
        name = DISPLAY_NAME.get(author, author)
        tag = "strong" if name == "Song Cheng" else "span"
        if "authors_zh" in paper:
            names.append(tr(name, paper["authors_zh"][i], tag))
        else:
            names.append(f'<{tag}>{e(name)}</{tag}>')
    separator = tr(", ", "、") if "authors_zh" in paper else ", "
    return separator.join(names)


def publication(paper, prefix, level, videos):
    url = paper["links"][0][1]
    kind = paper.get("status", "preprint" if paper["venue"] == "Preprint" else "journal")
    when = paper["date"]
    day = date.fromisoformat(when if len(when) == 10 else when + "-01")
    stamp = tr(day.strftime("%b %Y"), f"{day.year} 年 {day.month} 月", "time", f' datetime="{when}"')
    if kind == "accepted":
        subject = tr(f'Accepted by {paper["venue"]} · {day:%d %b %Y}',
                     f'{paper["venue"]} 已接收 · {day.year} 年 {day.month} 月 {day.day} 日')
    elif kind == "preprint":
        subject = tr("Preprint", "预印本")
    else:
        subject = text(paper, "venue") if "venue_zh" in paper else e(paper["venue"])

    title = text(paper, "title") if "title_zh" in paper else e(paper["title"])
    refs = []
    for label, href in paper["links"]:
        if "related_title" in paper and label.startswith("arXiv:"):
            label = e(label) + ' · ' + e(paper["related_title"])
            refs.append(f'<div class="related-paper">{tr("Related preprint", "相关预印本")} <a href="{e(href)}">{label}{icon("go")}</a></div>')
        else:
            label = tr(label, paper["citation_zh"]) if "citation_zh" in paper else e(label)
            refs.append(f'<a href="{e(href)}">{label}{icon("go")}</a>')
        if videos and href in videos:
            refs.append(f'<a href="{prefix}blog/{videos[href]}/index.html">{icon("play")}{tr("Watch explainer", "观看讲解")}</a>')

    keys = [*paper["authors"], *(href for _, href in paper["links"]), paper.get("preprint_date", "")]
    base = prefix + "assets/publications/"
    art = e(paper["art"]) + ".webp"
    enlarge = attr("aria-label", "Enlarge illustration for " + paper["title"],
                   "放大配图 · " + paper.get("title_zh", paper["title"]))
    return f'''<article class="publication" id="paper-{e(paper["art"])}" data-key="{e(" ".join(keys))}">
  <a class="paper-art" href="{base}full/{art}" {enlarge}>
    <img src="{base}{art}" width="480" height="320" loading="lazy" {attr("alt", paper["art_alt"], paper["art_alt_zh"])}>
  </a>
  {stamp}
  <{level}><a href="{e(url)}">{title}</a></{level}>
  <p class="authors">{byline(paper)}</p>
  <div class="references"><span>{subject}</span>{"".join(refs)}</div>
</article>'''


def paper_list(papers, prefix="", level="h2"):
    videos = video_links()
    rows = "\n".join(publication(p, prefix, level, videos) for p in papers)
    return f'''<div class="paper-list">{rows}</div>
<dialog class="art-view" aria-labelledby="art-title">
  <div class="art-heading">
    <p id="art-title"></p>
    <button type="button" {attr("aria-label", "Close illustration", "关闭配图")}>{icon("close")}</button>
  </div>
  <figure></figure>
</dialog>'''


def video_links():
    return {v["paper_url"]: v["slug"] for v in load("films") if "file" in v and v.get("paper_url")}


def render():
    search = toolbar([], ("Title, author, DOI…", "搜索题名、作者、DOI…"))
    description = ("Song Cheng’s papers and preprints, listed from newest to oldest, with journal and arXiv links.",
                   "程嵩的论文与预印本，按时间从新到旧排列，附期刊与 arXiv 链接。")
    body = f'''<header class="intro">
  <div class="publication-heading">
    <p class="kicker">BIMSA &nbsp; / &nbsp; {PAPERS[-1]["date"][:4]}–{PAPERS[0]["date"][:4]}</p>
    <a class="more" rel="me" href="https://orcid.org/0000-0002-7652-9344" aria-label="ORCID 0000-0002-7652-9344">ORCID <span>0000-0002-7652-9344</span>{icon("go")}</a>
  </div>
  <div class="publication-title">
    {tr("Publications", "论文与预印本", "h1")}
    {search}
  </div>
</header>
{paper_list(PAPERS, "../")}'''
    page("publications/index.html", "publications", ("Publications", "论文与预印本"), description, body)
    print(f"Rendered {len(PAPERS)} publication groups.")


if __name__ == "__main__":
    render()
