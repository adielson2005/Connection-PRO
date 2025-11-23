from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Course, CourseEnrollment, Notification
from .forms import CourseForm

courses_bp = Blueprint('courses', __name__, url_prefix='/courses')


@courses_bp.route('/')
@login_required
def index():
    courses = Course.query.filter_by(is_active=True).order_by(Course.created_at.desc()).all()
    return render_template('courses/list.html', courses=courses)


@courses_bp.route('/<int:course_id>', methods=['GET', 'POST'])
@login_required
def detail(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        # inscrição
        exists = CourseEnrollment.query.filter_by(course_id=course.id, user_id=current_user.id).first()
        if exists:
            flash('Você já está inscrito neste curso.', 'info')
        else:
            enr = CourseEnrollment(course_id=course.id, user_id=current_user.id)
            db.session.add(enr)
            # notificar criador do curso
            if course.created_by and course.created_by != current_user.id:
                db.session.add(Notification(user_id=course.created_by, type='course_enrollment', data=f"{current_user.name or current_user.email} se inscreveu no curso: {course.title}"))
            db.session.commit()
            flash('Inscrição realizada com sucesso.', 'success')
        return redirect(url_for('courses.detail', course_id=course.id))
    return render_template('courses/detail.html', course=course)
