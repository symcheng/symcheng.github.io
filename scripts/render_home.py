"""Compose the landing page with links into each collection."""
from layout import CONTENT, attr, e, icon, load, page, text, tr
from render_blog import library, player, timecode
from render_courses import term_label
from render_publications import PAPERS, paper_list


def feature(item):
    url = f'blog/{item["slug"]}/index.html'
    poster = f'<img width="1280" height="721" src="assets/{item["poster"]}" alt="" loading="lazy">'
    action = tr("Play", "播放") + " · " if item["kind"] == "paper" else ""
    duration = f'<span class="runtime">{icon("play")}{action}{timecode(item["duration"])}</span>'
    heading = text(item, "title", "h3")
    if item["kind"] == "paper":
        label = attr("aria-label", "Play " + item["title"], "播放《" + item["title_zh"] + "》")
        return f'''<article>
  <div class="plate play-frame">
    <button type="button" {label}>{poster}{duration}</button>
    {player(item, "assets/")}
  </div>
  <a class="feature" href="{url}">
    <div class="feature-line">{icon("paper")}{tr("Paper guide", "论文解读")}{icon("east")}</div>
    {heading}
  </a>
</article>'''
    post = item["post"]
    length = tr(f'{post["readingMinutes"]} min read', f'阅读约 {post["translations"]["zh"]["readingMinutes"]} 分钟')
    return f'''<a class="feature" href="{url}">
  <div class="plate">{poster}{duration}</div>
  <div class="feature-line">{icon("book")}{length}{icon("east")}</div>
  {heading}
</a>'''


def collection(anchor, title, destination, more, items):
    cards = "\n".join(feature(item) for item in items[:3])
    return f'''<section class="section" id="{anchor}">
  <div class="ruled">
    {tr(*title, "h2")}
    <a class="more" href="{destination}" {attr("aria-label", *more)}>{tr("More", "更多")}{icon("east")}</a>
  </div>
  <div class="grid">{cards}</div>
</section>'''


def hero():
    day = attr("alt", "Song Cheng sketches a tensor network beside a round window. Two swallows fly over the sunlit lake.",
               "程嵩在圆窗前执笔推演，窗外双燕飞过晨光里的青山与湖水。")
    night = attr("alt", "Song Cheng sketches a tensor network by a round window overlooking moonlit mountains and a lake.",
                 "程嵩托腮执笔，在纸上勾画张量网络。圆窗外，月光映着青山和湖水。")
    return f'''<section class="hero">
  <div class="hero-copy">
    <p class="kicker">{tr("Quantum Symmetry Group", "量子对称性研究组")} <b>·</b> BIMSA</p>
    <h1><span>Song Cheng</span> <span lang="zh-CN" class="seal">程嵩</span></h1>
    <p class="role">{tr("Associate Professor", "副教授")}</p>
    <a class="institute" href="https://www.bimsa.cn/">{tr("Beijing Institute of Mathematical Sciences and Applications", "北京雁栖湖应用数学研究院")}</a>
    {tr("I study quantum many‑body physics, quantum computing and machine learning through the lens of tensor networks.", "我用张量网络研究量子多体系统，探索如何在经典计算机上模拟量子过程，以及机器如何从数据中学习。", "p", ' class="bio"')}
    <div class="actions" id="contact">
      <a class="button" href="mailto:chengsong@bimsa.cn">{icon("mail")}chengsong@bimsa.cn</a>
      <a href="https://www.bimsa.cn/detail/songcheng.html">{tr("BIMSA profile", "研究院个人页面")}{icon("go")}</a>
    </div>
  </div>
  <div class="landscape">
    <img class="day" src="assets/features/yanqi-day.webp" width="1536" height="1024" loading="lazy" fetchpriority="high" {day}>
    <img class="night" src="assets/features/yanqi-night.webp" width="1536" height="1024" loading="lazy" fetchpriority="high" {night}>
  </div>
</section>'''


def research():
    topics = [
        ("Quantum simulation", "量子模拟", "simulation",
         "When can a classical computer simulate a noisy quantum circuit? I study how operators spread and how noise changes the cost of following them.",
         "经典计算机什么时候能模拟含噪量子电路？我研究算符怎样扩展，以及噪声怎样改变追踪这些算符的计算代价。"),
        ("Machine learning", "机器学习", "learning",
         "Which correlations does a model need to keep? I use tensor networks to generate samples, classify data and compress neural networks.",
         "一个模型需要保留数据中的哪些关联？我用张量网络生成样本、做分类，并压缩神经网络。"),
        ("Topology & quantum codes", "拓扑与量子编码", "topology",
         "How can we protect quantum information from local errors? I use tensor diagrams to connect topological states with error-correcting codes.",
         "怎样保护量子信息，使它免受局域错误的影响？我用张量图研究拓扑量子态与量子纠错码的联系。"),
    ]
    cards = "".join(f'<article id="topic-{pic}"><div class="plate"><img width="960" height="541" src="assets/features/{pic}.webp" alt="" loading="lazy"></div>{tr(en,zh,"h3")}{tr(a,b,"p")}</article>'
                    for en, zh, pic, a, b in topics)
    return f'''<section class="section" id="research">
  {tr("Research Interest", "研究方向", "h2")}
  <div class="grid topics">{cards}</div>
</section>'''


def lecture_cover(lesson):
    n = lesson["number"]
    label = (f'Lecture {n} · {lesson["title"]} (PDF)', f'第 {n} 讲 · {lesson["title_zh"]}（PDF）')
    return f'''<a class="plate" href="assets/lectures/{e(lesson["file"])}" target="_blank" rel="noopener"
      {attr("aria-label", *label)} {attr("title", *label)}>
      <img width="960" height="541" loading="lazy" src="assets/lectures/{n:02d}.webp" alt="">
      <span aria-hidden="true">{n:02d}</span>
    </a>'''


def teaching():
    current = load("courses")[0]
    lessons = load("lectures")
    covers = "\n    ".join(lecture_cover(lesson) for lesson in lessons)
    return f'''<div id="teaching">
  <div class="spread">
    {tr("Teaching", "教学", "h2")}
    <a class="more" href="teaching/index.html#archive">{tr("Past courses", "往期课程")}{icon("east")}</a>
  </div>
  <a class="course-name" href="teaching/index.html">{tr("Tensor Network Algorithms", "张量网络算法")}{icon("east")}</a>
  <div class="lecture-covers">
    {covers}
  </div>
  <div class="course-info">
    {term_label(current)}
    {tr(f"Part 1 Lite · {len(lessons)} lectures", f"第一部分 Lite · {len(lessons)} 讲")}
  </div>
</div>'''


def render():
    items = library()
    guides = [v for v in items if v["kind"] == "paper"]
    essays = [v for v in items if v["kind"] == "article"]
    highlights = collection("highlights", ("Highlights", "近期精选"), "blog/index.html?type=paper",
                            ("More paper guides", "更多论文解读"), guides)
    blog = collection("blog", ("Blog", "博客"), "blog/index.html",
                      ("More from the blog", "更多博客内容"), essays)
    body = f'''{hero()}
{highlights}
<section class="section" id="publications">
  <div class="spread">
    {tr("Recent papers", "近期论文", "h2")}
    <a class="more" href="publications/index.html">{tr("All publications", "全部论文")}{icon("east")}</a>
  </div>
  {paper_list(PAPERS[:6], level="h3")}
</section>
{research()}
<section class="section profile" id="about">
{(CONTENT / "profile.html").read_text().rstrip()}
{teaching()}
</section>
{blog}
{(CONTENT / "join.html").read_text()}
<address class="office">{icon("pin")}{tr("Office A3-3a-303, BIMSA · Huairou, Beijing, China", "北京怀柔 · 北京雁栖湖应用数学研究院 A3-3a-303 办公室")}</address>'''
    page("index.html", "home", ("Song Cheng · Tensor networks & quantum information", "程嵩 · 张量网络与量子信息"),
         ("Song Cheng, Associate Professor at BIMSA. Research, lectures, and films on tensor networks, quantum computing and machine learning.",
          "程嵩，北京雁栖湖应用数学研究院副教授。张量网络、量子计算与机器学习的研究论文、课程和科普视频。"), body)


if __name__ == "__main__":
    render()
