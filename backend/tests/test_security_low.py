"""Tests for the low security items SEC-13, SEC-16, SEC-17 and SEC-18 (no database needed)."""

import asyncio
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from starlette.requests import Request

from app.core import ratelimit
from app.core.bodylimit import BodySizeLimitMiddleware
from app.core.errors import AppError
from app.schemas.auth import RegisterRequest


# ---------------------------------------------------------------- SEC-13: common passwords
def _register(password):
    return RegisterRequest(email="a@example.com", phone="03001234567", password=password, full_name="Test User", role="guardian")


@pytest.mark.parametrize("password", ["12345678", "password", "PASSWORD", "Qwerty123", "iloveyou", "Humsafar123"])
def test_common_passwords_are_refused(password):
    with pytest.raises(ValidationError) as e:
        _register(password)
    assert "too common" in str(e.value)


@pytest.mark.parametrize("password", ["Demo-Humsafar-2026", "kT7#mQ9z", "correct horse battery"])
def test_normal_passwords_are_accepted(password):
    assert _register(password).password == password


# ---------------------------------------------------------------- SEC-16: the caller's address
def _request(xff, client="10.0.0.1"):
    headers = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({"type": "http", "headers": headers, "client": (client, 1234)})


def _settings(monkeypatch, trust=True, hops=1, header=""):
    monkeypatch.setattr(ratelimit, "get_settings", lambda: SimpleNamespace(TRUST_PROXY_HEADERS=trust, TRUSTED_PROXY_HOPS=hops, CLIENT_IP_HEADER=header, RATE_LIMIT_ENABLED=True))


def test_the_address_is_read_from_the_end_not_the_start(monkeypatch):
    _settings(monkeypatch, hops=1)
    assert ratelimit.client_ip(_request("6.6.6.6, 203.0.113.5")) == "203.0.113.5"  # the faked first value is ignored


def test_two_proxies_in_front_means_second_from_the_end(monkeypatch):
    _settings(monkeypatch, hops=2)
    assert ratelimit.client_ip(_request("6.6.6.6, 203.0.113.5, 172.16.0.9")) == "203.0.113.5"


def test_a_single_value_and_too_many_hops_do_not_crash(monkeypatch):
    _settings(monkeypatch, hops=3)
    assert ratelimit.client_ip(_request("203.0.113.5")) == "203.0.113.5"


def test_the_header_is_ignored_when_proxy_is_not_trusted(monkeypatch):
    _settings(monkeypatch, trust=False)
    assert ratelimit.client_ip(_request("6.6.6.6")) == "10.0.0.1"


# ---------------------------------------------------------------- SEC-17: per-user limits
def test_per_user_limit_blocks_the_flooder_and_not_the_others(monkeypatch):
    monkeypatch.setattr(ratelimit, "get_settings", lambda: SimpleNamespace(RATE_LIMIT_ENABLED=True, RATE_PANIC_PER_10MIN=3))
    ratelimit.reset()
    dep = ratelimit.per_user("panic_test", "RATE_PANIC_PER_10MIN", 600)
    flooder, other = SimpleNamespace(user_id="u1"), SimpleNamespace(user_id="u2")
    for _ in range(3):
        dep(user=flooder)
    with pytest.raises(AppError) as e:
        dep(user=flooder)
    assert e.value.status_code == 429
    dep(user=other)  # a different account is not affected
    ratelimit.reset()


# ---------------------------------------------------------------- SEC-18: request size limit
def _run(max_bytes, headers, chunks):
    sent = []

    async def app(scope, receive, send):
        while True:
            message = await receive()
            if not message.get("more_body"):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    queue = [{"type": "http.request", "body": c, "more_body": i < len(chunks) - 1} for i, c in enumerate(chunks)]

    async def receive():
        return queue.pop(0)

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/x", "headers": headers, "query_string": b""}
    asyncio.run(BodySizeLimitMiddleware(app, max_bytes)(scope, receive, send))
    return sent[0]["status"], b"".join(m.get("body", b"") for m in sent[1:])


def test_a_declared_big_body_is_refused_with_413():
    status, body = _run(100, [(b"content-length", b"101")], [b"x" * 101])
    assert status == 413 and b"PAYLOAD_TOO_LARGE" in body


def test_a_big_body_sent_in_pieces_is_refused_with_413():
    status, body = _run(100, [], [b"x" * 60, b"x" * 60])  # no Content-Length at all
    assert status == 413 and b"PAYLOAD_TOO_LARGE" in body


def test_a_body_exactly_at_the_limit_is_allowed():
    status, _ = _run(100, [(b"content-length", b"100")], [b"x" * 100])
    assert status == 200


def _request_with(headers, client="10.0.0.1"):
    return Request({"type": "http", "headers": [(k.encode(), v.encode()) for k, v in headers.items()], "client": (client, 1234)})


def test_the_edge_header_wins_over_a_faked_forwarded_list(monkeypatch):
    _settings(monkeypatch, header="true-client-ip")
    r = _request_with({"true-client-ip": "203.0.113.5", "x-forwarded-for": "6.6.6.6, 203.0.113.5, 172.71.0.1, 10.1.2.3"})
    assert ratelimit.client_ip(r) == "203.0.113.5"  # Render's real list has 4 values; the last one is an internal address that changes


def test_without_the_edge_header_the_forwarded_list_is_the_fallback(monkeypatch):
    _settings(monkeypatch, header="true-client-ip", hops=1)
    assert ratelimit.client_ip(_request("6.6.6.6, 203.0.113.5")) == "203.0.113.5"


def test_the_edge_header_is_ignored_when_the_proxy_is_not_trusted(monkeypatch):
    _settings(monkeypatch, trust=False, header="true-client-ip")
    assert ratelimit.client_ip(_request_with({"true-client-ip": "6.6.6.6"})) == "10.0.0.1"
