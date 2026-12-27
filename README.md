# Song Cheng · 程嵩

双语学术主页。HTML 在本地预生成，页面不依赖外部字体、脚本或播放器。初次访问默认为英文和夜景插画。右上角可以切换中文和日景，浏览器会记住选择。分享时可用 `?lang=zh&theme=light` 指定打开时的语言和主题。论文题名、讲义原文和视频音轨保留原语言。

## 本地浏览

在 `site/` 目录运行

```sh
python3 scripts/preview.py
```

打开 [英文夜景首页](http://127.0.0.1:4173/)、[中文首页](http://127.0.0.1:4173/?lang=zh)、[论文](http://127.0.0.1:4173/publications/index.html?lang=zh)、[课程](http://127.0.0.1:4173/teaching/index.html?lang=zh)、[博客](http://127.0.0.1:4173/blog/index.html?lang=zh) 或 [画廊](http://127.0.0.1:4173/gallery/index.html?lang=zh)。预览服务仅绑定本机地址，支持 MP4 分段请求。端口被占用时可传 `--port 4174`。

双击 `dist/index.html` 也可以浏览。部分浏览器直接打开文件时限制字幕轨或地址栏更新，完整验收建议使用本地服务。

## 内容与生成

- `scripts/layout.py` 提供双语导航、元数据、搜索栏和 SVG 图标。样式在 `dist/styles.css` 与 `dist/blog.css`，交互在 `dist/script.js` 与 `dist/theme-init.js`。
- `scripts/render_home.py` 组装首页，经历和招聘信息来自 `content/profile.html`、`content/join.html`。Highlights 按 `edition_date` 倒序选取最近三部论文解读，点击封面直接播放，点标题进入章节和原文页。教学栏展示本学期 12 讲的四行三列封面，每张直达讲义。经历与教学下方依次列出三篇双语文章。两个 More 分别进入论文解读列表和博客目录。
- `content/publications.json` 将同一工作的期刊和 arXiv 入口放在一起，按发表、接收或首次提交日期从新到旧排列。论文页默认显示全部条目，提供题名、作者和标识符搜索。未编卷的接收稿用 `status: accepted` 标记。配套视频按原文地址自动匹配。`art` 指向 `dist/assets/publications/` 下的 WebP 缩略图，大图位于其中的 `full/` 目录，点击时加载。图说由 `art_alt` 和 `art_alt_zh` 提供。首页 Recent papers 共用前六篇的记录。
- `content/lectures.json` 记录 Part 1 Lite 的中英文标题、简介、原始文件名和 SHA-256。首页的 12 张封面分别打开对应的 PDF，课程页提供逐讲下载，讲义保持原样。`content/courses.json` 保留本学期和 11 门往期课的 BIMSA 入口。
- `scripts/render_gallery.py` 生成画廊，`dist/gallery.css` 和 `dist/gallery.js` 仅在这里加载。图名和中英文图说保存在 `content/gallery.json`，论文沿用书目里的配图说明。点击图片看大图，左右滑动或按方向键切换，点击图名回到出处。可以分享[课程封面](http://127.0.0.1:4173/gallery/index.html?collection=lectures)等分类链接，旧的肖像分类链接会打开全部作品。静态检查将 50 幅作品与站内用图和视频封面逐一比对，排除站标、经历头像和重复引用。
- `content/films.json` 记录 9 部论文解读的标题、简介、原文链接和章节。`content/posts/` 保存三篇双语文章和短片资料。12 个页面都使用本站播放器，播放或点击章节时才读取视频。视频封面按文章标识保存在 `dist/assets/posters/`。文章内插画在 `dist/assets/essays/`，文中相应小节给出双语图说。
- 三部文章短片保存在仓库中。九部论文解读的视频文件来自[同一仓库的发行附件](https://github.com/symcheng/symcheng.github.io/releases/tag/films-2026-12-27)。本地首次部署时，在仓库根目录运行以下命令，下载后校验文件内容。已具备完整视频的工作区可以跳过下载。

```sh
gh release download films-2026-12-27 --repo symcheng/symcheng.github.io --pattern '*.mp4' --dir dist/assets/video --skip-existing
(cd dist/assets/video && shasum -a 256 -c ../../../content/films.sha256)
```

修改源内容后，在 `site/` 重新生成并检查

```sh
python3 scripts/build.py
python3 scripts/check_site.py
node --check dist/script.js
node --check dist/gallery.js
node --check dist/theme-init.js
```

生成和静态检查只需 Python 3.9 以上版本。浏览器检查使用 Playwright。先启动本地预览服务，再运行 `uv run --no-project --with playwright python scripts/check_browser.py`。测试默认选用本机 Microsoft Edge，也可用 `--channel firefox`、`--channel webkit` 运行相同检查。相应的 Playwright 浏览器需已安装。

## 分发范围

在公开仓库的 Actions 中手动运行 Publish personal website。工作流下载视频，核对 `content/films.sha256`，重新生成并检查全站，最后将 `dist/` 发布到 [GitHub Pages](https://symcheng.github.io/)。
