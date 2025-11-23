from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Post, PostLike, PostComment, CommentLike, User, Connection
from app.notifications.service import create_notification
from app.utils import save_upload
from .forms import PostForm, CommentForm

feed_bp = Blueprint('feed', __name__, url_prefix='/feed')


@feed_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = PostForm()
    if form.validate_on_submit():
        image_url = ''
        if form.image.data:
            try:
                image_url = save_upload(form.image.data, subdir='posts', kind='image')
            except Exception as e:
                flash('Erro ao enviar imagem.', 'danger')
                return redirect(url_for('feed.index'))
        post = Post(user_id=current_user.id, content=form.content.data, image_url=image_url)
        db.session.add(post)
        db.session.commit()
        flash('Post publicado.', 'success')
        return redirect(url_for('feed.index'))

    posts = Post.query.order_by(Post.created_at.desc()).all()
    # autores dos posts
    user_ids = {p.user_id for p in posts}
    authors = User.query.filter(User.id.in_(user_ids)).all() if user_ids else []
    authors_map = {u.id: u for u in authors}

    # contagens e comentários
    post_ids = [p.id for p in posts]
    likes_count = {}
    comments_count = {}
    first_comments = {}
    rest_comments = {}
    replies_by_parent = {}
    comment_likes_count = {}
    comment_authors_map = {}
    if post_ids:
        likes = PostLike.query.filter(PostLike.post_id.in_(post_ids)).all()
        for l in likes:
            likes_count[l.post_id] = likes_count.get(l.post_id, 0) + 1

        comments = PostComment.query.filter(PostComment.post_id.in_(post_ids)).order_by(PostComment.created_at.asc()).all()
        # agrupar por post
        by_post = {}
        comment_user_ids = set()
        comment_ids = []
        for c in comments:
            by_post.setdefault(c.post_id, []).append(c)
            comment_user_ids.add(c.user_id)
            comment_ids.append(c.id)
            if c.parent_id:
                replies_by_parent.setdefault(c.parent_id, []).append(c)
        # autores dos comentários
        if comment_user_ids:
            ca = User.query.filter(User.id.in_(comment_user_ids)).all()
            comment_authors_map = {u.id: u for u in ca}
        # likes dos comentários
        if comment_ids:
            cls = CommentLike.query.filter(CommentLike.comment_id.in_(comment_ids)).all()
            for cl in cls:
                comment_likes_count[cl.comment_id] = comment_likes_count.get(cl.comment_id, 0) + 1
        # somente comentários de topo para a listagem principal
        for pid, lst in by_post.items():
            top = [c for c in lst if not c.parent_id]
            comments_count[pid] = len(lst)
            first_comments[pid] = top[:2]
            rest_comments[pid] = top[2:]

    # conexões do usuário
    conns = Connection.query.filter(
        (Connection.user_id == current_user.id) | (Connection.peer_id == current_user.id)
    ).all()
    peer_ids = set()
    for c in conns:
        peer_ids.add(c.peer_id if c.user_id == current_user.id else c.user_id)
    connections_count = len(peer_ids)

    # sugestões (usuários não conectados)
    suggestions = []
    if len(peer_ids) < 500:  # consulta simples
        q = User.query.filter(User.id != current_user.id)
        if peer_ids:
            q = q.filter(~User.id.in_(peer_ids))
        suggestions = q.order_by(User.created_at.desc()).limit(5).all()

    comments_forms = {p.id: CommentForm(prefix=f'c{p.id}') for p in posts}
    # reply forms por comentário de topo e respostas (opcionalmente só topo)
    reply_forms = {}
    for pid, lst in first_comments.items():
        for c in lst:
            reply_forms[c.id] = CommentForm(prefix=f'r{c.id}')
    for pid, lst in rest_comments.items():
        for c in lst:
            reply_forms[c.id] = CommentForm(prefix=f'r{c.id}')
    posts_count = Post.query.filter_by(user_id=current_user.id).count()
    return render_template(
        'feed/index.html',
        form=form,
        posts=posts,
        comments_forms=comments_forms,
        authors=authors_map,
        likes_count=likes_count,
        comments_count=comments_count,
        first_comments=first_comments,
        rest_comments=rest_comments,
        replies_by_parent=replies_by_parent,
        comment_likes_count=comment_likes_count,
        comment_authors=comment_authors_map,
        reply_forms=reply_forms,
        connections_count=connections_count,
        posts_count=posts_count,
        suggestions=suggestions,
    )


@feed_bp.route('/<int:post_id>/like', methods=['POST'])
@login_required
def like(post_id):
    post = Post.query.get_or_404(post_id)
    existing = PostLike.query.filter_by(user_id=current_user.id, post_id=post.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash('Like removido.', 'info')
    else:
        like = PostLike(user_id=current_user.id, post_id=post.id)
        db.session.add(like)
        if post.user_id != current_user.id:
            create_notification(
                user_id=post.user_id,
                ntype='post_like',
                text=f"{current_user.name or current_user.email} curtiu seu post.",
                url=url_for('feed.index') + f"#c{post.id}",
            )
        db.session.commit()
        flash('Post curtido.', 'success')
    return redirect(request.referrer or url_for('feed.index'))


@feed_bp.route('/<int:post_id>/comment', methods=['POST'])
@login_required
def comment(post_id):
    post = Post.query.get_or_404(post_id)
    # O template usa prefixo por post (ex.: c{{post.id}}-content). Precisamos instanciar com o mesmo prefixo.
    form = CommentForm(prefix=f'c{post_id}')
    if form.validate_on_submit():
        comment = PostComment(user_id=current_user.id, post_id=post.id, content=form.content.data)
        db.session.add(comment)
        if post.user_id != current_user.id:
            create_notification(
                user_id=post.user_id,
                ntype='post_comment',
                text=f"{current_user.name or current_user.email} comentou no seu post.",
                url=url_for('feed.index') + f"#c{post.id}",
            )
        db.session.commit()
        flash('Comentário publicado.', 'success')
    else:
        flash('Comentário inválido.', 'danger')
    return redirect(request.referrer or url_for('feed.index'))


@feed_bp.route('/comment/<int:comment_id>/like', methods=['POST'])
@login_required
def comment_like(comment_id):
    c = PostComment.query.get_or_404(comment_id)
    existing = CommentLike.query.filter_by(user_id=current_user.id, comment_id=c.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash('Like do comentário removido.', 'info')
    else:
        cl = CommentLike(user_id=current_user.id, comment_id=c.id)
        db.session.add(cl)
        if c.user_id != current_user.id:
            create_notification(
                user_id=c.user_id,
                ntype='comment_like',
                text=f"{current_user.name or current_user.email} curtiu seu comentário.",
                url=url_for('feed.index') + f"#replies-{c.id}",
            )
        db.session.commit()
        flash('Comentário curtido.', 'success')
    return redirect(request.referrer or url_for('feed.index'))


@feed_bp.route('/<int:post_id>/comment/<int:parent_id>/reply', methods=['POST'])
@login_required
def comment_reply(post_id, parent_id):
    post = Post.query.get_or_404(post_id)
    parent = PostComment.query.get_or_404(parent_id)
    if parent.post_id != post.id:
        flash('Comentário inválido.', 'danger')
        return redirect(request.referrer or url_for('feed.index'))
    form = CommentForm(prefix=f'r{parent_id}')
    if form.validate_on_submit():
        reply = PostComment(user_id=current_user.id, post_id=post.id, content=form.content.data, parent_id=parent.id)
        db.session.add(reply)
        if parent.user_id != current_user.id:
            create_notification(
                user_id=parent.user_id,
                ntype='comment_reply',
                text=f"{current_user.name or current_user.email} respondeu seu comentário.",
                url=url_for('feed.index') + f"#replies-{parent.id}",
            )
        db.session.commit()
        flash('Resposta publicada.', 'success')
    else:
        flash('Resposta inválida.', 'danger')
    return redirect(request.referrer or url_for('feed.index'))
