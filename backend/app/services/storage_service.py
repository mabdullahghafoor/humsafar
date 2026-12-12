"""
File storage for voice messages (Task 4.3), medical records (Task 5.1), clips (Task 6.4) and reports (Task 7.2). Same pattern as push / SMS: one small class (local disk).
Files are named by a random key, never by what the user sent.

F-26: Render wipes the disk on every redeploy, so each saved file is ALSO copied into the stored_files table (the callers already
encrypt it, except voice audio). If a file is missing on disk, path() brings it back from the database.
"""

import logging
import os
import uuid
from pathlib import Path

from app.core.config import get_settings

log = logging.getLogger("humsafar.storage")

SESSION_FACTORY = None  # tests put a session for the test database here; None = the normal app database


def _session():
    if SESSION_FACTORY is not None:
        return SESSION_FACTORY()
    from app.core.database import SessionLocal

    return SessionLocal()


def _db_put(kind: str, key: str, data: bytes) -> None:
    """Keep a durable copy. A problem here is logged, never raised: the file is still on disk."""
    try:
        from app.models import StoredFile

        with _session() as s:
            s.merge(StoredFile(kind=kind, file_key=key, data=data, size_bytes=len(data)))
            s.commit()
    except Exception:
        log.warning("could not keep a database copy of %s/%s", kind, key, exc_info=True)


def _db_get(kind: str, key: str) -> bytes | None:
    try:
        from app.models import StoredFile

        with _session() as s:
            row = s.get(StoredFile, (kind, key))
            return bytes(row.data) if row is not None else None
    except Exception:
        log.warning("could not read the database copy of %s/%s", kind, key, exc_info=True)
        return None


def _db_delete(kind: str, key: str) -> None:
    try:
        from app.models import StoredFile

        with _session() as s:
            row = s.get(StoredFile, (kind, key))
            if row is not None:
                s.delete(row)
                s.commit()
    except Exception:
        log.warning("could not delete the database copy of %s/%s", kind, key, exc_info=True)


def _valid(key: str) -> bool:
    return bool(key) and "/" not in key and "\\" not in key and ".." not in key


class LocalStorage:
    def __init__(self, root: str, kind: str = "voice"):
        self.root = Path(root)
        self.kind = kind

    def save(self, data: bytes, ext: str) -> str:
        self.root.mkdir(parents=True, exist_ok=True)
        key = f"{uuid.uuid4().hex}{ext}"
        tmp = self.root / (key + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, self.root / key)  # a half-written file is never visible under its real name
        _db_put(self.kind, key, data)  # F-26: survives a redeploy
        return key

    def path(self, key: str) -> Path | None:
        if not _valid(key):
            return None
        p = self.root / key
        if p.is_file():
            return p
        data = _db_get(self.kind, key)  # F-26: the disk was wiped, bring the file back
        if data is None:
            return None
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.root / (key + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, p)
        return p

    def delete(self, key: str) -> None:
        if not _valid(key):
            return
        (self.root / key).unlink(missing_ok=True)
        _db_delete(self.kind, key)


def get_storage(kind: str = "voice") -> LocalStorage:
    """`kind`: voice (Task 4.3), records (Task 5.1), clips (Task 6.4) or reports (Task 7.2). Each has its own folder, outside the repo by default."""
    s = get_settings()
    configured = {"records": s.RECORDS_STORAGE_DIR, "clips": s.CLIPS_STORAGE_DIR, "reports": s.REPORTS_STORAGE_DIR}.get(kind, s.VOICE_STORAGE_DIR)
    name = kind if kind in ("records", "clips", "reports") else "voice"
    return LocalStorage(configured or str(Path.home() / "humsafar_uploads" / kind), name)
