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
:root{--bg:#f7f6f2;--paper:#fffefa;--ink:#22201c;--muted:#6d685f;--line:#ddd7ca;--accent:#28666e;--soft:#e9f0ec}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.8}
.wrap{max-width:880px;margin:0 auto;padding:42px 22px 80px}.top{display:flex;justify-content:space-between;gap:12px;margin-bottom:24px}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
article{padding:34px;border:1px solid var(--line);border-radius:10px;background:var(--paper)}
h1,h2,h3{line-height:1.3}h1{font-size:34px}h2{margin-top:34px;border-top:1px solid var(--line);padding-top:22px}
blockquote{margin:20px 0;padding:16px 18px;border-left:5px solid var(--accent);background:var(--soft)}
table{width:100%;border-collapse:collapse;margin:18px 0}th,td{border:1px solid var(--line);padding:8px 10px;text-align:left}
code,pre{background:#f1eee7;border-radius:6px}pre{padding:14px;overflow:auto}
@media(max-width:720px){article{padding:22px}.top{display:block}h1{font-size:28px}}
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
        f'<div class="chapter"><span>第 {idx} 节</span><strong>{html.escape(s.title)}</strong><a href="../06-reader/03-chapter-notes/{idx:02d}-{slugify(s.title)}.html">阅读笔记</a></div>'
        for idx, s in enumerate(sections, 1)
    )
    text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(book_title)}速读包</title>
  <style>
    :root{{--bg:#f7f6f2;--paper:#fffefa;--ink:#22201c;--muted:#6d685f;--line:#ddd7ca;--accent:#28666e;--soft:#e9f0ec;--shadow:0 18px 45px rgba(50,43,32,.08)}}
    *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.75}}
    .layout{{display:grid;grid-template-columns:260px minmax(0,1fr);min-height:100vh}}aside{{position:sticky;top:0;height:100vh;padding:28px 22px;border-right:1px solid var(--line);background:rgba(255,254,250,.86);overflow:auto}}
    nav{{display:grid;gap:6px}}nav a,a{{color:var(--accent);text-decoration:none}}nav a{{padding:8px 10px;border-radius:8px;color:var(--ink)}}nav a:hover{{background:var(--soft);text-decoration:none}}
    main{{padding:42px min(6vw,70px) 80px}}.hero,.card{{border:1px solid var(--line);border-radius:10px;background:var(--paper)}}.hero{{padding:42px;box-shadow:var(--shadow)}}h1,h2,h3{{line-height:1.25;margin:0}}h1{{font-size:42px}}h2{{margin-top:54px;font-size:28px}}p{{color:var(--muted)}}
    .grid{{display:grid;gap:16px}}.two{{grid-template-columns:repeat(2,minmax(0,1fr))}}.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}.card{{padding:20px}}.card h3{{color:var(--accent)}}
    .button{{display:inline-flex;margin-top:12px;padding:7px 12px;border:1px solid var(--accent);border-radius:8px;font-weight:700}}.chapter-list{{display:grid;gap:10px;margin-top:16px}}.chapter{{display:grid;grid-template-columns:92px 1fr auto;gap:14px;align-items:center;padding:14px 16px;border:1px solid var(--line);border-radius:8px;background:var(--paper)}}.chapter span{{color:var(--muted);font-size:13px}}
    @media(max-width:900px){{.layout{{display:block}}aside{{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}}.two,.three{{grid-template-columns:1fr}}.chapter{{grid-template-columns:1fr}}}}
  </style>
</head>
<body><div class="layout"><aside><h2>{html.escape(book_title)}</h2><p>AI 生成的分层速读入口。</p><nav><a href="#quick">快速读懂</a><a href="mindmap.html">详细导图</a><a href="#chapters">章节笔记</a><a href="#files">文件入口</a></nav></aside>
<main>
  <section class="hero"><h1>高效率读懂《{html.escape(book_title)}》</h1><p>先读速读稿，再看交互式导图，最后按章节深入。</p></section>
  <section id="quick"><h2>阅读路线</h2><div class="grid two"><article class="card"><h3>HTML 速读稿</h3><p>适合先花 30 分钟掌握全书骨架。</p><a class="button" href="../06-reader/05-final/{html.escape(book_title)}-速读.html">打开 HTML 速读稿</a></article><article class="card"><h3>详细思维导图</h3><p>独立大画布，支持拖拽、缩放和适配屏幕。</p><a class="button" href="mindmap.html">打开详细思维导图</a></article></div></section>
  <section id="chapters"><h2>章节笔记</h2><div class="chapter-list">{chapter_links}</div></section>
  <section id="files"><h2>文件入口</h2><div class="grid three"><article class="card"><h3>Markdown 源稿</h3><p>可编辑、可二次加工。</p></article><article class="card"><h3>拆分 PDF</h3><p>保存在 01-split-pdfs。</p></article><article class="card"><h3>抽取文本</h3><p>保存在 02-text。</p></article></div></section>
</main></div></body></html>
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
            ys = [25,105,185,265,345,425] if b_index == 0 else [580,660,740,820,900,980]
            leaf_x = 40 if side == "left" else 1230
            for item, y in zip(branch.get("items", [])[:6], ys):
                chunks.append(f'<div class="node leaf {cls}" style="left:{leaf_x}px;top:{y}px"><strong>{html.escape(str(item.get("title","")))}</strong><span>{html.escape(str(item.get("description", item.get("text",""))))}</span></div>')
        return "\n".join(chunks)

    paths = [
        "M 645 485 C 560 485, 555 193, 640 193", "M 645 485 C 560 485, 555 743, 640 743",
        "M 935 485 C 1020 485, 1020 193, 940 193", "M 935 485 C 1020 485, 1020 743, 940 743",
    ]
    for hub_y in [150,700]:
        for y in ([25,105,185,265,345,425] if hub_y == 150 else [580,660,740,820,900,980]):
            paths.append(f"M 390 {hub_y+43} C 340 {hub_y+43}, 340 {y+29}, 350 {y+29}")
            paths.append(f"M 1190 {hub_y+43} C 1230 {hub_y+43}, 1230 {y+29}, 1230 {y+29}")
    path_html = "\n".join(f'<path d="{p}" class="line" />' for p in paths)
    html_text = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} 思维导图</title><style>
    :root{{--bg:#fff6e8;--paper:#fffdf8;--ink:#22201c;--muted:#6d685f;--line:#ead8bd;--accent:#ef7b1a}}*{{box-sizing:border-box}}html,body{{width:100%;height:100%;margin:0;overflow:hidden}}body{{background:var(--bg);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink)}}
    .toolbar{{position:fixed;inset:0 0 auto 0;z-index:10;height:64px;display:flex;align-items:center;gap:12px;padding:10px 18px;border-bottom:1px solid var(--line);background:rgba(255,253,248,.92);backdrop-filter:blur(12px)}}.toolbar a,.toolbar button{{height:38px;padding:0 13px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--ink);font:inherit;font-size:14px;text-decoration:none;cursor:pointer}}.title{{flex:1;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.zoom{{width:58px;text-align:center;color:var(--muted);font-size:13px}}
    .viewport{{position:fixed;inset:64px 0 0 0;overflow:hidden;cursor:grab;touch-action:none;background:linear-gradient(135deg,rgba(255,255,255,.55) 25%,transparent 25%) 0 0/22px 22px,var(--bg)}}.viewport.dragging{{cursor:grabbing}}.stage{{position:absolute;left:0;top:0;width:1580px;height:1080px;transform-origin:0 0}}svg{{position:absolute;inset:0;width:1580px;height:1080px;pointer-events:none}}path{{fill:none;stroke:var(--accent);stroke-width:4;stroke-linecap:round;stroke-linejoin:round}}
    .node{{position:absolute;padding:12px 14px;border:2px solid rgba(239,123,26,.72);border-radius:12px;background:rgba(255,253,247,.96);box-shadow:0 10px 24px rgba(110,74,32,.1);user-select:none}}.center{{left:645px;top:420px;width:290px;min-height:130px;display:grid;place-items:center;background:var(--accent);color:#fff;text-align:center;font-size:24px;font-weight:800;line-height:1.35}}.center small{{display:block;margin-top:6px;font-size:15px;color:rgba(255,255,255,.9)}}.hub{{width:250px;min-height:86px;text-align:center}}.hub h3{{margin:0;color:#e66f16;font-size:19px}}.hub p{{margin:7px 0 0;color:var(--muted);font-size:14px;line-height:1.45}}.leaf{{width:310px;min-height:58px;padding:9px 12px;border-width:0 0 3px 0;border-radius:0 12px 12px 0}}.leaf.left{{border-radius:12px 0 0 12px}}.leaf strong{{display:block;font-size:15px;line-height:1.35}}.leaf span{{display:block;margin-top:3px;color:var(--muted);font-size:13px;line-height:1.4}}.hint{{position:fixed;right:16px;bottom:14px;color:var(--muted);font-size:13px;pointer-events:none}}
    </style></head><body><header class="toolbar"><a href="index.html">返回主页面</a><div class="title">{title} {subtitle}</div><button data-action="out">缩小</button><span class="zoom">100%</span><button data-action="in">放大</button><button data-action="fit">适配屏幕</button><button data-action="reset">重置</button></header><main class="viewport"><section class="stage"><svg viewBox="0 0 1580 1080">{path_html}</svg><div class="node center">{title}<small>{subtitle}</small></div>{node_list(left, "left")}{node_list(right, "right")}</section></main><div class="hint">拖动画布移动，滚轮缩放</div><script>
    (()=>{{const v=document.querySelector('.viewport'),s=document.querySelector('.stage'),z=document.querySelector('.zoom');let scale=1,x=0,y=0,drag=false,lx=0,ly=0;const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));function apply(){{s.style.transform=`translate(${{x}}px,${{y}}px) scale(${{scale}})`;z.textContent=Math.round(scale*100)+'%'}}function fit(){{scale=clamp(Math.min((v.clientWidth-80)/1580,(v.clientHeight-80)/1080),.28,1.15);x=Math.round((v.clientWidth-1580*scale)/2);y=Math.round((v.clientHeight-1080*scale)/2);apply()}}function zoom(ns,cx,cy){{const r=v.getBoundingClientRect(),old=scale,wx=(cx-r.left-x)/old,wy=(cy-r.top-y)/old;scale=clamp(ns,.28,2.2);x=cx-r.left-wx*scale;y=cy-r.top-wy*scale;apply()}}v.addEventListener('pointerdown',e=>{{drag=true;lx=e.clientX;ly=e.clientY;v.classList.add('dragging');v.setPointerCapture(e.pointerId)}});v.addEventListener('pointermove',e=>{{if(!drag)return;x+=e.clientX-lx;y+=e.clientY-ly;lx=e.clientX;ly=e.clientY;apply()}});v.addEventListener('pointerup',e=>{{drag=false;v.classList.remove('dragging');v.releasePointerCapture(e.pointerId)}});v.addEventListener('wheel',e=>{{e.preventDefault();zoom(scale*(e.deltaY<0?1.1:.9),e.clientX,e.clientY)}},{{passive:false}});document.querySelector('[data-action="in"]').onclick=()=>zoom(scale*1.18,innerWidth/2,innerHeight/2);document.querySelector('[data-action="out"]').onclick=()=>zoom(scale/1.18,innerWidth/2,innerHeight/2);document.querySelector('[data-action="fit"]').onclick=fit;document.querySelector('[data-action="reset"]').onclick=()=>{{scale=1;x=(v.clientWidth-1580)/2;y=(v.clientHeight-1080)/2;apply()}};addEventListener('resize',fit);fit()}})();
    </script></body></html>"""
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
