from flask import Blueprint, render_template, redirect, url_for, flash, Response, stream_with_context, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Notification, NotificationPreference
import json
import time

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')

# Tipos conhecidos (usados no app)
KNOWN_TYPES = [
    'post_like', 'post_comment', 'comment_like', 'comment_reply',
    'connection_request', 'connection_accepted', 'connection_rejected',
    'message_new', 'purchase', 'marketplace_message',
    'event_registration', 'job_application', 'course_enrollment',
]


@notifications_bp.route('/')
@login_required
def index():
    notes = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template('notifications/list.html', notes=notes)


@notifications_bp.route('/<int:note_id>/read', methods=['POST'])
@login_required
def mark_read(note_id):
    note = Notification.query.filter_by(id=note_id, user_id=current_user.id).first_or_404()
    note.is_read = True
    db.session.commit()
    flash('Notificação marcada como lida.', 'success')
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/read-all', methods=['POST'])
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    flash('Todas as notificações foram marcadas como lidas.', 'success')
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/preferences', methods=['GET', 'POST'])
@login_required
def preferences():
    if request.method == 'POST':
        for t in KNOWN_TYPES:
            enabled = request.form.get(t) == 'on'
            pref = NotificationPreference.query.filter_by(user_id=current_user.id, type=t).first()
            if pref:
                pref.enabled = enabled
            else:
                db.session.add(NotificationPreference(user_id=current_user.id, type=t, enabled=enabled))
        db.session.commit()
        flash('Preferências atualizadas.', 'success')
        return redirect(url_for('notifications.preferences'))
    # GET
    prefs = {p.type: p.enabled for p in NotificationPreference.query.filter_by(user_id=current_user.id).all()}
    return render_template('notifications/preferences.html', known=KNOWN_TYPES, prefs=prefs)


@notifications_bp.route('/stream')
@login_required
def stream():
    @stream_with_context
    def event_stream():
        # Em dev: simples polling interno para manter badge atualizado
        for _ in range(1200):  # ~100 minutos com 5s
            try:
                unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            except Exception:
                unread = 0
            yield f"data: {json.dumps({'unread': unread})}\n\n"
            time.sleep(5)
    headers = {
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no',
        'Content-Type': 'text/event-stream',
        'Connection': 'keep-alive',
    }
    return Response(event_stream(), headers=headers)
