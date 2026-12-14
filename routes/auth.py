from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User, Staff

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return _redirect_dashboard()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'user')

        if role == 'staff':
            staff = Staff.query.filter_by(username=username).first()
            if staff and staff.check_password(password):
                if staff.blacklisted:
                    flash('Your account has been blacklisted. Contact admin.', 'danger')
                    return redirect(url_for('auth.login'))
                if staff.status == 'pending':
                    flash('Your account is pending admin approval.', 'warning')
                    return redirect(url_for('auth.login'))
                if staff.status == 'rejected':
                    flash('Your registration has been rejected.', 'danger')
                    return redirect(url_for('auth.login'))
                login_user(staff)
                flash(f'Welcome back, {staff.name}!', 'success')
                return redirect(url_for('staff.dashboard'))
            else:
                flash('Invalid staff credentials.', 'danger')
        else:
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                if user.blacklisted:
                    flash('Your account has been blacklisted. Contact admin.', 'danger')
                    return redirect(url_for('auth.login'))
                login_user(user)
                flash(f'Welcome back, {user.name}!', 'success')
                if user.role == 'admin':
                    return redirect(url_for('admin.dashboard'))
                return redirect(url_for('user.dashboard'))
            else:
                flash('Invalid username or password.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/register/trekker', methods=['GET', 'POST'])
def register_trekker():
    if current_user.is_authenticated:
        return _redirect_dashboard()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        errors = []
        if not all([name, username, email, password]):
            errors.append('All required fields must be filled.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')
        if Staff.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if Staff.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register_trekker.html')

        user = User(
            name=name,
            username=username,
            email=email,
            phone=phone,
            age=int(age) if age.isdigit() else None,
            gender=gender,
            role='user'
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_trekker.html')


@auth_bp.route('/register/staff', methods=['GET', 'POST'])
def register_staff():
    if current_user.is_authenticated:
        return _redirect_dashboard()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        experience = request.form.get('experience', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        errors = []
        if not all([name, username, email, password]):
            errors.append('All required fields must be filled.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if Staff.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if Staff.query.filter_by(email=email).first():
            errors.append('Email already registered.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register_staff.html')

        staff = Staff(
            name=name,
            username=username,
            email=email,
            phone=phone,
            age=int(age) if age.isdigit() else None,
            gender=gender,
            experience=experience,
            address=address,
            status='pending'
        )
        staff.set_password(password)
        db.session.add(staff)
        db.session.commit()
        flash('Staff registration submitted! Await admin approval.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_staff.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


def _redirect_dashboard():
    from flask import current_app
    from models import Staff
    if isinstance(current_user, Staff):
        return redirect(url_for('staff.dashboard'))
    if current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('user.dashboard'))
