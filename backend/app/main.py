import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .config import settings
from .db import get_document, get_preference_values, initialize, list_documents, list_jobs, now, transaction
from .jobs import create_job, get_job
from .pdf_service import create_booklet, extract_links, inspect_pdf
from .security import UnsafeURLError, safe_http_client, validate_public_url


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class JobRequest(BaseModel):
    document_id: str
    task: str = Field(pattern="^(summarize|extract|ask|translate)$")
    question: str = Field(default="", max_length=1000)
    config: dict = Field(default_factory=dict)


class ImportRequest(BaseModel):
    url: str = Field(max_length=2000)


class PreferenceRequest(BaseModel):
    preferences: dict


def store_document(name: str, data: bytes, source: str) -> dict:
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {settings.max_upload_mb} MB limit.")
    try:
        pages, text = inspect_pdf(data, settings.max_pages)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    document_id = str(uuid.uuid4())
    safe_name = Path(name).name.replace("\x00", "")[:180]
    if not safe_name.lower().endswith(".pdf"):
        safe_name += ".pdf"
    stored_name = f"{document_id}.pdf"
    path = settings.storage_dir / stored_name
    path.write_bytes(data)
    try:
        with transaction() as db:
            db.execute(
                """INSERT INTO documents(id,name,stored_name,size,pages,extracted_text,source,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (document_id, safe_name, stored_name, len(data), pages, text, source, now()),
            )
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {
        "id": document_id,
        "name": safe_name,
        "size": len(data),
        "pages": pages,
        "source": source,
        "created_at": now(),
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "demo_mode": settings.demo_mode, "app": settings.app_name}


@app.get("/api/dashboard")
def dashboard():
    jobs = list_jobs()
    documents = list_documents()
    completed = sum(job["status"] == "completed" for job in jobs)
    return {
        "documents": documents[:6],
        "jobs": jobs[:8],
        "stats": {
            "documents": len(documents),
            "completed_jobs": completed,
            "pages_processed": sum(document["pages"] for document in documents),
            "active_jobs": sum(job["status"] in {"queued", "processing"} for job in jobs),
        },
    }


@app.post("/api/documents/upload", status_code=201)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(415, "Choose a PDF file.")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    return store_document(file.filename, data, "upload")


@app.post("/api/documents/import", status_code=201)
def import_document(body: ImportRequest):
    try:
        url = validate_public_url(body.url)
        with safe_http_client() as client:
            response = client.get(url)
            if 300 <= response.status_code < 400:
                destination = response.headers.get("location", "")
                parsed = urlparse(url)
                redirect_url = httpx.URL(url).join(destination)
                if redirect_url.host != parsed.hostname:
                    raise HTTPException(400, "Cross-host redirects are not allowed.")
                validate_public_url(str(redirect_url))
                response = client.get(str(redirect_url))
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").lower()
            if "application/pdf" in content_type or urlparse(url).path.lower().endswith(".pdf"):
                return store_document(Path(urlparse(url).path).name or "imported.pdf", response.content, "url")
            if "text/html" in content_type:
                soup = BeautifulSoup(response.text, "html.parser")
                title = soup.title.get_text(" ", strip=True) if soup.title else "Web import"
                text = soup.get_text(" ", strip=True)
                # HTML imports are stored as a simple readable PDF to preserve a consistent library format.
                import fitz

                pdf = fitz.open()
                page = pdf.new_page()
                page.insert_textbox(fitz.Rect(50, 50, 545, 790), f"{title}\n\n{text[:3500]}", fontsize=10)
                data = pdf.tobytes()
                pdf.close()
                return store_document(f"{title[:100]}.pdf", data, "url")
            raise HTTPException(415, "URL must point to a PDF or a readable HTML page.")
    except UnsafeURLError as exc:
        raise HTTPException(400, str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(400, f"Could not import URL: {exc}") from exc


@app.get("/api/documents")
def documents():
    return list_documents()


@app.post("/api/documents/{document_id}/extract-links")
def links(document_id: str):
    result = get_document(document_id)
    if result is None:
        raise HTTPException(404, "Document not found.")
    data = (settings.storage_dir / result["stored_name"]).read_bytes()
    extracted = extract_links(data)
    return {"document_id": document_id, "count": len(extracted), "links": extracted}


@app.get("/api/documents/{document_id}")
def document(document_id: str):
    result = get_document(document_id)
    if result is None:
        raise HTTPException(404, "Document not found.")
    result.pop("extracted_text", None)
    return result


@app.get("/api/documents/{document_id}/download")
def download_document(document_id: str):
    result = get_document(document_id)
    if result is None:
        raise HTTPException(404, "Document not found.")
    path = settings.storage_dir / result["stored_name"]
    if not path.is_file():
        raise HTTPException(404, "Stored document is unavailable.")
    return Response(
        content=path.read_bytes(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{Path(result["name"]).name}"'},
    )


@app.delete("/api/documents/{document_id}", status_code=204)
def delete_document(document_id: str):
    document = get_document(document_id)
    if document is None:
        raise HTTPException(404, "Document not found.")
    with transaction() as db:
        db.execute("DELETE FROM documents WHERE id=?", (document_id,))
    (settings.storage_dir / document["stored_name"]).unlink(missing_ok=True)
    return Response(status_code=204)


@app.post("/api/jobs", status_code=202)
def start_job(body: JobRequest, background: BackgroundTasks):
    document = get_document(body.document_id)
    if document is None:
        raise HTTPException(404, "Document not found.")
    if body.task == "ask" and not body.question.strip():
        raise HTTPException(422, "Add a question before starting the agent.")
    job_id = create_job(
        document["id"],
        document["name"],
        body.task,
        body.config,
        document["extracted_text"],
        body.question.strip(),
    )
    return get_job(job_id)


@app.get("/api/jobs")
def jobs():
    return list_jobs()


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    result = get_job(job_id)
    if result is None:
        raise HTTPException(404, "Job not found.")
    return result


@app.post("/api/booklet/{document_id}")
def booklet(document_id: str):
    document = get_document(document_id)
    if document is None:
        raise HTTPException(404, "Document not found.")
    data = (settings.storage_dir / document["stored_name"]).read_bytes()
    try:
        output = create_booklet(data)
    except Exception as exc:
        raise HTTPException(422, "Could not create a booklet from this PDF.") from exc
    filename = f"{Path(document['name']).stem}-booklet.pdf"
    return Response(
        content=output,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/preferences")
def preferences():
    return get_preference_values()


@app.put("/api/preferences")
def update_preferences(body: PreferenceRequest):
    allowed = {"language", "theme", "notifications", "demo_mode", "default_task"}
    unknown = set(body.preferences) - allowed
    if unknown:
        raise HTTPException(422, f"Unsupported preferences: {', '.join(sorted(unknown))}")
    with transaction() as db:
        for key, value in body.preferences.items():
            db.execute(
                "INSERT INTO preferences(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)),
            )
    return get_preference_values()


@app.get("/api/config")
def app_config():
    return {
        "app_name": settings.app_name,
        "demo_mode": settings.demo_mode,
        "max_upload_mb": settings.max_upload_mb,
        "max_pages": settings.max_pages,
        "tasks": ["summarize", "extract", "ask", "translate"],
    }
