import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import settings


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    settings.database_file.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.database_file, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


@contextmanager
def transaction():
    connection = connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize() -> None:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    with transaction() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, stored_name TEXT NOT NULL,
                size INTEGER NOT NULL, pages INTEGER NOT NULL DEFAULT 0,
                extracted_text TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'upload',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                title TEXT NOT NULL, task TEXT NOT NULL, status TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0, config TEXT NOT NULL DEFAULT '{}',
                result TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            );
            """
        )
        defaults = {
            "language": "English",
            "theme": "light",
            "notifications": True,
            "demo_mode": settings.demo_mode,
            "default_task": "summarize",
        }
        for key, value in defaults.items():
            db.execute("INSERT OR IGNORE INTO preferences(key, value) VALUES (?, ?)", (key, json.dumps(value)))


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def get_document(document_id: str) -> dict[str, Any] | None:
    with transaction() as db:
        row = db.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone()
        return row_to_dict(row)


def list_documents() -> list[dict[str, Any]]:
    with transaction() as db:
        rows = db.execute(
            """SELECT d.id,d.name,d.size,d.pages,d.source,d.created_at,
               (SELECT count(*) FROM jobs j WHERE j.document_id=d.id) AS job_count
               FROM documents d ORDER BY d.created_at DESC"""
        ).fetchall()
        return [dict(row) for row in rows]


def list_jobs() -> list[dict[str, Any]]:
    with transaction() as db:
        rows = db.execute(
            """SELECT j.*,d.name AS document_name FROM jobs j
               JOIN documents d ON d.id=j.document_id ORDER BY j.created_at DESC"""
        ).fetchall()
        return [serialize_job(dict(row)) for row in rows]


def serialize_job(job: dict[str, Any]) -> dict[str, Any]:
    job["config"] = json.loads(job["config"])
    return job


def get_preference_values() -> dict[str, Any]:
    with transaction() as db:
        return {r["key"]: json.loads(r["value"]) for r in db.execute("SELECT * FROM preferences")}
