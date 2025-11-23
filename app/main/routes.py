from flask import Blueprint, render_template, send_from_directory, current_app, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, Connection, ConnectionRequest
from app.utils import save_upload
from .forms import ProfileForm, SettingsForm

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        if form.avatar.data:
            try:
                avatar_url = save_upload(form.avatar.data, subdir='avatars', kind='image')
                current_user.avatar_url = avatar_url
            except Exception:
                flash('Falha ao enviar avatar.', 'danger')
                return redirect(url_for('main.profile'))
        current_user.name = form.name.data or ''
        current_user.title = form.title.data or ''
        current_user.industry = form.industry.data or ''
        current_user.skills = form.skills.data or ''
        current_user.bio = form.bio.data or ''
        db.session.commit()
        flash('Perfil atualizado.', 'success')
        return redirect(url_for('main.profile'))
    return render_template('main/profile.html', form=form)


@main_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    form = SettingsForm(obj=current_user)
    if form.validate_on_submit():
        current_user.notif_email = bool(form.notif_email.data)
        current_user.profile_visibility = form.profile_visibility.data
        db.session.commit()
        flash('Configurações salvas.', 'success')
        return redirect(url_for('main.settings'))
    return render_template('main/settings.html', form=form)


## A.I. movido para blueprint dedicado em app/ai/routes.py


@main_bp.route('/resume-builder')
@login_required
def resume_builder():
    return render_template('placeholder.html', title='Construtor de Currículos', path='/resume-builder')


@main_bp.route('/resume-analyzer')
@login_required
def resume_analyzer():
    return render_template('placeholder.html', title='Analisador de Currículos', path='/resume-analyzer')


@main_bp.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)


@main_bp.route('/u/<int:user_id>')
@login_required
def user_profile(user_id):
    u = User.query.get_or_404(user_id)
    if u.id == current_user.id:
        return render_template('main/user_profile.html', u=u, is_self=True, is_connected=True,
                               pending_incoming=False, pending_outgoing=False,
                               incoming_req=None, outgoing_req=None)
    # conectado?
    is_connected = Connection.query.filter(
        ((Connection.user_id == current_user.id) & (Connection.peer_id == u.id)) |
        ((Connection.user_id == u.id) & (Connection.peer_id == current_user.id))
    ).first() is not None
    # pendências
    outgoing_req = ConnectionRequest.query.filter_by(sender_id=current_user.id, receiver_id=u.id, status='pending').first()
    incoming_req = ConnectionRequest.query.filter_by(sender_id=u.id, receiver_id=current_user.id, status='pending').first()
    return render_template('main/user_profile.html',
                           u=u,
                           is_self=False,
                           is_connected=is_connected,
                           pending_incoming=bool(incoming_req),
                           pending_outgoing=bool(outgoing_req),
                           incoming_req=incoming_req,
                           outgoing_req=outgoing_req)
