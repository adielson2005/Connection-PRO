from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Job, JobApplication, SavedJob, User
from app.notifications.service import create_notification
from app.utils import save_upload
from .forms import JobForm, ApplicationForm

jobs_bp = Blueprint('jobs', __name__, url_prefix='/jobs')


@jobs_bp.route('/')
@login_required
def index():
    jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).all()
    return render_template('jobs/list.html', jobs=jobs)


@jobs_bp.route('/<int:job_id>', methods=['GET', 'POST'])
@login_required
def detail(job_id):
    job = Job.query.get_or_404(job_id)
    form = ApplicationForm()
    if form.validate_on_submit():
        resume_url = ''
        if form.resume.data:
            try:
                resume_url = save_upload(form.resume.data, subdir='resumes', kind='doc')
            except Exception:
                flash('Falha ao enviar currículo (apenas PDF).', 'danger')
                return redirect(url_for('jobs.detail', job_id=job.id))
        # evitar duplicidade
        exists = JobApplication.query.filter_by(job_id=job.id, user_id=current_user.id).first()
        if exists:
            flash('Você já se candidatou a esta vaga.', 'info')
        else:
            app_obj = JobApplication(job_id=job.id, user_id=current_user.id, cover_letter=form.cover_letter.data or '', resume_url=resume_url)
            db.session.add(app_obj)
            # notificar criador da vaga
            if job.created_by and job.created_by != current_user.id:
                create_notification(
                    user_id=job.created_by,
                    ntype='job_application',
                    text=f"{current_user.name or current_user.email} se candidatou à vaga: {job.title}",
                    url=url_for('jobs.detail', job_id=job.id),
                )
            db.session.commit()
            flash('Candidatura enviada.', 'success')
        return redirect(url_for('jobs.detail', job_id=job.id))
    return render_template('jobs/detail.html', job=job, form=form)


@jobs_bp.route('/<int:job_id>/save', methods=['POST'])
@login_required
def save(job_id):
    job = Job.query.get_or_404(job_id)
    existing = SavedJob.query.filter_by(user_id=current_user.id, job_id=job.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash('Vaga removida dos salvos.', 'info')
    else:
        db.session.add(SavedJob(user_id=current_user.id, job_id=job.id))
        db.session.commit()
        flash('Vaga salva.', 'success')
    return redirect(request.referrer or url_for('jobs.detail', job_id=job.id))


@jobs_bp.route('/saved')
@login_required
def saved():
    items = SavedJob.query.filter_by(user_id=current_user.id).all()
    jobs = []
    for it in items:
        j = Job.query.get(it.job_id)
        if j:
            jobs.append(j)
    return render_template('jobs/saved.html', jobs=jobs)


@jobs_bp.route('/applications')
@login_required
def my_applications():
    apps = JobApplication.query.filter_by(user_id=current_user.id).order_by(JobApplication.created_at.desc()).all()
    return render_template('jobs/applications.html', apps=apps)
