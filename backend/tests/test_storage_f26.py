"""F-26: stored files survive a redeploy (the disk is wiped, the database copy brings the file back)."""

from sqlalchemy import select

from app.models import StoredFile
from app.services.storage_service import LocalStorage


def test_file_comes_back_after_the_disk_is_wiped(tmp_path, db):
    store = LocalStorage(str(tmp_path), "records")
    key = store.save(b"secret bytes", ".bin")
    (tmp_path / key).unlink()  # what a Render redeploy does
    p = store.path(key)
    assert p is not None and p.read_bytes() == b"secret bytes"


def test_delete_removes_the_file_and_its_database_copy(tmp_path, db):
    store = LocalStorage(str(tmp_path), "records")
    key = store.save(b"x", ".bin")
    store.delete(key)
    assert store.path(key) is None
    db.expire_all()
    assert db.scalar(select(StoredFile).where(StoredFile.file_key == key)) is None


def test_unsafe_or_unknown_key_gives_nothing(tmp_path, db):
    store = LocalStorage(str(tmp_path), "records")
    assert store.path("") is None and store.path("../etc") is None and store.path("nope.bin") is None


def test_two_kinds_do_not_mix(tmp_path, db):
    a = LocalStorage(str(tmp_path / "a"), "records")
    b = LocalStorage(str(tmp_path / "b"), "clips")
    key = a.save(b"one", ".bin")
    (tmp_path / "a" / key).unlink()
    assert b.path(key) is None  # same key, other kind: nothing to restore
    assert a.path(key) is not None
