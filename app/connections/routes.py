from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, ConnectionRequest, Connection
from app.notifications.service import create_notification

connections_bp = Blueprint('connections', __name__, url_prefix='/connections')


def _are_connected(a_id: int, b_id: int) -> bool:
    return db.session.query(Connection.id).filter(
        ((Connection.user_id == a_id) & (Connection.peer_id == b_id)) |
        ((Connection.user_id == b_id) & (Connection.peer_id == a_id))
    ).first() is not None


@connections_bp.route('/', methods=['GET'])
@login_required
def index():
    q = (request.args.get('q') or '').strip()
    sort = (request.args.get('sort') or 'recent').lower()
    page = max(1, int(request.args.get('page', 1)))
    per_page = max(1, min(50, int(request.args.get('per_page', 20))))
    # conexões (deduplicado com data)
    conns = Connection.query.filter((Connection.user_id == current_user.id) | (Connection.peer_id == current_user.id)).all()
    by_uid = {}
    for c in conns:
        uid = c.peer_id if c.user_id == current_user.id else c.user_id
        if uid not in by_uid or c.created_at < by_uid[uid]:
            by_uid[uid] = c.created_at
    peers = []
    for uid, when in by_uid.items():
        u = User.query.get(uid)
        if not u:
            continue
        if q:
            like = q.lower()
            hay = f"{u.name or ''} {u.title or ''} {u.email or ''}".lower()
            if like not in hay:
                continue
        peers.append({'user': u, 'connected_at': when})
    # ordenar
    peers.sort(key=lambda it: it['connected_at'], reverse=(sort != 'oldest'))
    total = len(peers)
    start = (page - 1) * per_page
    end = start + per_page
    page_items = peers[start:end]

    # pendentes
    incoming = ConnectionRequest.query.filter_by(receiver_id=current_user.id, status='pending').all()
    outgoing = ConnectionRequest.query.filter_by(sender_id=current_user.id, status='pending').all()
    return render_template(
        'connections/index.html',
        peers=page_items,
        incoming=incoming,
        outgoing=outgoing,
        q=q,
        sort=sort,
        page=page,
        per_page=per_page,
        total=total,
    )


@connections_bp.route('/invite', methods=['POST'])
@login_required
def invite():
    email = request.form.get('email', '').strip().lower()
    if not email:
        flash('Informe um e-mail válido.', 'danger')
        return redirect(url_for('connections.index'))
    if email == current_user.email:
        flash('Você não pode convidar a si mesmo.', 'warning')
        return redirect(url_for('connections.index'))
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('connections.index'))
    if _are_connected(current_user.id, user.id):
        flash('Vocês já estão conectados.', 'info')
        return redirect(url_for('connections.index'))
    exists = ConnectionRequest.query.filter_by(sender_id=current_user.id, receiver_id=user.id).first()
    if exists and exists.status == 'pending':
        flash('Convite já enviado e pendente.', 'info')
        return redirect(url_for('connections.index'))
    req = ConnectionRequest(sender_id=current_user.id, receiver_id=user.id, status='pending')
    db.session.add(req)
    if user.id != current_user.id:
        create_notification(
            user_id=user.id,
            ntype='connection_request',
            text=f"{current_user.name or current_user.email} enviou um convite de conexão.",
            url=url_for('connections.index'),
        )
    db.session.commit()
    flash('Convite enviado.', 'success')
    return redirect(url_for('connections.index'))


@connections_bp.route('/request/<int:req_id>/accept', methods=['POST'])
@login_required
def accept(req_id):
    req = ConnectionRequest.query.get_or_404(req_id)
    if req.receiver_id != current_user.id:
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('connections.index'))
    req.status = 'accepted'
    # criar conexão dupla
    if not _are_connected(req.sender_id, req.receiver_id):
        db.session.add(Connection(user_id=req.sender_id, peer_id=req.receiver_id))
        db.session.add(Connection(user_id=req.receiver_id, peer_id=req.sender_id))
    # notificar o remetente que foi aceito
    if req.sender_id != current_user.id:
        create_notification(
            user_id=req.sender_id,
            ntype='connection_accepted',
            text=f"{current_user.name or current_user.email} aceitou sua conexão.",
            url=url_for('connections.index'),
        )
    db.session.commit()
    flash('Conexão aceita.', 'success')
    return redirect(url_for('connections.index'))


@connections_bp.route('/request/<int:req_id>/reject', methods=['POST'])
@login_required
def reject(req_id):
    req = ConnectionRequest.query.get_or_404(req_id)
    if req.receiver_id != current_user.id:
        flash('Operação não permitida.', 'danger')
        return redirect(url_for('connections.index'))
    req.status = 'rejected'
    if req.sender_id != current_user.id:
        create_notification(
            user_id=req.sender_id,
            ntype='connection_rejected',
            text=f"{current_user.name or current_user.email} rejeitou seu convite de conexão.",
            url=url_for('connections.index'),
        )
    db.session.commit()
    flash('Convite rejeitado.', 'info')
    return redirect(url_for('connections.index'))


@connections_bp.route('/invite/id/<int:user_id>', methods=['POST'])
@login_required
def invite_by_id(user_id: int):
    if user_id == current_user.id:
        flash('Você não pode convidar a si mesmo.', 'warning')
        return redirect(url_for('connections.index'))
    user = User.query.get_or_404(user_id)
    if _are_connected(current_user.id, user.id):
        flash('Vocês já estão conectados.', 'info')
        return redirect(url_for('connections.index'))
    exists = ConnectionRequest.query.filter_by(sender_id=current_user.id, receiver_id=user.id).first()
    if exists and exists.status == 'pending':
        flash('Convite já enviado e pendente.', 'info')
        return redirect(url_for('connections.index'))
    req = ConnectionRequest(sender_id=current_user.id, receiver_id=user.id, status='pending')
    db.session.add(req)
    if user.id != current_user.id:
        create_notification(
            user_id=user.id,
            ntype='connection_request',
            text=f"{current_user.name or current_user.email} enviou um convite de conexão.",
            url=url_for('connections.index'),
        )
    db.session.commit()
    flash('Convite enviado.', 'success')
    return redirect(url_for('connections.index'))
