from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .ai import AISettings
from .paths import outputs_dir, static_dir
from .pipeline import JOBS, create_job, get_job, run_job, save_pdf_from_url, save_uploaded_pdf


def create_app() -> FastAPI:
    app = FastAPI(title="BookLab AI Reader", version="0.1.0")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/jobs")
    async def create_book_job(
        background: BackgroundTasks,
        file: Optional[UploadFile] = File(default=None),
        pdf_url: str = Form(default=""),
        book_title: str = Form(default=""),
        api_base_url: str = Form(default=""),
        api_key: str = Form(default=""),
        model: str = Form(default=""),
        reasoning_effort: str = Form(default=""),
        enable_thinking: str = Form(default=""),
        custom_prompt: str = Form(default=""),
        output_dir: str = Form(default=""),
    ) -> dict[str, object]:
        base_url = api_base_url or os.environ.get("OPENAI_BASE_URL", "")
        key = api_key or os.environ.get("OPENAI_API_KEY", "")
        model_name = model or os.environ.get("OPENAI_MODEL", "")
        if not base_url or not key or not model_name:
            raise HTTPException(status_code=400, detail="API Base URL、API Key、Model 都不能为空。")
        if not file and not pdf_url:
            raise HTTPException(status_code=400, detail="请上传 PDF 或输入 PDF URL。")

        job = create_job(book_title)
        if file:
            suffix = Path(file.filename or "input.pdf").suffix or ".pdf"
            temp = Path(tempfile.gettempdir()) / f"booklab-{job.id}{suffix}"
            temp.write_bytes(await file.read())
            pdf_path = save_uploaded_pdf(temp, job.id)
        else:
            pdf_path = await save_pdf_from_url(pdf_url, job.id)

        settings = AISettings(
            base_url=base_url,
            api_key=key,
            model=model_name,
            reasoning_effort=reasoning_effort,
            enable_thinking=enable_thinking.lower() in {"1", "true", "on", "yes"},
            custom_prompt=custom_prompt,
        )
        output_root = Path(output_dir).expanduser().resolve() if output_dir.strip() else None
        background.add_task(run_job, job, pdf_path, settings, output_root)
        return job.public()

    @app.get("/api/jobs")
    def list_jobs() -> list[dict[str, object]]:
        return [job.public() for job in JOBS.values()]

    @app.get("/api/jobs/{job_id}")
    def read_job(job_id: str) -> dict[str, object]:
        job = get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return job.public()

    @app.get("/api/jobs/{job_id}/files/{path:path}")
    def serve_job_file(job_id: str, path: str):
        job = get_job(job_id)
        if not job or not job.result_dir:
            raise HTTPException(status_code=404, detail="Job not found")
        root = Path(job.result_dir).resolve()
        target = (root / path).resolve()
        if not str(target).startswith(str(root)) or not target.exists() or not target.is_file():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(target)

    @app.get("/books/{path:path}")
    def serve_book(path: str):
        target = (outputs_dir() / "books" / path).resolve()
        root = (outputs_dir() / "books").resolve()
        if not str(target).startswith(str(root)) or not target.exists() or not target.is_file():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(target)

    app.mount("/", StaticFiles(directory=static_dir(), html=True), name="static")
    return app


app = create_app()
