from datetime import datetime, timedelta
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Post, PostLike, PostComment, Connection, JobApplication, CourseEnrollment
from sqlalchemy import func

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')


@analytics_bp.route('/')
@login_required
def index():
    uid = current_user.id
    counts = {
        'posts': Post.query.filter_by(user_id=uid).count(),
        'likes': PostLike.query.filter_by(user_id=uid).count(),
        'comments': PostComment.query.filter_by(user_id=uid).count(),
        'connections': Connection.query.filter((Connection.user_id==uid)|(Connection.peer_id==uid)).count(),
        'applications': JobApplication.query.filter_by(user_id=uid).count(),
        'enrollments': CourseEnrollment.query.filter_by(user_id=uid).count(),
    }
    # últimos 7 dias de posts
    end = datetime.utcnow().date()
    start = end - timedelta(days=6)
    daily = { (start + timedelta(days=i)).isoformat(): 0 for i in range(7) }
    rows = (
        Post.query
        .with_entities(func.date(Post.created_at), func.count())
        .filter(Post.user_id==uid, Post.created_at >= start)
        .group_by(func.date(Post.created_at))
        .all()
    )
    for d, c in rows:
        daily[str(d)] = c
    labels = list(daily.keys())
    values = list(daily.values())
    return render_template('analytics/index.html', counts=counts, labels=labels, values=values)
