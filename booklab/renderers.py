from __future__ import annotations

import html
import json
import os
import stat
from pathlib import Path
from typing import Any

import markdown

from .pdf_tools import Section, slugify


READER_CSS = """
:root{--bg:#f5f5f7;--paper:#fff;--ink:#1d1d1f;--muted:#6e6e73;--line:#d2d2d7;--blue:#0071e3;--blue-soft:#e8f2ff;--code:#f5f5f7;--shadow:0 18px 45px rgba(0,0,0,.08)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:linear-gradient(180deg,#fff 0%,var(--bg) 58%,#fff 100%);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.82}
.wrap{max-width:980px;margin:0 auto;padding:34px 20px 80px}.top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:18px}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}.top a{display:inline-flex;align-items:center;min-height:34px;padding:5px 12px;border:1px solid rgba(0,113,227,.28);border-radius:999px;background:var(--blue-soft);color:var(--blue);font-size:14px;font-weight:700}.top span{color:var(--muted);font-size:14px}
article{padding:46px 54px;border:1px solid var(--line);border-radius:18px;background:var(--paper);box-shadow:var(--shadow)}
h1,h2,h3,h4{color:var(--ink);line-height:1.28;letter-spacing:0}h1{margin:0 0 18px;padding-bottom:18px;border-bottom:1px solid var(--line);font-size:34px}h2{margin:42px 0 12px;padding-top:4px;font-size:25px}h3{margin:30px 0 10px;color:var(--blue);font-size:20px}h4{margin:24px 0 8px;font-size:17px}
p{margin:12px 0 0}ul,ol{margin:12px 0 0;padding-left:1.4em}li{margin:6px 0}blockquote{margin:20px 0;padding:16px 18px;border-left:5px solid var(--blue);border-radius:12px;background:var(--blue-soft);color:#1d3557}
code{padding:2px 5px;border-radius:6px;background:var(--code);font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;font-size:.92em}pre{overflow:auto;margin:18px 0;padding:16px;border-radius:12px;background:#1d1d1f;color:#f5f5f7}pre code{padding:0;background:transparent;color:inherit}
table{display:block;width:100%;margin:18px 0;overflow-x:auto;border-collapse:collapse;font-size:15px}th,td{padding:10px 12px;border:1px solid var(--line);vertical-align:top;text-align:left}th{background:var(--blue-soft);color:var(--blue)}
hr{margin:32px 0;border:0;border-top:1px solid var(--line)}
@media(max-width:720px){.wrap{padding:18px 12px 52px}article{padding:26px 18px;border-radius:16px}h1{font-size:28px}h2{font-size:22px}.top{display:block}.top span{display:block;margin-top:8px}}
"""


def write_reader_pages(book_dir: Path) -> None:
    reader_dir = book_dir / "06-reader"
    reader_dir.mkdir(parents=True, exist_ok=True)
    for md_path in book_dir.rglob("*.md"):
        if "06-reader" in md_path.parts:
            continue
        rel = md_path.relative_to(book_dir)
        out_path = reader_dir / rel.with_suffix(".html")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        title = md_path.stem
        body = markdown.markdown(
            md_path.read_text(encoding="utf-8"),
            extensions=["tables", "fenced_code", "toc"],
            output_format="html5",
        )
        back = os.path.relpath(book_dir / "05-final" / "index.html", out_path.parent)
        html_text = f"""<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title><style>{READER_CSS}</style></head>
<body><main class="wrap"><div class="top"><a href="{back}">返回主页面</a><span>{html.escape(title)}</span></div><article>{body}</article></main></body>
</html>
"""
        out_path.write_text(html_text, encoding="utf-8")


def write_index(book_dir: Path, book_title: str, sections: list[Section]) -> None:
    final = book_dir / "05-final"
    chapter_links = "\n".join(
        f'<a class="chapter-link" href="../06-reader/03-chapter-notes/{idx:02d}-{slugify(s.title)}.html"><span>第 {idx} 节</span>{html.escape(s.title)}</a>'
        for idx, s in enumerate(sections, 1)
    )
    text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(book_title)}｜阅读包</title>
  <style>
    :root {{
      --bg: #f5f5f7;
      --paper: #ffffff;
      --ink: #1d1d1f;
      --muted: #6e6e73;
      --line: #d2d2d7;
      --blue: #0071e3;
      --blue-soft: #e8f2ff;
      --green: #34c759;
      --orange: #ff9500;
      --purple: #af52de;
      --shadow: 0 18px 45px rgba(0, 0, 0, .08);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      background:
        radial-gradient(circle at 70% 0%, rgba(255, 255, 255, .9), rgba(245, 245, 247, 0) 38%),
        linear-gradient(180deg, #ffffff 0%, var(--bg) 58%, #ffffff 100%);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      line-height: 1.65;
    }}
    a {{ color: inherit; text-decoration: none; }}
    .nav {{
      position: sticky;
      top: 0;
      z-index: 2;
      height: 64px;
      display: flex;
      align-items: center;
      gap: 26px;
      padding: 0 max(28px, calc((100vw - 1180px) / 2));
      border-bottom: 1px solid rgba(210, 210, 215, .72);
      background: rgba(255, 255, 255, .78);
      backdrop-filter: blur(18px);
    }}
    .brand {{
      min-width: 0;
      margin-right: auto;
      overflow: hidden;
      color: var(--ink);
      font-size: 16px;
      font-weight: 700;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .nav-link {{
      color: var(--muted);
      font-size: 14px;
      white-space: nowrap;
    }}
    .nav-link:hover {{ color: var(--blue); }}
    main {{
      width: min(1180px, calc(100% - 40px));
      margin: 0 auto;
      padding: 72px 0 82px;
    }}
    .hero {{
      min-height: 360px;
      display: grid;
      align-content: center;
      padding: 54px 0 70px;
    }}
    .eyebrow {{
      margin: 0 0 16px;
      color: var(--blue);
      font-size: 17px;
      font-weight: 700;
    }}
    h1, h2 {{
      margin: 0;
      line-height: 1.12;
      font-weight: 800;
      letter-spacing: 0;
    }}
    h1 {{
      max-width: 940px;
      font-size: clamp(44px, 6vw, 76px);
    }}
    h2 {{
      margin: 0 0 22px;
      font-size: clamp(28px, 3vw, 40px);
    }}
    .lead {{
      max-width: 760px;
      margin: 26px 0 0;
      color: var(--muted);
      font-size: clamp(20px, 2.4vw, 28px);
      line-height: 1.45;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      margin-top: 34px;
    }}
    .button {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 46px;
      padding: 0 24px;
      border-radius: 999px;
      font-size: 17px;
      font-weight: 700;
    }}
    .button.primary {{ background: var(--blue); color: #fff; }}
    .button.secondary {{ background: var(--blue-soft); color: var(--blue); }}
    .section {{
      padding: 42px 0 0;
      border-top: 1px solid rgba(210, 210, 215, .82);
    }}
    .section + .section {{ margin-top: 50px; }}
    .entry-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 18px;
    }}
    .entry-card {{
      min-height: 210px;
      padding: 28px;
      border: 1px solid rgba(210, 210, 215, .8);
      border-radius: 28px;
      background: rgba(255, 255, 255, .92);
      box-shadow: var(--shadow);
      transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
    }}
    .entry-card:hover {{
      transform: translateY(-3px);
      border-color: rgba(0, 113, 227, .35);
      box-shadow: 0 24px 55px rgba(0, 0, 0, .12);
    }}
    .dot {{
      display: block;
      width: 34px;
      height: 34px;
      margin-bottom: 28px;
      border-radius: 50%;
      background: var(--blue);
    }}
    .entry-card:nth-child(2) .dot {{ background: var(--purple); }}
    .entry-card:nth-child(3) .dot {{ background: var(--orange); }}
    .entry-card:nth-child(4) .dot {{ background: var(--green); }}
    .entry-card strong {{
      display: block;
      font-size: 24px;
      line-height: 1.25;
      font-weight: 800;
      letter-spacing: 0;
    }}
    .entry-card span:last-child {{
      display: block;
      margin-top: 14px;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.55;
    }}
    .chapter-grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
    }}
    .chapter-link {{
      min-height: 52px;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 10px 16px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: rgba(255, 255, 255, .86);
      color: var(--ink);
      font-size: 15px;
      font-weight: 650;
      text-align: center;
      box-shadow: 0 8px 22px rgba(0, 0, 0, .04);
      transition: color .18s ease, border-color .18s ease, background .18s ease;
    }}
    .chapter-link span {{
      color: var(--muted);
      font-size: 13px;
      white-space: nowrap;
    }}
    .chapter-link:hover {{
      border-color: rgba(0, 113, 227, .42);
      background: #fff;
      color: var(--blue);
    }}
    .source-note {{
      max-width: 780px;
      margin: 0;
      color: var(--muted);
      font-size: 16px;
    }}
    code {{
      padding: 2px 6px;
      border-radius: 6px;
      background: rgba(0, 0, 0, .05);
      color: var(--ink);
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: .92em;
    }}
    @media (max-width: 980px) {{
      .entry-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .chapter-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .nav {{ gap: 16px; }}
    }}
    @media (max-width: 640px) {{
      .nav {{ padding: 0 18px; }}
      .nav-link {{ display: none; }}
      main {{ width: min(100% - 28px, 1180px); padding-top: 38px; }}
      .hero {{ min-height: 0; padding: 34px 0 54px; }}
      .entry-grid, .chapter-grid {{ grid-template-columns: 1fr; }}
      .entry-card {{ min-height: 176px; border-radius: 22px; }}
      .button {{ width: 100%; }}
      .chapter-link {{ justify-content: flex-start; border-radius: 18px; }}
    }}
  </style>
</head>
<body>
  <nav class="nav" aria-label="阅读包导航">
    <a class="brand" href="index.html">{html.escape(book_title)}</a>
    <a class="nav-link" href="../06-reader/05-final/{html.escape(book_title)}-速读.html">速读稿</a>
    <a class="nav-link" href="#chapters">章节笔记</a>
    <a class="nav-link" href="mindmap.html">思维导图</a>
  </nav>
  <main>
    <header class="hero">
      <p class="eyebrow">阅读包</p>
      <h1>《{html.escape(book_title)}》</h1>
      <p class="lead">分层速读、章节笔记、互动思维导图和可离线打开的 HTML 阅读层。</p>
      <div class="actions">
        <a class="button primary" href="../06-reader/05-final/{html.escape(book_title)}-速读.html">开始阅读</a>
        <a class="button secondary" href="mindmap.html">查看导图</a>
      </div>
    </header>
    <section class="section" aria-labelledby="entry-title">
      <h2 id="entry-title">入口</h2>
      <div class="entry-grid">
        <a class="entry-card" href="../06-reader/05-final/{html.escape(book_title)}-速读.html"><span class="dot" aria-hidden="true"></span><strong>整书速读</strong><span>先掌握全书主线和关键判断</span></a>
        <a class="entry-card" href="mindmap.html"><span class="dot" aria-hidden="true"></span><strong>互动思维导图</strong><span>可拖拽、缩放、重置和适配屏幕</span></a>
        <a class="entry-card" href="../06-reader/00-outline.html"><span class="dot" aria-hidden="true"></span><strong>全书结构</strong><span>页码、章节和拆分来源</span></a>
        <a class="entry-card" href="#chapters"><span class="dot" aria-hidden="true"></span><strong>章节笔记</strong><span>按章节继续深入阅读</span></a>
      </div>
    </section>
    <section class="section" id="chapters" aria-labelledby="chapters-title">
      <h2 id="chapters-title">章节笔记</h2>
      <div class="chapter-grid">{chapter_links}</div>
    </section>
    <section class="section" aria-labelledby="source-title">
      <h2 id="source-title">源文件</h2>
      <p class="source-note">Markdown 源文件保留在同级的 <code>03-chapter-notes</code>、<code>04-part-notes</code> 和 <code>05-final</code> 中，便于继续编辑。</p>
    </section>
  </main>
</body>
</html>
"""
    final.mkdir(parents=True, exist_ok=True)
    (final / "index.html").write_text(text, encoding="utf-8")


def write_mindmap(book_dir: Path, data: dict[str, Any]) -> None:
    final = book_dir / "05-final"
    final.mkdir(parents=True, exist_ok=True)
    (final / "mindmap.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    title = html.escape(str(data.get("title", "思维导图")))
    subtitle = html.escape(str(data.get("subtitle", "")))
    branches = data.get("branches", [])
    left = [b for b in branches if b.get("side") == "left"]
    right = [b for b in branches if b.get("side") != "left"]

    def node_list(branches: list[dict[str, Any]], side: str) -> str:
        chunks: list[str] = []
        for b_index, branch in enumerate(branches[:2]):
            hub_y = 150 if b_index == 0 else 700
            hub_x = 390 if side == "left" else 940
            cls = "left" if side == "left" else ""
            chunks.append(f'<div class="node hub" style="left:{hub_x}px;top:{hub_y}px"><h3>{html.escape(str(branch.get("title","")))}</h3><p>{html.escape(str(branch.get("summary","")))}</p></div>')
            ys = [25,105,185,265,345] if b_index == 0 else [580,660,740,820,900]
            leaf_x = 40 if side == "left" else 1230
            for item, y in zip(branch.get("items", [])[:5], ys):
                chunks.append(f'<div class="node leaf {cls}" style="left:{leaf_x}px;top:{y}px"><strong>{html.escape(str(item.get("title","")))}</strong><span>{html.escape(str(item.get("description", item.get("text",""))))}</span></div>')
        return "\n".join(chunks)

    def path_list(branches: list[dict[str, Any]], side: str) -> list[str]:
        chunks: list[str] = []
        for b_index, _branch in enumerate(branches[:2]):
            hub_y = 150 if b_index == 0 else 700
            hub_mid_y = hub_y + 43
            ys = [25,105,185,265,345] if b_index == 0 else [580,660,740,820,900]
            if side == "left":
                chunks.append(f"M 645 485 C 560 485, 555 {hub_mid_y}, 640 {hub_mid_y}")
                chunks.extend(f"M 390 {hub_mid_y} C 340 {hub_mid_y}, 340 {y+29}, 350 {y+29}" for y in ys)
            else:
                chunks.append(f"M 935 485 C 1020 485, 1020 {hub_mid_y}, 940 {hub_mid_y}")
                chunks.extend(f"M 1190 {hub_mid_y} C 1230 {hub_mid_y}, 1230 {y+29}, 1230 {y+29}" for y in ys)
        return chunks

    paths = path_list(left, "left") + path_list(right, "right")
    path_html = "\n".join(f'<path d="{p}" class="{"thin" if index % 6 else ""}" />' for index, p in enumerate(paths))
    html_text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} 思维导图</title>
  <style>
    :root {{
      --bg: #ffffff;
      --paper: #ffffff;
      --ink: #1d1d1f;
      --muted: #6e6e73;
      --line: #d2d2d7;
      --accent: #0071e3;
      --accent-dark: #005bb5;
      --blue: #0071e3;
      --green: #34c759;
      --orange: #ff9500;
      --purple: #af52de;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ width: 100%; height: 100%; margin: 0; overflow: hidden; }}
    body {{
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    }}
    .toolbar {{
      position: fixed;
      inset: 0 0 auto 0;
      z-index: 10;
      min-height: 64px;
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 10px 18px;
      border-bottom: 1px solid var(--line);
      background: rgba(251, 251, 253, .94);
      backdrop-filter: blur(18px);
    }}
    .toolbar a,
    .toolbar button {{
      height: 38px;
      padding: 0 13px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      font: inherit;
      font-size: 14px;
      text-decoration: none;
      cursor: pointer;
    }}
    .toolbar button:hover,
    .toolbar a:hover {{
      border-color: var(--accent);
      color: var(--accent-dark);
    }}
    .title {{
      min-width: 0;
      flex: 1;
      overflow: hidden;
      font-weight: 800;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .zoom {{
      width: 58px;
      color: var(--muted);
      font-size: 13px;
      text-align: center;
    }}
    .viewport {{
      position: fixed;
      inset: 64px 0 0 0;
      overflow: hidden;
      cursor: grab;
      touch-action: none;
      background: #fff;
    }}
    .viewport.dragging {{ cursor: grabbing; }}
    .stage {{
      position: absolute;
      left: 0;
      top: 0;
      width: 1580px;
      height: 1080px;
      transform-origin: 0 0;
    }}
    svg {{
      position: absolute;
      inset: 0;
      width: 1580px;
      height: 1080px;
      pointer-events: none;
    }}
    path {{
      fill: none;
      stroke: var(--accent);
      stroke-width: 5;
      stroke-linecap: round;
      stroke-linejoin: round;
    }}
    path.thin {{ stroke-width: 3; }}
    path:nth-of-type(n+1):nth-of-type(-n+6) {{ stroke: var(--blue); }}
    path:nth-of-type(n+7):nth-of-type(-n+12) {{ stroke: var(--green); }}
    path:nth-of-type(n+13):nth-of-type(-n+18) {{ stroke: var(--orange); }}
    path:nth-of-type(n+19):nth-of-type(-n+24) {{ stroke: var(--purple); }}
    .node {{
      position: absolute;
      padding: 12px 14px;
      border: 2px solid rgba(0, 113, 227, .46);
      border-radius: 12px;
      background: #fff;
      box-shadow: 0 10px 24px rgba(0, 0, 0, .07);
      color: var(--ink);
      user-select: none;
    }}
    .center {{
      left: 645px;
      top: 420px;
      width: 290px;
      min-height: 130px;
      display: grid;
      place-items: center;
      border-color: #1d1d1f;
      background: #1d1d1f;
      color: #fff;
      font-size: 24px;
      font-weight: 800;
      line-height: 1.35;
      text-align: center;
    }}
    .center small {{
      display: block;
      margin-top: 6px;
      color: rgba(255, 255, 255, .86);
      font-size: 15px;
      font-weight: 700;
    }}
    .hub {{
      width: 250px;
      min-height: 86px;
      border-color: rgba(0, 113, 227, .55);
      background: #fff;
      text-align: center;
    }}
    .hub h3 {{
      margin: 0;
      color: var(--ink);
      font-size: 19px;
    }}
    .hub p {{
      margin: 7px 0 0;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }}
    .leaf {{
      width: 310px;
      min-height: 58px;
      padding: 9px 12px;
      border-width: 0 0 3px 0;
      border-radius: 0 12px 12px 0;
      background: #fff;
      box-shadow: 0 6px 16px rgba(0, 0, 0, .04);
    }}
    .leaf.left {{ border-radius: 12px 0 0 12px; }}
    .stage > div:nth-of-type(n+2):nth-of-type(-n+7) {{ border-color: var(--blue); }}
    .stage > div:nth-of-type(n+8):nth-of-type(-n+13) {{ border-color: var(--green); }}
    .stage > div:nth-of-type(n+14):nth-of-type(-n+19) {{ border-color: var(--orange); }}
    .stage > div:nth-of-type(n+20):nth-of-type(-n+25) {{ border-color: var(--purple); }}
    .leaf strong {{
      display: block;
      color: var(--ink);
      font-size: 15px;
      line-height: 1.35;
    }}
    .leaf span {{
      display: block;
      margin-top: 3px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.4;
    }}
    .hint {{
      position: fixed;
      right: 16px;
      bottom: 14px;
      color: rgba(109, 104, 95, .82);
      font-size: 13px;
      pointer-events: none;
    }}
    @media (max-width: 760px) {{
      .toolbar {{
        flex-wrap: wrap;
        padding: 9px 10px;
      }}
      .title {{
        flex-basis: 100%;
      }}
      .toolbar a,
      .toolbar button {{
        height: 34px;
        padding: 0 10px;
      }}
      .viewport {{
        inset: 104px 0 0 0;
      }}
    }}
  </style>
</head>
<body>
  <header class="toolbar">
    <a href="index.html">返回主页面</a>
    <div class="title">{title} {subtitle}</div>
    <button type="button" data-action="out">缩小</button>
    <span class="zoom">100%</span>
    <button type="button" data-action="in">放大</button>
    <button type="button" data-action="fit">适配屏幕</button>
    <button type="button" data-action="reset">重置</button>
  </header>
  <main class="viewport" aria-label="可拖拽缩放的思维导图画布">
    <section class="stage">
      <svg viewBox="0 0 1580 1080" aria-hidden="true">{path_html}</svg>
      <div class="node center">{title}<small>{subtitle}</small></div>
      {node_list(left, "left")}
      {node_list(right, "right")}
    </section>
  </main>
  <div class="hint">拖动画布移动，滚轮缩放</div>
  <script>
    (() => {{
      const v = document.querySelector('.viewport');
      const s = document.querySelector('.stage');
      const z = document.querySelector('.zoom');
      let scale = 1;
      let x = 0;
      let y = 0;
      let drag = false;
      let lx = 0;
      let ly = 0;
      const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
      function apply() {{
        s.style.transform = `translate(${{x}}px, ${{y}}px) scale(${{scale}})`;
        z.textContent = Math.round(scale * 100) + '%';
      }}
      function fit() {{
        scale = clamp(Math.min((v.clientWidth - 80) / 1580, (v.clientHeight - 80) / 1080), .28, 1.15);
        x = Math.round((v.clientWidth - 1580 * scale) / 2);
        y = Math.round((v.clientHeight - 1080 * scale) / 2);
        apply();
      }}
      function zoom(ns, cx, cy) {{
        const r = v.getBoundingClientRect();
        const old = scale;
        const wx = (cx - r.left - x) / old;
        const wy = (cy - r.top - y) / old;
        scale = clamp(ns, .28, 2.2);
        x = cx - r.left - wx * scale;
        y = cy - r.top - wy * scale;
        apply();
      }}
      v.addEventListener('pointerdown', (e) => {{
        drag = true;
        lx = e.clientX;
        ly = e.clientY;
        v.classList.add('dragging');
        v.setPointerCapture(e.pointerId);
      }});
      v.addEventListener('pointermove', (e) => {{
        if (!drag) return;
        x += e.clientX - lx;
        y += e.clientY - ly;
        lx = e.clientX;
        ly = e.clientY;
        apply();
      }});
      v.addEventListener('pointerup', (e) => {{
        drag = false;
        v.classList.remove('dragging');
        v.releasePointerCapture(e.pointerId);
      }});
      v.addEventListener('pointercancel', () => {{
        drag = false;
        v.classList.remove('dragging');
      }});
      v.addEventListener('wheel', (e) => {{
        e.preventDefault();
        zoom(scale * (e.deltaY < 0 ? 1.1 : .9), e.clientX, e.clientY);
      }}, {{ passive: false }});
      document.querySelector('[data-action="in"]').onclick = () => {{
        const r = v.getBoundingClientRect();
        zoom(scale * 1.18, r.left + r.width / 2, r.top + r.height / 2);
      }};
      document.querySelector('[data-action="out"]').onclick = () => {{
        const r = v.getBoundingClientRect();
        zoom(scale / 1.18, r.left + r.width / 2, r.top + r.height / 2);
      }};
      document.querySelector('[data-action="fit"]').onclick = fit;
      document.querySelector('[data-action="reset"]').onclick = () => {{
        scale = 1;
        x = Math.round((v.clientWidth - 1580) / 2);
        y = Math.round((v.clientHeight - 1080) / 2);
        apply();
      }};
      addEventListener('resize', fit);
      fit();
    }})();
  </script>
</body>
</html>"""
    (final / "mindmap.html").write_text(html_text, encoding="utf-8")


def write_reader_launcher(book_dir: Path) -> None:
    py = r'''#!/usr/bin/env python3
from __future__ import annotations
import http.server, os, socketserver, subprocess, sys, webbrowser
from pathlib import Path
class ReaderServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
def open_browser(url: str) -> None:
    if webbrowser.open(url, new=2): return
    if sys.platform == "darwin": subprocess.Popen(["open", url])
    elif sys.platform.startswith("win"): os.startfile(url)  # type: ignore[attr-defined]
    else: print(f"Open this URL in your browser: {url}")
def main() -> int:
    book_dir = Path(__file__).resolve().parent
    os.chdir(book_dir)
    with ReaderServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler) as server:
        url = f"http://127.0.0.1:{server.server_address[1]}/05-final/index.html"
        print(f"Book reader is running: {url}")
        open_browser(url)
        try: server.serve_forever()
        except KeyboardInterrupt: print("\nStopped.")
    return 0
if __name__ == "__main__": raise SystemExit(main())
'''
    sh = '#!/bin/zsh\ncd "$(dirname "$0")"\npython3 ./start-reader.py\n'
    bat = '@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif %errorlevel%==0 (py -3 start-reader.py) else (python start-reader.py)\npause\n'
    ps1 = 'Set-Location -LiteralPath $PSScriptRoot\nif (Get-Command py -ErrorAction SilentlyContinue) { py -3 .\\start-reader.py } else { python .\\start-reader.py }\n'
    files = {"start-reader.py": py, "start-reader.command": sh, "start-reader.sh": sh, "start-reader.bat": bat, "start-reader.ps1": ps1}
    for name, text in files.items():
        path = book_dir / name
        path.write_text(text, encoding="utf-8")
        if os.name != "nt":
            path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
