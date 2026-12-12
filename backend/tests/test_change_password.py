"""SEC-07 tests: POST /auth/change-password."""

from app.core import ratelimit
from app.core.config import get_settings

OLD = "correct-horse-9"
NEW = "purple-Walrus-42"
EMAIL = "change.pw@example-mail.com"
GOOD = {"email": EMAIL, "phone": "0300 7654321", "password": OLD, "full_name": "Change Pw", "role": "guardian"}


def _login(client, password):
    return client.post("/auth/login", json={"email": EMAIL, "password": password})


def _signed_in(client):
    assert client.post("/auth/register", json=GOOD).status_code == 201
    r = _login(client, OLD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _change(client, headers, current, new):
    return client.post("/auth/change-password", json={"current_password": current, "new_password": new}, headers=headers)


def _code(resp):
    return resp.json()["error"]["code"]


def test_the_new_password_works_and_the_old_one_does_not(client, db):
    headers = _signed_in(client)
    r = _change(client, headers, OLD, NEW)
    assert r.status_code == 200, r.text
    assert r.json()["changed"] is True
    assert _login(client, OLD).status_code == 401
    assert _login(client, NEW).status_code == 200


def test_a_wrong_current_password_is_403_and_changes_nothing(client, db):
    headers = _signed_in(client)
    r = _change(client, headers, "not-my-password", NEW)
    assert r.status_code == 403 and _code(r) == "WRONG_PASSWORD", r.text  # never 401: the app must not sign the person out
    assert _login(client, OLD).status_code == 200


def test_the_new_password_must_be_different(client, db):
    headers = _signed_in(client)
    r = _change(client, headers, OLD, OLD)
    assert r.status_code == 422 and _code(r) == "PASSWORD_UNCHANGED", r.text


def test_the_new_password_follows_the_registration_rules(client, db):
    headers = _signed_in(client)
    for bad in ("short1", "12345678", "Password"):
        r = _change(client, headers, OLD, bad)
        assert r.status_code == 422 and _code(r) == "VALIDATION_ERROR", (bad, r.text)
        assert r.json()["error"]["details"]["fields"][0]["field"] == "new_password"
    assert _login(client, OLD).status_code == 200


def test_signing_in_is_required(client, db):
    r = client.post("/auth/change-password", json={"current_password": OLD, "new_password": NEW})
    assert r.status_code in (401, 403)


def test_the_answer_carries_new_tokens_and_the_old_token_stops(client, db):
    headers = _signed_in(client)
    r = _change(client, headers, OLD, NEW)
    assert r.status_code == 200
    fresh = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/auth/me", headers=headers).status_code == 401  # SEC-06: the old token is revoked
    assert client.get("/auth/me", headers=fresh).status_code == 200


def test_wrong_tries_lock_even_the_right_password(client, db, monkeypatch):
    headers = _signed_in(client)
    monkeypatch.setattr(get_settings(), "RATE_LIMIT_ENABLED", True)  # the other tests run with limits off
    ratelimit.reset()
    for _ in range(get_settings().LOGIN_FAIL_LIMIT):
        assert _change(client, headers, "wrong-password-1", NEW).status_code == 403
    r = _change(client, headers, OLD, NEW)
    assert r.status_code == 429 and _code(r) == "TOO_MANY_REQUESTS", r.text
    ratelimit.reset()
