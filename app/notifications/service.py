from __future__ import annotations
from app.extensions import db
from app.models import Notification, NotificationPreference


def is_enabled(user_id: int, ntype: str) -> bool:
    pref = NotificationPreference.query.filter_by(user_id=user_id, type=ntype).first()
    if pref is None:
        return True
    return bool(pref.enabled)


def create_notification(user_id: int, ntype: str, text: str, url: str = '') -> None:
    if not is_enabled(user_id, ntype):
        return
    note = Notification(user_id=user_id, type=ntype, data=text, url=url)
    db.session.add(note)
