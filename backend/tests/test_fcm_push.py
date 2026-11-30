"""Real Firebase push provider (F-16). Firebase itself is replaced by a stand-in; no network, no key needed."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.services import push_service
from app.services.push_service import FcmPushProvider, PushMessage


@pytest.fixture()
def provider():
    p = FcmPushProvider.__new__(FcmPushProvider)  # skip real credential loading
    p._app = object()
    return p


def _result(ok, fail):
    return SimpleNamespace(
        success_count=ok, failure_count=fail,
        responses=[SimpleNamespace(success=True, exception=None)] * ok + [SimpleNamespace(success=False, exception="dead")] * fail,
    )


def test_critical_uses_high_priority_channel(provider):
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(1, 0)) as send:
        provider.send(PushMessage(tokens=["t1"], title="Panic", body="help", priority="critical", data={"event_id": 7}))
    m = send.call_args.args[0]
    assert m.android.priority == "high"
    assert m.android.notification.channel_id == "humsafar_critical"
    assert m.data == {"event_id": "7", "priority": "critical"}


def test_standard_uses_normal_channel(provider):
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(1, 0)) as send:
        provider.send(PushMessage(tokens=["t1"], title="Hi", body="x", priority="standard"))
    assert send.call_args.args[0].android.priority == "normal"
    assert send.call_args.args[0].android.notification.channel_id == "humsafar_standard"


def test_more_than_500_tokens_are_split(provider):
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(1, 0)) as send:
        provider.send(PushMessage(tokens=[f"t{i}" for i in range(1001)], title="a", body="b", priority="standard"))
    assert send.call_count == 3


def test_all_tokens_rejected_counts_as_failure(provider):
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(0, 2)):
        with pytest.raises(RuntimeError):
            provider.send(PushMessage(tokens=["a", "b"], title="a", body="b", priority="standard"))


def test_deliver_never_raises_when_fcm_fails(provider, monkeypatch):
    monkeypatch.setattr(push_service, "_provider", provider)
    with patch("firebase_admin.messaging.send_each_for_multicast", side_effect=RuntimeError("down")):
        assert push_service.deliver(PushMessage(tokens=["a"], title="a", body="b", priority="critical")) is False
    monkeypatch.setattr(push_service, "_provider", None)


def test_fcm_without_credentials_is_refused(monkeypatch):
    monkeypatch.setattr(push_service, "_provider", None)
    monkeypatch.setattr(push_service.get_settings(), "PUSH_PROVIDER", "fcm", raising=False)
    monkeypatch.setattr(push_service.get_settings(), "FIREBASE_CREDENTIALS_JSON", "", raising=False)
    with pytest.raises(RuntimeError):
        push_service.get_provider()
    monkeypatch.setattr(push_service, "_provider", None)


def test_gone_for_good_tokens_are_handed_to_cleanup(provider, monkeypatch):
    from firebase_admin import messaging

    gone = []
    monkeypatch.setattr(push_service, "_forget_dead_tokens", lambda t: gone.extend(t))
    responses = [
        SimpleNamespace(success=False, exception=messaging.UnregisteredError("gone")),
        SimpleNamespace(success=True, exception=None),
        SimpleNamespace(success=False, exception=RuntimeError("busy")),
    ]
    result = SimpleNamespace(success_count=1, failure_count=2, responses=responses)
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=result):
        provider.send(PushMessage(tokens=["a", "b", "c"], title="a", body="b", priority="standard"))
    assert gone == ["a"]  # only the token that is gone for good; a temporary error keeps its token


def test_alarm_and_call_pushes_are_data_only(provider):
    for kind in ("remote_alarm", "remote_alarm_stop", "incoming_call"):
        with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(1, 0)) as send:
            provider.send(PushMessage(tokens=["t1"], title="Alarm", body="wake up", priority="critical", data={"type": kind}))
        m = send.call_args.args[0]
        assert m.notification is None  # no notification block: the app draws its own screen
        assert m.android.priority == "high"
        assert m.data["title"] == "Alarm" and m.data["body"] == "wake up" and m.data["type"] == kind


def test_other_pushes_keep_their_notification_block(provider):
    with patch("firebase_admin.messaging.send_each_for_multicast", return_value=_result(1, 0)) as send:
        provider.send(PushMessage(tokens=["t1"], title="Panic", body="help", priority="critical", data={"type": "panic_alert"}))
    m = send.call_args.args[0]
    assert m.notification.title == "Panic" and "title" not in m.data
