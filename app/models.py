from datetime import datetime
from typing import Optional
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from .extensions import db
from flask import current_app


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    name = db.Column(db.String(120), default='')
    avatar_url = db.Column(db.String(512), default='')
    bio = db.Column(db.Text, default='')
    title = db.Column(db.String(120), default='')
    industry = db.Column(db.String(120), default='')
    skills = db.Column(db.Text, default='')  # CSV simples por enquanto

    email_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    notif_email = db.Column(db.Boolean, default=True)
    profile_visibility = db.Column(db.String(20), default='public')  # public, connections
    plan = db.Column(db.String(20), default='free')  # free, plus, enterprise
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    mentor_profile = db.relationship('MentorProfile', backref='user', uselist=False, lazy='joined')

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def serializer(self) -> URLSafeTimedSerializer:
        return URLSafeTimedSerializer(
            secret_key=current_app.config['SECRET_KEY'],
            salt=current_app.config['SECURITY_PASSWORD_SALT']
        )

    def generate_token(self, purpose: str, user_id: Optional[int] = None) -> str:
        return self.serializer.dumps({'purpose': purpose, 'uid': user_id or self.id})

    @staticmethod
    def verify_token(token: str, purpose: str, max_age: int = 3600) -> Optional['User']:
        s = URLSafeTimedSerializer(
            secret_key=current_app.config['SECRET_KEY'],
            salt=current_app.config['SECURITY_PASSWORD_SALT']
        )
        try:
            data = s.loads(token, max_age=max_age)
            if data.get('purpose') != purpose:
                return None
            uid = data.get('uid')
            return User.query.get(int(uid)) if uid is not None else None
        except (BadSignature, SignatureExpired):
            return None


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(512), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class PostLike(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='uq_like_user_post'),)


class PostComment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('post_comment.id'), index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class CommentLike(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    comment_id = db.Column(db.Integer, db.ForeignKey('post_comment.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id', 'comment_id', name='uq_like_user_comment'),)


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(200), default='')
    employment_type = db.Column(db.String(100), default='')  # CLT, PJ, etc.
    work_mode = db.Column(db.String(100), default='')  # Remoto, Presencial, Híbrido
    salary_range = db.Column(db.String(100), default='')
    description = db.Column(db.Text, default='')
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class JobApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    cover_letter = db.Column(db.Text, default='')
    resume_url = db.Column(db.String(512), default='')
    status = db.Column(db.String(50), default='submitted')  # submitted, reviewed, accepted, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('job_id', 'user_id', name='uq_job_user'),)


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    provider = db.Column(db.String(200), default='')
    description = db.Column(db.Text, default='')
    price = db.Column(db.Numeric(10, 2), default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class CourseEnrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    status = db.Column(db.String(50), default='enrolled')  # enrolled, completed, canceled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('course_id', 'user_id', name='uq_course_user'),)


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    type = db.Column(db.String(100), default='')
    data = db.Column(db.Text, default='')
    url = db.Column(db.String(512), default='')
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class NotificationPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    type = db.Column(db.String(100), nullable=False)
    enabled = db.Column(db.Boolean, default=True)
    __table_args__ = (db.UniqueConstraint('user_id', 'type', name='uq_notif_pref'),)


class ConnectionRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('sender_id', 'receiver_id', name='uq_conn_req'),)


class Connection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    peer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id', 'peer_id', name='uq_connection'),)


class SavedJob(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id', 'job_id', name='uq_saved_job'),)


class MessageThread(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_a_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    user_b_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_a_id', 'user_b_id', name='uq_thread_users'),)


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    thread_id = db.Column(db.Integer, db.ForeignKey('message_thread.id'), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    starts_at = db.Column(db.DateTime, nullable=True)
    ends_at = db.Column(db.DateTime, nullable=True)
    kind = db.Column(db.String(20), default='event')  # event, webinar, mentorship
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class EventRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('event_id', 'user_id', name='uq_event_user'),)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    price = db.Column(db.Numeric(10, 2), default=0)
    kind = db.Column(db.String(50), default='template')  # template, course
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    main_image_url = db.Column(db.String(512), default='')
    location = db.Column(db.String(200), default='')
    condition = db.Column(db.String(50), default='used')
    category = db.Column(db.String(100), default='general')
    is_sold = db.Column(db.Boolean, default=False)


class Purchase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('product_id', 'user_id', name='uq_product_user'),)


class AIChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)  # user, assistant, system
    content = db.Column(db.Text, nullable=False)
    topic = db.Column(db.String(50), default='geral')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class MentorProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True, index=True)
    is_mentor = db.Column(db.Boolean, default=False, index=True)
    specialization = db.Column(db.Text, default='') # Ex: "Desenvolvimento de Carreira, Liderança, Marketing Digital"
    hourly_rate = db.Column(db.Numeric(10, 2), default=0)
    availability = db.Column(db.Text, default='') # Ex: "Seg-Sex, 18h-22h"
    is_active = db.Column(db.Boolean, default=True, index=True)


class CallSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_uuid = db.Column(db.String(36), unique=True, nullable=False, index=True)
    caller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    callee_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    scheduled_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, default=30)
    status = db.Column(db.String(20), default='scheduled', index=True) # scheduled, completed, canceled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    caller = db.relationship('User', foreign_keys=[caller_id])
    callee = db.relationship('User', foreign_keys=[callee_id])
