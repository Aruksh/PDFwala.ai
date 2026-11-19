import io
import os
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_PATH"] = "./test-data/test.db"
os.environ["STORAGE_PATH"] = "./test-data/uploads"

from app.main import app
from app.security import UnsafeURLError, validate_public_url


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def pdf_bytes(text="PDFwala sample document. This document contains useful sample text."):
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    result = document.tobytes()
    document.close()
    return result


def test_upload_job_and_results(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("sample.pdf", pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201
    document = response.json()
    assert document["pages"] == 1

    job = client.post("/api/jobs", json={"document_id": document["id"], "task": "summarize"})
    assert job.status_code == 202
    result = client.get(f"/api/jobs/{job.json()['id']}")
    assert result.json()["status"] == "completed"
    assert "sample text" in result.json()["result"]


def test_rejects_non_pdf_and_missing_question(client):
    upload = client.post(
        "/api/documents/upload",
        files={"file": ("notes.pdf", b"not a pdf", "application/pdf")},
    )
    assert upload.status_code == 422
    document = client.post(
        "/api/documents/upload",
        files={"file": ("sample.pdf", pdf_bytes(), "application/pdf")},
    ).json()
    response = client.post("/api/jobs", json={"document_id": document["id"], "task": "ask"})
    assert response.status_code == 422


def test_url_guard_blocks_local_targets():
    for url in ("http://127.0.0.1/admin", "http://localhost", "file:///etc/passwd"):
        with pytest.raises(UnsafeURLError):
            validate_public_url(url)


def test_preferences_roundtrip(client):
    response = client.put("/api/preferences", json={"preferences": {"language": "French"}})
    assert response.status_code == 200
    assert response.json()["language"] == "French"
