import os
from flask import Flask, render_template, redirect, url_for
from flask_login import current_user
from config import Config
from extensions import db, login_manager
from models import User, Staff
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.staff import staff_bp
from routes.user import user_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(os.path.join(app.config['BASE_DIR'], 'instance'), exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        if user_id.startswith('staff-'):
            staff_id = int(user_id.split('-')[1])
            return Staff.query.get(staff_id)
        elif user_id.startswith('user-'):
            user_id_int = int(user_id.split('-')[1])
            return User.query.get(user_id_int)
        return None

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    app.register_blueprint(user_bp, url_prefix='/user')

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('500.html'), 500

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if isinstance(current_user, User):
                if current_user.role == 'admin':
                    return redirect(url_for('admin.dashboard'))
                return redirect(url_for('user.dashboard'))
            if isinstance(current_user, Staff):
                return redirect(url_for('staff.dashboard'))
        return redirect(url_for('auth.login'))

    with app.app_context():
        db.create_all()
        _seed_admin()

    return app


def _seed_admin():
    """Create the default admin account if it does not exist."""
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            name='Administrator',
            username='admin',
            email='admin@trekapp.com',
            phone='0000000000',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('[+] Default admin created: username=admin, password=admin123')


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5002)
