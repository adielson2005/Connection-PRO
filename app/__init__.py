import os
import click
from flask import Flask, render_template
from dotenv import load_dotenv
from .extensions import db, migrate, login_manager, mail, csrf
from .models import User


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True, template_folder="../templates", static_folder="../static")

    # Load .env before reading configuration
    load_dotenv()

    from config import config_by_name
    cfg = config_by_name.get(config_name or os.environ.get('FLASK_ENV', 'default'), config_by_name['default'])
    app.config.from_object(cfg)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    login_manager.login_view = 'auth.login'

    # Blueprints
    from .auth.routes import auth_bp
    from .main.routes import main_bp
    from .feed.routes import feed_bp
    from .jobs.routes import jobs_bp
    from .courses.routes import courses_bp
    from .notifications.routes import notifications_bp
    from .admin.routes import admin_bp
    from .connections.routes import connections_bp
    from .messages.routes import messages_bp
    from .search.routes import search_bp
    from .ai.routes import ai_bp
    from .events.routes import events_bp
    from .marketplace.routes import marketplace_bp
    from .groups.routes import groups_bp
    from .billing.routes import billing_bp
    from .analytics.routes import analytics_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(feed_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(courses_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(connections_bp)
    app.register_blueprint(messages_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(marketplace_bp)
    app.register_blueprint(groups_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(analytics_bp)

    # Context processors
    @app.context_processor
    def inject_notifications():
        from flask_login import current_user
        try:
            if current_user.is_authenticated:
                from .models import Notification
                unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            else:
                unread = 0
        except Exception:
            unread = 0
        return {'notif_unread_count': unread}

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('errors/500.html'), 500

    # Ensure DB exists in SQLite dev (optional)
    with app.app_context():
        # Ensure upload folder exists
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        if (
            app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite:///') and
            app.config.get('AUTO_CREATE_DB', True)
        ):
            db.create_all()

    # Optional: serve service worker if present in static root
    @app.route('/service-worker.js')
    def service_worker():
        try:
            return app.send_static_file('service-worker.js')
        except Exception:
            # if missing, fall back to 404 (handled above)
            return render_template('errors/404.html'), 404

    @app.cli.command('create-admin')
    @click.option('--email', prompt=True)
    @click.option('--password', prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option('--name', default='', show_default=True)
    @click.option('--verify/--no-verify', default=True)
    def create_admin(email, password, name, verify):
        e = email.strip().lower()
        user = User.query.filter_by(email=e).first()
        if user:
            user.set_password(password)
            user.is_admin = True
            if name:
                user.name = name
            if verify:
                user.email_verified = True
            db.session.commit()
            click.echo(f'Admin atualizado: {e}')
        else:
            u = User(email=e, is_admin=True, email_verified=verify, name=name or '')
            u.set_password(password)
            db.session.add(u)
            db.session.commit()
            click.echo(f'Admin criado: {e}')

    return app
