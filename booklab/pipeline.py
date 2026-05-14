from __future__ import annotations

import shutil
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

import httpx

from .ai import AIClient, AISettings, SYSTEM_ZH, chapter_prompt, digest_prompt, mindmap_prompt, parse_json_object, part_prompt
from .paths import outputs_dir, uploads_dir
from .pdf_tools import Section, auto_sections, extract_texts, inspect_pdf, slugify, split_pdf, write_outline, write_ranges
from .renderers import write_index, write_mindmap, write_reader_launcher, write_reader_pages


JobState = Literal["queued", "running", "needs_ranges", "done", "error"]


@dataclass
class Job:
    id: str
    state: JobState = "queued"
    message: str = "等待开始"
    progress: int = 0
    book_title: str = ""
    result_dir: str | None = None
    reader_url: str | None = None
    error: str | None = None
    warnings: list[str] = field(default_factory=list)

    def public(self) -> dict[str, object]:
        return asdict(self)


JOBS: dict[str, Job] = {}


def create_job(book_title: str = "") -> Job:
    job = Job(id=uuid.uuid4().hex[:12], book_title=book_title)
    JOBS[job.id] = job
    return job


def get_job(job_id: str) -> Job | None:
    return JOBS.get(job_id)


def set_progress(job: Job, progress: int, message: str) -> None:
    job.progress = progress
    job.message = message


async def save_pdf_from_url(url: str, job_id: str) -> Path:
    path = uploads_dir() / job_id / "input.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        path.write_bytes(response.content)
    return path


def save_uploaded_pdf(source: Path, job_id: str) -> Path:
    path = uploads_dir() / job_id / "input.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, path)
    return path


def normalize_book_title(title: str, pdf_path: Path) -> str:
    value = title.strip() if title else pdf_path.stem
    return slugify(value, fallback="未命名书籍")


async def run_job(job: Job, pdf_path: Path, settings: AISettings, output_root: Path | None = None) -> None:
    try:
        job.state = "running"
        client = AIClient(settings)
        book_title = normalize_book_title(job.book_title, pdf_path)
        job.book_title = book_title
        root = output_root or outputs_dir()
        book_dir = root / "books" / book_title
        if book_dir.exists():
            shutil.rmtree(book_dir)
        for folder in ["01-split-pdfs", "02-text", "03-chapter-notes", "04-part-notes", "05-final", "06-reader"]:
            (book_dir / folder).mkdir(parents=True, exist_ok=True)

        set_progress(job, 5, "检查 PDF 页数和书签")
        total_pages, outline_sections = inspect_pdf(pdf_path)
        used_outline = bool(outline_sections)
        sections = outline_sections if used_outline else auto_sections(total_pages)
        if not used_outline:
            job.warnings.append("PDF 没有可用书签，已按页数自动拆分，并生成 ranges.csv 供人工调整。")
            job.state = "needs_ranges"
        write_outline(book_dir, total_pages, sections, used_outline)
        write_ranges(book_dir, sections)

        set_progress(job, 12, "拆分 PDF")
        split_pdf(pdf_path, sections, book_dir / "01-split-pdfs")

        set_progress(job, 22, "提取文本")
        text_paths = extract_texts(pdf_path, sections, book_dir / "02-text")

        chapter_notes: list[str] = []
        for idx, (section, text_path) in enumerate(zip(sections, text_paths), 1):
            set_progress(job, 25 + int(idx / max(1, len(sections)) * 42), f"生成章节笔记：{section.title}")
            source = text_path.read_text(encoding="utf-8")
            note = await client.chat(SYSTEM_ZH, chapter_prompt(section.title, source, settings.custom_prompt))
            chapter_notes.append(note)
            note_path = book_dir / "03-chapter-notes" / f"{idx:02d}-{slugify(section.title)}.md"
            note_path.write_text(note + "\n", encoding="utf-8")

        set_progress(job, 70, "生成模块总结")
        part_notes: list[str] = []
        groups = split_groups(list(enumerate(chapter_notes, 1)), 4)
        for idx, group in enumerate(groups, 1):
            material = "\n\n".join(note for _, note in group)
            part = await client.chat(SYSTEM_ZH, part_prompt(f"第 {idx} 部分", material, settings.custom_prompt))
            part_notes.append(part)
            (book_dir / "04-part-notes" / f"{idx:02d}-part-{idx}.md").write_text(part + "\n", encoding="utf-8")

        set_progress(job, 82, "生成整书速读稿")
        digest_material = "\n\n".join(chapter_notes + part_notes)
        digest = await client.chat(SYSTEM_ZH, digest_prompt(book_title, digest_material, settings.custom_prompt))
        (book_dir / "05-final" / f"{book_title}-速读.md").write_text(digest + "\n", encoding="utf-8")

        set_progress(job, 90, "生成思维导图")
        mindmap_text = await client.chat(SYSTEM_ZH, mindmap_prompt(book_title, digest_material, settings.custom_prompt))
        try:
            mindmap = parse_json_object(mindmap_text)
        except Exception:
            mindmap = fallback_mindmap(book_title, sections)
            job.warnings.append("模型返回的思维导图 JSON 无法解析，已使用章节结构生成基础导图。")
        write_mindmap(book_dir, mindmap)

        set_progress(job, 95, "生成 HTML 阅读层")
        write_index(book_dir, book_title, sections)
        write_reader_pages(book_dir)
        write_reader_launcher(book_dir)

        job.state = "done"
        job.progress = 100
        job.message = "阅读包生成完成"
        job.result_dir = str(book_dir)
        job.reader_url = f"/api/jobs/{job.id}/files/05-final/index.html"
    except Exception as exc:
        job.state = "error"
        job.error = str(exc)
        print(f"Job {job.id} failed: {exc}", flush=True)
        job.message = "处理失败"


def split_groups(items: list[tuple[int, str]], group_count: int) -> list[list[tuple[int, str]]]:
    if not items:
        return []
    size = max(1, (len(items) + group_count - 1) // group_count)
    return [items[i : i + size] for i in range(0, len(items), size)]


def fallback_mindmap(book_title: str, sections: list[Section]) -> dict[str, object]:
    items = [{"title": s.title, "description": f"页码 p{s.start_page}-{s.end_page}"} for s in sections[:20]]
    groups = [items[i : i + 5] for i in range(0, min(len(items), 20), 5)]
    sides = ["left", "left", "right", "right"]
    branches = []
    for idx, group in enumerate(groups[:4]):
        branches.append({"side": sides[idx], "title": f"第 {idx + 1} 组", "summary": "按 PDF 结构自动生成", "items": group})
    return {"title": book_title, "subtitle": "AI 速读结构图", "branches": branches}
