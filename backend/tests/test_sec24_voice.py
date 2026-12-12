"""SEC-24 tests: voice messages are encrypted at rest; SEC-31: no-store on every response."""

import uuid

from app.models import Message
from app.services import storage_service
from tests.conftest import forget_stored_copies  # noqa: F401
from tests.test_linkage import auth
from tests.test_messaging import M4A, msgteam, push, voice, voice_dir  # noqa: F401  (fixtures are used by name)


def test_the_saved_voice_file_is_encrypted_and_still_plays(client, voice_dir):
    t = msgteam(client)
    m = voice(client, t["pt"], t["dep"]).json()
    files = list(voice_dir.iterdir())
    assert len(files) == 1
    stored = files[0].read_bytes()
    assert stored[:3] == b"HV1"  # the same envelope as records and clips
    assert M4A[:24] not in stored and b"ftyp" not in stored  # no readable audio on disk
    for who in ("dt", "pt"):
        a = client.get(m["content_url"], headers=auth(t[who]))
        assert a.status_code == 200 and a.content == M4A


def test_a_voice_file_saved_before_the_change_still_plays(client, db, voice_dir):
    t = msgteam(client)
    key = storage_service.get_storage().save(M4A, ".m4a")  # an old, unencrypted file
    row = Message(sender_id=uuid.UUID(t["pid"]), receiver_id=uuid.UUID(t["dep"]), type="priority_voice", content_url=key, duration_s=5)
    db.add(row)
    db.commit()
    a = client.get(f"/messages/{row.message_id}/audio", headers=auth(t["dt"]))
    assert a.status_code == 200 and a.content == M4A


def test_every_response_says_no_store(client):
    for r in (client.get("/health"), client.get("/auth/me"), client.get("/does-not-exist")):
        assert r.headers["cache-control"] == "no-store"
