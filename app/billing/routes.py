from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db

billing_bp = Blueprint('billing', __name__, url_prefix='/plus')


@billing_bp.route('/')
@login_required
def plus():
    return render_template('billing/plus.html')


@billing_bp.route('/upgrade', methods=['POST'])
@login_required
def upgrade():
    current_user.plan = 'plus'
    db.session.commit()
    flash('Plano atualizado para Plus.', 'success')
    return redirect(url_for('billing.plus'))
