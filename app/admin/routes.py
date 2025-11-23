from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.decorators import admin_required
from app.extensions import db
from app.models import Job, Course, JobApplication, User
from app.jobs.forms import JobForm
from app.courses.forms import CourseForm

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    jobs_count = Job.query.count()
    courses_count = Course.query.count()
    return render_template('admin/dashboard.html', jobs_count=jobs_count, courses_count=courses_count)


# Jobs CRUD
@admin_bp.route('/jobs')
@login_required
@admin_required
def jobs_list():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    return render_template('admin/jobs_list.html', jobs=jobs)


@admin_bp.route('/jobs/new', methods=['GET', 'POST'])
@login_required
@admin_required
def jobs_new():
    form = JobForm()
    if form.validate_on_submit():
        job = Job(
            title=form.title.data,
            company=form.company.data,
            location=form.location.data or '',
            employment_type=form.employment_type.data or '',
            work_mode=form.work_mode.data or '',
            salary_range=form.salary_range.data or '',
            description=form.description.data or ''
        )
        db.session.add(job)
        db.session.commit()
        flash('Vaga criada.', 'success')
        return redirect(url_for('admin.jobs_list'))
    # GET inicial ou validação com erros
    return render_template('admin/jobs_form.html', form=form, title='Nova Vaga')


@admin_bp.route('/jobs/<int:job_id>/applications')
@login_required
@admin_required
def jobs_applications(job_id):
    job = Job.query.get_or_404(job_id)
    apps = JobApplication.query.filter_by(job_id=job.id).order_by(JobApplication.created_at.desc()).all()
    # obter usuários
    users = {u.id: u for u in User.query.filter(User.id.in_([a.user_id for a in apps])).all()} if apps else {}
    return render_template('admin/jobs_apps.html', job=job, apps=apps, users=users)


@admin_bp.route('/jobs/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def jobs_edit(job_id):
    job = Job.query.get_or_404(job_id)
    form = JobForm(obj=job)
    if form.validate_on_submit():
        form.populate_obj(job)
        db.session.commit()
        flash('Vaga atualizada.', 'success')
        return redirect(url_for('admin.jobs_list'))
    return render_template('admin/jobs_form.html', form=form, title='Editar Vaga')


@admin_bp.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
@admin_required
def jobs_delete(job_id):
    job = Job.query.get_or_404(job_id)
    db.session.delete(job)
    db.session.commit()
    flash('Vaga removida.', 'success')
    return redirect(url_for('admin.jobs_list'))


# Courses CRUD
@admin_bp.route('/courses')
@login_required
@admin_required
def courses_list():
    courses = Course.query.order_by(Course.created_at.desc()).all()
    return render_template('admin/courses_list.html', courses=courses)


@admin_bp.route('/courses/new', methods=['GET', 'POST'])
@login_required
@admin_required
def courses_new():
    form = CourseForm()
    if form.validate_on_submit():
        c = Course(
            title=form.title.data,
            provider=form.provider.data or '',
            description=form.description.data or '',
            price=form.price.data or 0
        )
        db.session.add(c)
        db.session.commit()
        flash('Curso criado.', 'success')
        return redirect(url_for('admin.courses_list'))
    return render_template('admin/courses_form.html', form=form, title='Novo Curso')


@admin_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def courses_edit(course_id):
    c = Course.query.get_or_404(course_id)
    form = CourseForm(obj=c)
    if form.validate_on_submit():
        form.populate_obj(c)
        db.session.commit()
        flash('Curso atualizado.', 'success')
        return redirect(url_for('admin.courses_list'))
    return render_template('admin/courses_form.html', form=form, title='Editar Curso')


@admin_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@login_required
@admin_required
def courses_delete(course_id):
    c = Course.query.get_or_404(course_id)
    db.session.delete(c)
    db.session.commit()
    flash('Curso removido.', 'success')
    return redirect(url_for('admin.courses_list'))
