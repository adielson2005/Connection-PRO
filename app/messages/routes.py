from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import MessageThread, Message, User
from app.notifications.service import create_notification
from .forms import MessageForm, NewThreadForm

messages_bp = Blueprint('messages', __name__, url_prefix='/messages')


def _threads_with_meta(uid: int):
    threads = MessageThread.query.filter(
        (MessageThread.user_a_id == uid) | (MessageThread.user_b_id == uid)
    ).all()
    result = []
    for t in threads:
        peer_id = t.user_b_id if uid == t.user_a_id else t.user_a_id
        peer = User.query.get(peer_id)
        last = (
            Message.query.filter_by(thread_id=t.id)
            .order_by(Message.created_at.desc())
            .first()
        )
        result.append({'thread': t, 'peer': peer, 'last': last})
    return result


@messages_bp.route('/')
@login_required
def inbox():
    items = _threads_with_meta(current_user.id)
    selected_id = request.args.get('t', type=int)
    selected = None
    msgs = []
    peer = None
    form = MessageForm()
    if selected_id:
        selected = MessageThread.query.get_or_404(selected_id)
        if current_user.id not in {selected.user_a_id, selected.user_b_id}:
            flash('Acesso negado.', 'danger')
            return redirect(url_for('messages.inbox'))
        msgs = Message.query.filter_by(thread_id=selected.id).order_by(Message.created_at.asc()).all()
        peer_id = selected.user_b_id if current_user.id == selected.user_a_id else selected.user_a_id
        peer = User.query.get(peer_id)
    return render_template('messages/inbox.html', items=items, selected=selected, msgs=msgs, peer=peer, form=form)


@messages_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    form = NewThreadForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if not user or user.id == current_user.id:
            flash('Contato inválido.', 'danger')
            return redirect(url_for('messages.new'))
        # canonical order for unique constraint
        a, b = sorted([current_user.id, user.id])
        thread = MessageThread.query.filter_by(user_a_id=a, user_b_id=b).first()
        if not thread:
            thread = MessageThread(user_a_id=a, user_b_id=b)
            db.session.add(thread)
            db.session.flush()
        msg = Message(thread_id=thread.id, sender_id=current_user.id, content=form.first_message.data)
        db.session.add(msg)
        create_notification(
            user_id=user.id,
            ntype='message_new',
            text=f"Nova mensagem de {current_user.name or current_user.email}",
            url=url_for('messages.inbox', t=thread.id),
        )
        db.session.commit()
        return redirect(url_for('messages.inbox', t=thread.id))
    return render_template('messages/new.html', form=form)


@messages_bp.route('/t/<int:thread_id>', methods=['GET', 'POST'])
@login_required
def thread(thread_id):
    t = MessageThread.query.get_or_404(thread_id)
    if current_user.id not in {t.user_a_id, t.user_b_id}:
        flash('Acesso negado.', 'danger')
        return redirect(url_for('messages.inbox'))
    form = MessageForm()
    if form.validate_on_submit():
        msg = Message(thread_id=t.id, sender_id=current_user.id, content=form.content.data)
        db.session.add(msg)
        peer_id = t.user_b_id if current_user.id == t.user_a_id else t.user_a_id
        if peer_id != current_user.id:
            create_notification(
                user_id=peer_id,
                ntype='message_new',
                text=f"Nova mensagem de {current_user.name or current_user.email}",
                url=url_for('messages.thread', thread_id=t.id),
            )
        db.session.commit()
        return redirect(url_for('messages.thread', thread_id=t.id))
    # render como a inbox com thread selecionada
    items = _threads_with_meta(current_user.id)
    msgs = Message.query.filter_by(thread_id=t.id).order_by(Message.created_at.asc()).all()
    peer_id = t.user_b_id if current_user.id == t.user_a_id else t.user_a_id
    peer = User.query.get(peer_id)
    return render_template('messages/inbox.html', items=items, selected=t, msgs=msgs, peer=peer, form=form)


@messages_bp.route('/with/<int:user_id>')
@login_required
def with_user(user_id: int):
    if user_id == current_user.id:
        flash('Você está acessando seu próprio perfil.', 'info')
        return redirect(url_for('messages.inbox'))
    peer = User.query.get_or_404(user_id)
    a, b = sorted([current_user.id, peer.id])
    thread = MessageThread.query.filter_by(user_a_id=a, user_b_id=b).first()
    if not thread:
        thread = MessageThread(user_a_id=a, user_b_id=b)
        db.session.add(thread)
        db.session.commit()
    return redirect(url_for('messages.inbox', t=thread.id))
