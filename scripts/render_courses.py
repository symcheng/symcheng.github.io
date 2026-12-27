"""Render the autumn release and the archive of earlier BIMSA courses."""
from layout import PUBLIC, attr, e, icon, load, page, text, tr

ASSETS = PUBLIC / "assets/lectures"


def lecture(item):
    number = item["number"]
    url = "../assets/lectures/" + item["file"]
    size = (ASSETS / item["file"]).stat().st_size
    meta = tr(f'{item["pages"]} pages', f'{item["pages"]} 页')
    label = attr("aria-label", f"Download lecture {number}", f"下载第 {number} 讲")
    return f'''<article class="lecture" id="lecture-{number:02d}">
  <a class="lecture-open" href="{url}" target="_blank" rel="noopener">
    <div class="plate"><img src="../assets/lectures/{number:02d}.webp" width="960" height="541" alt="" loading="lazy"></div>
    <div class="lecture-no">{tr(f"Lecture {number:02d}", f"第 {number:02d} 讲", "span", ' class="kicker"')}{icon("go")}</div>
    {text(item, "title", "h2")}
  </a>
  {text(item, "description", "p")}
  <div class="file-row"><span>PDF · {meta} · {round(size / 1024)} KB</span>
    <a href="{url}" download {label}>{icon("download")}{tr("Download", "下载")}</a>
  </div>
</article>'''


def term_label(item):
    year, term = item["term"][:4], item["term"][4:]
    return tr("Autumn " + year, year + " 秋季") if term == "au" else tr("Spring " + year, year + " 春季")


def course(item):
    return f'<li>{term_label(item)}<a href="{e(item["url"])}">{text(item,"title")}{icon("go")}</a></li>'


def render():
    items = load("lectures")
    current, *archive = load("courses")
    description = ("Twelve lectures, from entanglement and matrix product states to quantum circuits and machine learning. Slides in English.",
                   "从纠缠与矩阵乘积态出发，讲到量子电路模拟和机器学习。共 12 讲，讲义为英文。")
    cards = "\n".join(map(lecture, items))
    classes = "\n".join(map(course, archive))
    body = f'''<header class="intro course-intro">
  <p class="kicker">{tr("Autumn 2026", "2026 秋季")} &nbsp; / &nbsp; BIMSA &nbsp; / &nbsp; {tr("Part 1 · Lite","第一部分 · Lite")}</p>
  {tr("Tensor Network Algorithms", "张量网络算法", "h1")}
  {tr(*description, "p")}
  <div class="actions">
    <a href="{e(current["url"])}">{tr("Course at BIMSA", "BIMSA 课程主页")}{icon("go")}</a>
    <a href="#archive">{tr("Past courses", "往期课程")}</a>
  </div>
</header>
<div class="grid lectures">{cards}</div>
<section class="section" id="archive">
  {tr("Past courses", "往期课程", "h2")}
  <ol class="archive">{classes}</ol>
</section>'''
    page("teaching/index.html", "teaching", ("Tensor Network Algorithms · Part 1 Lite", "张量网络算法 · 第一部分 Lite"), description, body)
    print(f"Rendered {len(items)} lectures and {len(archive)} archived courses.")


if __name__ == "__main__":
    render()
