from __future__ import annotations

from pathlib import Path
from typing import Any, Optional
import json
import sqlite3
import threading
import uuid
import shutil

from schemas import ResponseObject

BBASE_DIR = Path("./data")
FILES_DIR = BASE_DIR / "files"
DB_PATH = BASE_DIR / "store.db"

FILES_DIR.mkdir(parents=True, exist_ok=True)
BASE_DIR.mkdir(parents=True, exist_ok=True)

class SQLiteStore:
    """Process-local durable store"""

    def __init__(self, path: Path):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                file_id TEXT PRIMARY KEY,
                metadata_json TEXT NOT NULL
            );
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS responses (
                response_id TEXT PRIMARY KEY,
                response_json TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    def put_file(self, file_id: str, metadata: dict) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO files(file_id, metadata_json) VALUES(?, ?)",
                (file_id, json.dumps(metadata, ensure_ascii=False)),
            )
            self._conn.commit()

    def get_file(self, file_id: str) -> Optional[dict]:
        with self._lock:
            cur = self._conn.execute("SELECT metadata_json FROM files WHERE file_id = ?", (file_id,))
            row = cur.fetchone()
            if not row:
                return None
            return json.loads(row[0])

    def put_response(self, response: ResponseObject) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO responses(response_id, response_json) VALUES(?, ?)",
                (response.id, response.model_dump_json()),
            )
            self._conn.commit()

    def get_response(self, response_id: str) -> Optional[ResponseObject]:
        with self._lock:
            cur = self._conn.execute("SELECT response_json FROM responses WHERE response_id = ?", (response_id,))
            row = cur.fetchone()
            if not row:
                return None
            return ResponseObject.model_validate_json(row[0])


STORE = SQLiteStore(DB_PATH)


def save_uploaded_file(filename: str, content_type: str, file_obj) -> dict:
    import mimetypes

    file_id = str(uuid.uuid4())
    file_dir = FILES_DIR / file_id
    file_dir.mkdir(parents=True, exist_ok=True)

    file_path = file_dir / filename

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file_obj, f)

    detected_type, _ = mimetypes.guess_type(filename)
    normalized_type = content_type or detected_type or "application/octet-stream"

    metadata = {
        "file_id": file_id,
        "name": filename,
        "content_type": normalized_type,
        "path": str(file_path),
        "size": file_path.stat().st_size,
    }

    STORE.put_file(file_id, metadata)
    return metadata


def get_file_metadata(file_id: str) -> dict | None:
    return STORE.get_file(file_id)


def put_response(resp: ResponseObject) -> None:
    STORE.put_response(resp)


def get_response(response_id: str) -> Optional[ResponseObject]:
    return STORE.get_response(response_id)



def save_uploaded_file(filename: str, content_type: str, file_obj) -> dict:
    import mimetypes

    file_id = str(uuid.uuid4())
    file_dir = FILES_DIR / file_id
    file_dir.mkdir(parents=True, exist_ok=True)

    file_path = file_dir / filename

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file_obj, f)

    # Normalize / detect content type
    detected_type, _ = mimetypes.guess_type(filename)

    normalized_type = content_type or detected_type or "application/octet-stream"

    # only for test: enforce allowed types about csv
    ALLOWED_TYPES = {
        "text/csv",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }

    if normalized_type not in ALLOWED_TYPES:
        normalized_type = detected_type or "application/octet-stream"

    metadata = {
        "file_id": file_id,
        "name": filename,
        "content_type": normalized_type,
        "path": str(file_path),
        "size": file_path.stat().st_size,
    }

    FILES[file_id] = metadata
    return metadata


def get_file_metadata(file_id: str) -> dict | None:
    return FILES.get(file_id)