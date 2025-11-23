from flask import Blueprint, render_template, request
from flask_login import login_required
from app.models import User, Job, Post
from sqlalchemy import or_

search_bp = Blueprint('search', __name__, url_prefix='/search')


@search_bp.route('/')
@login_required
def index():
    q = request.args.get('q', '').strip()
    tab = request.args.get('tab', 'users')
    sel_id = request.args.get('id', type=int)

    users = jobs = posts = []
    selected_user = selected_job = selected_post = None
    if q:
        like = f"%{q}%"
        users = User.query.filter(or_(User.name.ilike(like), User.title.ilike(like), User.industry.ilike(like))).limit(50).all()
        jobs = Job.query.filter(or_(Job.title.ilike(like), Job.company.ilike(like), Job.location.ilike(like))).order_by(Job.created_at.desc()).limit(50).all()
        posts = Post.query.filter(Post.content.ilike(like)).order_by(Post.created_at.desc()).limit(50).all()

    if tab == 'users' and users:
        selected_user = next((u for u in users if u.id == sel_id), users[0])
    elif tab == 'jobs' and jobs:
        selected_job = next((j for j in jobs if j.id == sel_id), jobs[0])
    elif tab == 'posts' and posts:
        selected_post = next((p for p in posts if p.id == sel_id), posts[0])

    return render_template(
        'search/index.html',
        q=q,
        tab=tab,
        users=users,
        jobs=jobs,
        posts=posts,
        selected_user=selected_user,
        selected_job=selected_job,
        selected_post=selected_post,
    )
