import json
import uuid

from .db import now, transaction
from .pdf_service import answer_document_question, summarize


def create_job(document_id: str, document_name: str, task: str, config: dict, text: str, question: str = "") -> str:
    job_id = str(uuid.uuid4())
    timestamp = now()
    with transaction() as db:
        db.execute(
            """INSERT INTO jobs(id,document_id,title,task,status,progress,config,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                job_id,
                document_id,
                f"{task.title()} · {document_name}",
                task,
                "processing",
                15,
                json.dumps({**config, "question": question}),
                timestamp,
                timestamp,
            ),
        )
    try:
        with transaction() as db:
            db.execute("UPDATE jobs SET progress=55,updated_at=? WHERE id=?", (now(), job_id))
        if task == "summarize":
            result = summarize(text, int(config.get("sentences", 6)))
        elif task == "extract":
            result = text[:40000] if text else "No selectable text was found in this PDF."
        elif task == "ask":
            result = answer_document_question(text, question)
        elif task == "translate":
            result = (
                "Translation preview is ready. Connect a translation provider in Settings to translate "
                "the extracted text into another language.\n\n" + summarize(text, 4)
            )
        else:
            raise ValueError("Unsupported task.")
        with transaction() as db:
            db.execute(
                "UPDATE jobs SET status='completed',progress=100,result=?,updated_at=? WHERE id=?",
                (result, now(), job_id),
            )
    except Exception as exc:
        with transaction() as db:
            db.execute(
                "UPDATE jobs SET status='failed',progress=100,error=?,updated_at=? WHERE id=?",
                (str(exc)[:500], now(), job_id),
            )
    return job_id


def get_job(job_id: str) -> dict | None:
    with transaction() as db:
        row = db.execute(
            """SELECT j.*,d.name AS document_name FROM jobs j
               JOIN documents d ON d.id=j.document_id WHERE j.id=?""",
            (job_id,),
        ).fetchone()
        if not row:
            return None
        job = dict(row)
        job["config"] = json.loads(job["config"])
        return job
