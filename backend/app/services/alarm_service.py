"""
Remote Alarm Override (Task 3.7, FR-D3).

The PRIMARY Guardian (and nobody else, whatever a Secondary has been granted: the permission dashboard cannot
delegate it) can make the Dependent's phone sound a loud alarm, for example to find a confused person nearby.
  POST /dependents/{id}/alarm         start it (10 to 300 s, default 60)
  GET  /dependents/{id}/alarm         is one sounding? (the Primary, or the Dependent's own phone as a fallback to the push)
  POST /dependents/{id}/alarm/stop    stop it (the Primary, or the Dependent)

How it works with no extra table: an alarm is a critical `remote_alarm` notification sent to the Dependent
(push + inbox) that carries `alarm_id`, `duration_s` and `expires_at`. Stopping sends a `remote_alarm_stop`
notification with the same `alarm_id`. The alarm is "active" while the newest of those two is a `remote_alarm`
that has not expired. The phone app does the sound: it must override the silent / volume state "subject to Android
OS permission APIs" (SRS FR-D3); the server only delivers the order and records it (audit log).
One alarm at a time: starting again while one sounds changes nothing (`already_active`).
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import AuditLog, Notification, User
from app.schemas.alarm import AlarmOut, AlarmStatusOut
from app.services import camera_clip_service, linkage_service, notification_service, permission_service
from app.services.notification_service import CRITICAL, STANDARD

START, STOP = "remote_alarm", "remote_alarm_stop"


def _require_primary(db: Session, user: User, dependent_id: uuid.UUID) -> None:
    if user.role != "guardian":
        raise AppError(403, "FORBIDDEN", "You do not have permission to do this.")
    link = permission_service._my_link(db, user.user_id, dependent_id)
    if link is None:
        raise AppError(403, "NOT_LINKED_TO_DEPENDENT", "You are not linked to this Dependent.")
    if link.role != "primary":
        raise AppError(403, "NOT_PRIMARY_GUARDIAN", "Only the Primary Guardian can sound the alarm.")
    profile = linkage_service._guardian_profile(db, user)
    if not (profile.phone_verified or profile.cnic_verified):
        raise AppError(403, "GUARDIAN_NOT_VERIFIED", "Verify your phone number or CNIC before using this feature.")


def _start_row(db: Session, dependent_id: uuid.UUID, alarm_id: str) -> Notification | None:
    return db.scalar(
        select(Notification).where(
            Notification.user_id == dependent_id, Notification.type == START, Notification.payload["alarm_id"].astext == alarm_id
        )
    )


def _out(db: Session, start: Notification, now: datetime, already: bool = False) -> AlarmOut:
    p = start.payload
    stop = db.scalar(
        select(Notification).where(
            Notification.user_id == start.user_id, Notification.type == STOP, Notification.payload["alarm_id"].astext == p["alarm_id"]
        )
    )
    expires = datetime.fromisoformat(p["expires_at"])
    ran_out = stop is not None and stop.payload.get("reason") == "expired"  # N-22: closed by the server when the time ran out
    status = "stopped" if (stop and not ran_out) else ("expired" if (ran_out or expires <= now) else "active")
    return AlarmOut(
        alarm_id=uuid.UUID(p["alarm_id"]), status=status, triggered_by=uuid.UUID(p["triggered_by"]), triggered_at=start.sent_at,
        duration_s=p["duration_s"], expires_at=expires, stopped_at=stop.sent_at if (stop and not ran_out) else None,
        device_acknowledged_at=start.acknowledged_at, already_active=already,
    )


def _active(db: Session, dependent_id: uuid.UUID, now: datetime) -> Notification | None:
    last = db.scalar(
        select(Notification)
        .where(Notification.user_id == dependent_id, Notification.type == START)
        .order_by(Notification.sent_at.desc(), Notification.notification_id.desc())
        .limit(1)
    )
    if last is None or datetime.fromisoformat(last.payload["expires_at"]) <= now:
        return None
    stopped = db.scalar(
        select(Notification.notification_id).where(
            Notification.user_id == dependent_id, Notification.type == STOP, Notification.payload["alarm_id"].astext == last.payload["alarm_id"]
        )
    )
    return None if stopped else last


def trigger(db: Session, user: User, dependent_id: uuid.UUID, duration_s: int | None) -> tuple[AlarmOut, bool]:
    _require_primary(db, user, dependent_id)
    linkage_service._lock_dependent(db, dependent_id)  # two requests at once -> one alarm
    now = datetime.now(timezone.utc)
    cur = _active(db, dependent_id, now)
    if cur is not None:
        out = _out(db, cur, now, already=True)
        db.rollback()
        return out, False
    s = get_settings()
    d = duration_s or s.ALARM_DEFAULT_S
    alarm_id = uuid.uuid4()
    name = notification_service._display_name(db, dependent_id)
    db.add(AuditLog(actor_id=user.user_id, action="remote_alarm_triggered", target_type="dependent", target_id=dependent_id, dependent_id=dependent_id))
    n = notification_service.notify(  # commits
        db, dependent_id, START, CRITICAL, "Alarm", "Your Guardian is sounding the alarm to find you.",
        dependent_id=dependent_id, dedupe_key=f"{alarm_id}:start",
        extra={"alarm_id": str(alarm_id), "duration_s": d, "expires_at": (now + timedelta(seconds=d)).isoformat(), "triggered_by": str(user.user_id)},
    )
    camera_clip_service.request_for_event(db, dependent_id, "remote_alarm", alarm_id)  # FR-K2: never raises
    return _out(db, n, now), True


def status(db: Session, user: User, dependent_id: uuid.UUID) -> AlarmStatusOut:
    if user.role == "dependent":
        if user.user_id != dependent_id:
            raise AppError(403, "FORBIDDEN", "You do not have permission to do this.")
    else:
        _require_primary(db, user, dependent_id)
    now = datetime.now(timezone.utc)
    cur = _active(db, dependent_id, now)
    return AlarmStatusOut(active=cur is not None, alarm=_out(db, cur, now) if cur else None)


def stop(db: Session, user: User, dependent_id: uuid.UUID) -> AlarmOut:
    if user.role == "dependent":
        if user.user_id != dependent_id:
            raise AppError(403, "FORBIDDEN", "You do not have permission to do this.")
    else:
        _require_primary(db, user, dependent_id)
    linkage_service._lock_dependent(db, dependent_id)
    now = datetime.now(timezone.utc)
    cur = _active(db, dependent_id, now)
    if cur is None:
        db.rollback()
        raise AppError(409, "NO_ACTIVE_ALARM", "No alarm is sounding.")
    p = cur.payload
    db.add(AuditLog(actor_id=user.user_id, action="remote_alarm_stopped", target_type="dependent", target_id=dependent_id, dependent_id=dependent_id))
    notification_service.notify(  # commits; the phone stops the sound
        db, dependent_id, STOP, CRITICAL, "Alarm stopped", "The alarm has been stopped.", dependent_id=dependent_id,
        dedupe_key=f"{p['alarm_id']}:stop", extra={"alarm_id": p["alarm_id"]},
    )
    if user.role == "dependent":  # N-18: Ammi stopped it, so tell the Guardian who started it
        name = notification_service._display_name(db, dependent_id)
        notification_service.notify(
            db, uuid.UUID(p["triggered_by"]), "remote_alarm_ended", STANDARD, "Alarm stopped", f"{name} stopped the alarm.",
            dependent_id=dependent_id, dedupe_key=p["alarm_id"] + ":ended",
        )
    db.expire_all()
    return _out(db, _start_row(db, dependent_id, p["alarm_id"]), now)


def sweep_expired(db: Session, now: datetime | None = None) -> int:
    """
    N-22: an alarm that simply ran out (nobody stopped it) is closed here, about a minute later. The Dependent's phone gets
    a `remote_alarm_stop` (reason "expired") so its notification clears, and the Guardian who started it gets an
    "Alarm ended" notice (a push and a Notices row). Returns how many alarms were closed. Safe to run from several
    processes: it locks the Dependent and checks again, and both notices use a dedupe key.
    """
    now = now or datetime.now(timezone.utc)
    rows = db.scalars(select(Notification).where(Notification.type == START, Notification.sent_at > now - timedelta(hours=2))).all()
    todo = [(r.user_id, dict(r.payload)) for r in rows]
    closed = 0
    for dep_id, p in todo:
        if datetime.fromisoformat(p["expires_at"]) > now:
            continue
        alarm_id = p["alarm_id"]
        linkage_service._lock_dependent(db, dep_id)
        already = db.scalar(
            select(Notification.notification_id).where(
                Notification.user_id == dep_id, Notification.type == STOP, Notification.payload["alarm_id"].astext == alarm_id
            )
        )
        if already is not None:
            db.rollback()
            continue
        sent = notification_service.notify(  # commits
            db, dep_id, STOP, CRITICAL, "Alarm ended", "The alarm has ended.", dependent_id=dep_id,
            dedupe_key=f"{alarm_id}:stop", extra={"alarm_id": alarm_id, "reason": "expired"},
        )
        name = notification_service._display_name(db, dep_id)
        notification_service.notify(
            db, uuid.UUID(p["triggered_by"]), "remote_alarm_ended", STANDARD, "Alarm ended", f"The alarm on {name}'s phone ran out.",
            dependent_id=dep_id, dedupe_key=alarm_id + ":ended",
        )
        closed += 1 if sent else 0
    return closed
