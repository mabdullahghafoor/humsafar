"""SEC-06 tests: POST /auth/logout and the token_version check."""

import jwt

from app.core.config import get_settings
from app.core.security import decode_token

OLD = "correct-horse-9"
NEW = "purple-Walrus-42"
EMAIL = "logout.test@example-mail.com"
GOOD = {"email": EMAIL, "phone": "0300 1112223", "password": OLD, "full_name": "Logout Test", "role": "guardian"}


def _register(client):
    assert client.post("/auth/register", json=GOOD).status_code == 201


def _login(client, password=OLD):
    r = client.post("/auth/login", json={"email": EMAIL, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _code(resp):
    return resp.json()["error"]["code"]


def test_logout_stops_the_access_and_refresh_tokens(client, db):
    _register(client)
    t = _login(client)
    assert client.get("/auth/me", headers=_bearer(t["access_token"])).status_code == 200
    r = client.post("/auth/logout", headers=_bearer(t["access_token"]))
    assert r.status_code == 200 and r.json() == {"logged_out": True}
    me = client.get("/auth/me", headers=_bearer(t["access_token"]))
    assert me.status_code == 401 and _code(me) == "TOKEN_REVOKED"
    ref = client.post("/auth/refresh", json={"refresh_token": t["refresh_token"]})
    assert ref.status_code == 401 and _code(ref) == "TOKEN_REVOKED"


def test_signing_in_again_after_logout_works(client, db):
    _register(client)
    t = _login(client)
    client.post("/auth/logout", headers=_bearer(t["access_token"]))
    fresh = _login(client)
    assert client.get("/auth/me", headers=_bearer(fresh["access_token"])).status_code == 200


def test_logout_needs_a_token(client, db):
    r = client.post("/auth/logout")
    assert r.status_code in (401, 403)


def test_logout_signs_out_every_phone(client, db):
    _register(client)
    phone_a = _login(client)
    phone_b = _login(client)
    client.post("/auth/logout", headers=_bearer(phone_a["access_token"]))
    me = client.get("/auth/me", headers=_bearer(phone_b["access_token"]))
    assert me.status_code == 401 and _code(me) == "TOKEN_REVOKED"


def test_refresh_still_gives_a_working_pair(client, db):
    _register(client)
    t = _login(client)
    r = client.post("/auth/refresh", json={"refresh_token": t["refresh_token"]})
    assert r.status_code == 200, r.text
    assert client.get("/auth/me", headers=_bearer(r.json()["access_token"])).status_code == 200


def test_changing_the_password_signs_out_the_other_phones(client, db):
    _register(client)
    phone_a = _login(client)
    phone_b = _login(client)
    r = client.post(
        "/auth/change-password",
        json={"current_password": OLD, "new_password": NEW},
        headers=_bearer(phone_a["access_token"]),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["access_token"] and body["refresh_token"] and body["expires_in"]
    # the phone that changed the password gets a fresh pair and stays signed in
    assert client.get("/auth/me", headers=_bearer(body["access_token"])).status_code == 200
    assert client.post("/auth/refresh", json={"refresh_token": body["refresh_token"]}).status_code == 200
    # the old tokens of both phones are dead
    for old in (phone_a, phone_b):
        me = client.get("/auth/me", headers=_bearer(old["access_token"]))
        assert me.status_code == 401 and _code(me) == "TOKEN_REVOKED"
        ref = client.post("/auth/refresh", json={"refresh_token": old["refresh_token"]})
        assert ref.status_code == 401 and _code(ref) == "TOKEN_REVOKED"


def test_tokens_from_before_this_feature_still_work(client, db):
    _register(client)
    t = _login(client)
    payload = decode_token(t["access_token"], "access")
    payload.pop("tv", None)  # an old token has no tv claim
    s = get_settings()
    legacy = jwt.encode(payload, s.JWT_SECRET_KEY, algorithm=s.JWT_ALGORITHM)
    assert client.get("/auth/me", headers=_bearer(legacy)).status_code == 200
