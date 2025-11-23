from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Product, Purchase, MessageThread, Message, User
from app.notifications.service import create_notification
from .forms import ProductForm
from app.messages.forms import MessageForm
from app.utils import save_upload

marketplace_bp = Blueprint('marketplace', __name__, url_prefix='/marketplace')


@marketplace_bp.route('/')
@login_required
def index():
    q = (request.args.get('q') or '').strip()
    prods_q = Product.query.filter_by(is_active=True, is_sold=False)
    if q:
        like = f"%{q}%"
        prods_q = prods_q.filter(Product.title.ilike(like))
    prods = prods_q.order_by(Product.created_at.desc()).all()
    purchases = {p.product_id for p in Purchase.query.filter_by(user_id=current_user.id).all()}
    return render_template('marketplace/list.html', products=prods, purchases=purchases)


@marketplace_bp.route('/buy/<int:product_id>', methods=['POST'])
@login_required
def buy(product_id):
    prod = Product.query.get_or_404(product_id)
    exists = Purchase.query.filter_by(product_id=prod.id, user_id=current_user.id).first()
    if exists:
        flash('Você já possui este item.', 'info')
    else:
        db.session.add(Purchase(product_id=prod.id, user_id=current_user.id))
        if prod.seller_id and prod.seller_id != current_user.id:
            create_notification(
                user_id=prod.seller_id,
                ntype='purchase',
                text=f"{current_user.name or current_user.email} comprou seu anúncio: {prod.title}",
                url=url_for('marketplace.detail', product_id=prod.id),
            )
        db.session.commit()
        flash('Compra concluída.', 'success')
    return redirect(url_for('marketplace.index'))


@marketplace_bp.route('/sell/new', methods=['GET', 'POST'])
@login_required
def sell_new():
    form = ProductForm()
    if form.validate_on_submit():
        img_url = ''
        if form.image.data:
            try:
                img_url = save_upload(form.image.data, subdir='market', kind='image')
            except Exception:
                flash('Falha ao enviar imagem.', 'danger')
                return redirect(url_for('marketplace.sell_new'))
        p = Product(
            title=form.title.data,
            description=form.description.data or '',
            price=form.price.data or 0,
            seller_id=current_user.id,
            main_image_url=img_url,
            location=form.location.data or '',
            condition=form.condition.data or 'used',
            category=form.category.data or 'general',
            kind='listing',
        )
        db.session.add(p)
        db.session.commit()
        flash('Anúncio publicado.', 'success')
        return redirect(url_for('marketplace.detail', product_id=p.id))
    return render_template('marketplace/form.html', form=form, title='Novo anúncio')


@marketplace_bp.route('/sell/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
def sell_edit(product_id):
    p = Product.query.get_or_404(product_id)
    if p.seller_id != current_user.id:
        flash('Acesso negado.', 'danger')
        return redirect(url_for('marketplace.index'))
    form = ProductForm(obj=p)
    if form.validate_on_submit():
        if form.image.data:
            try:
                p.main_image_url = save_upload(form.image.data, subdir='market', kind='image')
            except Exception:
                flash('Falha ao enviar imagem.', 'danger')
                return redirect(url_for('marketplace.sell_edit', product_id=p.id))
        p.title = form.title.data
        p.description = form.description.data or ''
        p.price = form.price.data or 0
        p.location = form.location.data or ''
        p.condition = form.condition.data or 'used'
        p.category = form.category.data or 'general'
        db.session.commit()
        flash('Anúncio atualizado.', 'success')
        return redirect(url_for('marketplace.detail', product_id=p.id))
    return render_template('marketplace/form.html', form=form, title='Editar anúncio')


@marketplace_bp.route('/p/<int:product_id>', methods=['GET'])
@login_required
def detail(product_id):
    p = Product.query.get_or_404(product_id)
    seller = User.query.get(p.seller_id) if p.seller_id else None
    form = MessageForm()
    return render_template('marketplace/detail.html', p=p, seller=seller, form=form)


@marketplace_bp.route('/p/<int:product_id>/message', methods=['POST'])
@login_required
def message_seller(product_id):
    p = Product.query.get_or_404(product_id)
    if p.seller_id == current_user.id:
        flash('Você é o vendedor deste anúncio.', 'info')
        return redirect(url_for('marketplace.detail', product_id=p.id))
    form = MessageForm()
    if not form.validate_on_submit():
        flash('Mensagem inválida.', 'danger')
        return redirect(url_for('marketplace.detail', product_id=p.id))
    a, b = sorted([current_user.id, p.seller_id])
    thread = MessageThread.query.filter_by(user_a_id=a, user_b_id=b).first()
    if not thread:
        thread = MessageThread(user_a_id=a, user_b_id=b)
        db.session.add(thread)
        db.session.flush()
    first_line = f"Interesse no anúncio #{p.id}: {p.title}"
    if not Message.query.filter_by(thread_id=thread.id).first():
        db.session.add(Message(thread_id=thread.id, sender_id=current_user.id, content=first_line))
    db.session.add(Message(thread_id=thread.id, sender_id=current_user.id, content=form.content.data))
    # notificar vendedor
    if p.seller_id and p.seller_id != current_user.id:
        create_notification(
            user_id=p.seller_id,
            ntype='marketplace_message',
            text=f"Nova mensagem sobre seu anúncio: {p.title}",
            url=url_for('messages.inbox', t=thread.id),
        )
    db.session.commit()
    flash('Mensagem enviada ao vendedor.', 'success')
    return redirect(url_for('messages.inbox', t=thread.id))


@marketplace_bp.route('/p/<int:product_id>/sold', methods=['POST'])
@login_required
def mark_sold(product_id):
    p = Product.query.get_or_404(product_id)
    if p.seller_id != current_user.id:
        flash('Acesso negado.', 'danger')
        return redirect(url_for('marketplace.index'))
    p.is_sold = True
    db.session.commit()
    flash('Marcado como vendido.', 'success')
    return redirect(url_for('marketplace.detail', product_id=p.id))
