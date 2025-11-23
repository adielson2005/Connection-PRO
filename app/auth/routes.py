from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, current_user, login_required
from app.extensions import db
from app.models import User
from .forms import RegisterForm, LoginForm, RequestResetForm, ResetPasswordForm, ResendVerificationForm
from app.email import send_email

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RegisterForm()
    dev_link = None
    if form.validate_on_submit():
        user = User(email=form.email.data.lower(), name=form.name.data or '')
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        token = user.generate_token('verify')
        verify_url = url_for('auth.verify_email', token=token, _external=True)
        html_body = f"<p>Confirme seu e-mail clicando no link:</p><p><a href='{verify_url}'>{verify_url}</a></p>"
        sent = send_email('Verifique seu e-mail - ConnectionPro', [user.email], html_body)
        if not sent:
            dev_link = verify_url
            flash('Ambiente de desenvolvimento: e-mail suprimido. Use o link exibido para verificar sua conta.', 'info')
        flash('Conta criada. Verifique seu e-mail para ativar a conta.', 'success')
        return render_template('auth/verify_prompt.html', dev_link=dev_link)
    return render_template('auth/register.html', form=form)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            next_url = request.args.get('next') or url_for('main.index')
            if not user.email_verified:
                flash('Sua conta ainda não foi verificada. Verifique seu e-mail.', 'warning')
            return redirect(next_url)
        flash('Credenciais inválidas.', 'danger')
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sessão encerrada.', 'success')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RequestResetForm()
    dev_link = None
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            token = user.generate_token('reset')
            reset_url = url_for('auth.reset_with_token', token=token, _external=True)
            html_body = f"<p>Para redefinir sua senha, clique:</p><p><a href='{reset_url}'>{reset_url}</a></p>"
            sent = send_email('Redefinição de senha - ConnectionPro', [user.email], html_body)
            if not sent:
                dev_link = reset_url
                flash('Ambiente de desenvolvimento: e-mail suprimido. Use o link exibido para redefinir.', 'info')
        flash('Se o e-mail existir, enviaremos instruções.', 'success')
        return render_template('auth/verify_prompt.html', dev_link=dev_link)
    return render_template('auth/forgot_password.html', form=form)


@auth_bp.route('/reset/<token>', methods=['GET', 'POST'])
def reset_with_token(token):
    user = User.verify_token(token, 'reset', max_age=86400)
    if not user:
        flash('Token inválido ou expirado.', 'danger')
        return redirect(url_for('auth.forgot'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Senha redefinida com sucesso. Faça login.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/reset_password.html', form=form)


@auth_bp.route('/verify/<token>')
def verify_email(token):
    user = User.verify_token(token, 'verify', max_age=259200)
    if not user:
        flash('Link de verificação inválido ou expirado.', 'danger')
        return redirect(url_for('auth.login'))
    user.email_verified = True
    db.session.commit()
    flash('E-mail verificado com sucesso.', 'success')
    return render_template('auth/verify_success.html')


@auth_bp.route('/verify', methods=['GET', 'POST'])
def verify_prompt():
    form = ResendVerificationForm()
    dev_link = None
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and not user.email_verified:
            token = user.generate_token('verify')
            verify_url = url_for('auth.verify_email', token=token, _external=True)
            html_body = f"<p>Confirme seu e-mail clicando no link:</p><p><a href='{verify_url}'>{verify_url}</a></p>"
            sent = send_email('Verifique seu e-mail - ConnectionPro', [user.email], html_body)
            if not sent:
                dev_link = verify_url
                flash('Ambiente de desenvolvimento: e-mail suprimido. Use o link exibido.', 'info')
        flash('Se sua conta exigir, um e-mail de verificação foi enviado.', 'success')
        return render_template('auth/verify_prompt.html', dev_link=dev_link)
    return render_template('auth/verify_prompt.html', form=form)


@auth_bp.route('/resend', methods=['POST'])
@login_required
def resend_verification():
    if current_user.email_verified:
        flash('Sua conta já foi verificada.', 'info')
        return redirect(request.referrer or url_for('main.index'))
    token = current_user.generate_token('verify')
    verify_url = url_for('auth.verify_email', token=token, _external=True)
    html_body = f"<p>Confirme seu e-mail clicando no link:</p><p><a href='{verify_url}'>{verify_url}</a></p>"
    sent = send_email('Verifique seu e-mail - ConnectionPro', [current_user.email], html_body)
    if not sent:
        flash(f"Ambiente de desenvolvimento: e-mail suprimido. Use o link: <a href='{verify_url}'>{verify_url}</a>", 'warning')
    else:
        flash('E-mail de verificação reenviado.', 'success')
    return redirect(request.referrer or url_for('main.index'))
