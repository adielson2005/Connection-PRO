from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Event, EventRegistration
from app.notifications.service import create_notification

events_bp = Blueprint('events', __name__, url_prefix='/events')


@events_bp.route('/')
@login_required
def index():
    events = Event.query.filter_by(is_active=True).order_by(Event.starts_at.asc()).all()
    return render_template('events/list.html', events=events)


@events_bp.route('/<int:event_id>', methods=['GET', 'POST'])
@login_required
def detail(event_id):
    ev = Event.query.get_or_404(event_id)
    if request.method == 'POST':
        exists = EventRegistration.query.filter_by(event_id=ev.id, user_id=current_user.id).first()
        if exists:
            flash('Você já está inscrito neste evento.', 'info')
        else:
            db.session.add(EventRegistration(event_id=ev.id, user_id=current_user.id))
            # notificar criador do evento
            if ev.created_by and ev.created_by != current_user.id:
                create_notification(
                    user_id=ev.created_by,
                    ntype='event_registration',
                    text=f"{current_user.name or current_user.email} se inscreveu no evento: {ev.title}",
                    url=url_for('events.detail', event_id=ev.id),
                )
            db.session.commit()
            flash('Inscrição realizada.', 'success')
        return redirect(url_for('events.detail', event_id=ev.id))
    return render_template('events/detail.html', event=ev)
