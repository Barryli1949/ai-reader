from __future__ import annotations

import re
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pdfplumber
from pypdf import PdfReader, PdfWriter


logging.getLogger("pypdf").setLevel(logging.ERROR)


@dataclass(frozen=True)
class Section:
    title: str
    start_page: int
    end_page: int
    level: int = 1


def clean_title(value: str, fallback: str = "未命名章节") -> str:
    value = str(value or "").replace("\x00", "")
    value = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value or fallback


def slugify(value: str, fallback: str = "section") -> str:
    value = clean_title(value, fallback)
    value = re.sub(r"[\\/:*?\"<>|#]+", "-", value.strip())
    value = re.sub(r"[\x00-\x1f\x7f]", "", value)
    value = re.sub(r"\s+", "-", value)
    value = value.strip(".-")
    return value[:80] or fallback


def page_count(pdf_path: Path) -> int:
    return len(PdfReader(str(pdf_path)).pages)


def _flatten_outline(reader: PdfReader, outline: list[Any], level: int = 1) -> list[tuple[str, int, int]]:
    rows: list[tuple[str, int, int]] = []
    for item in outline:
        if isinstance(item, list):
            rows.extend(_flatten_outline(reader, item, level + 1))
            continue
        try:
            page_index = reader.get_destination_page_number(item)
            title = clean_title(str(getattr(item, "title", "") or "未命名章节"))
            rows.append((title, page_index + 1, level))
        except Exception:
            continue
    return rows


def inspect_pdf(pdf_path: Path) -> tuple[int, list[Section]]:
    reader = PdfReader(str(pdf_path))
    pages = len(reader.pages)
    outline = _flatten_outline(reader, list(reader.outline or []))
    outline = [(title, page, level) for title, page, level in outline if 1 <= page <= pages]
    outline.sort(key=lambda row: row[1])
    sections: list[Section] = []
    for index, (title, start, level) in enumerate(outline):
        next_start = outline[index + 1][1] if index + 1 < len(outline) else pages + 1
        end = max(start, next_start - 1)
        sections.append(Section(title=clean_title(title), start_page=start, end_page=end, level=level))
    return pages, sections


def auto_sections(total_pages: int, chunk_pages: int = 15) -> list[Section]:
    sections: list[Section] = []
    start = 1
    index = 1
    while start <= total_pages:
        end = min(total_pages, start + chunk_pages - 1)
        sections.append(Section(clean_title(f"自动分段 {index}"), start, end, 1))
        start = end + 1
        index += 1
    return sections


def write_outline(book_dir: Path, total_pages: int, sections: list[Section], used_outline: bool) -> None:
    rows = [
        "# 全书结构",
        "",
        f"- PDF 页数：{total_pages}",
        f"- 拆分来源：{'PDF 书签' if used_outline else '自动分页，已生成 ranges.csv 供人工调整'}",
        "",
        "| 序号 | 标题 | 页码 |",
        "| --- | --- | --- |",
    ]
    for idx, section in enumerate(sections, 1):
        rows.append(f"| {idx} | {section.title} | p{section.start_page}-{section.end_page} |")
    (book_dir / "00-outline.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def write_ranges(book_dir: Path, sections: list[Section]) -> None:
    lines = ["title,start_page,end_page"]
    lines.extend(f'"{s.title}",{s.start_page},{s.end_page}' for s in sections)
    (book_dir / "ranges.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def split_pdf(pdf_path: Path, sections: list[Section], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(str(pdf_path))
    paths: list[Path] = []
    for idx, section in enumerate(sections, 1):
        writer = PdfWriter()
        for page in range(section.start_page - 1, section.end_page):
            writer.add_page(reader.pages[page])
        name = f"{idx:02d}-{slugify(section.title)}-p{section.start_page}-{section.end_page}.pdf"
        out_path = out_dir / name
        with out_path.open("wb") as file:
            writer.write(file)
        paths.append(out_path)
    return paths


def extract_section_text(pdf_path: Path, section: Section) -> str:
    chunks: list[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page_number in range(section.start_page, section.end_page + 1):
            if page_number > len(pdf.pages):
                break
            text = pdf.pages[page_number - 1].extract_text() or ""
            chunks.append(f"\n\n## Page {page_number}\n\n{text.strip()}")
    return "\n".join(chunks).strip()


def extract_texts(pdf_path: Path, sections: list[Section], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for idx, section in enumerate(sections, 1):
        text = extract_section_text(pdf_path, section)
        name = f"{idx:02d}-{slugify(section.title)}-p{section.start_page}-{section.end_page}.md"
        path = out_dir / name
        path.write_text(f"# {section.title}\n\n{text}\n", encoding="utf-8")
        paths.append(path)
    return paths
