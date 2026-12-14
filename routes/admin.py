import os
import csv
import io
from datetime import datetime, date, timedelta
from functools import wraps
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, abort, current_app, send_file)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import User, Staff, Trek, Booking, Waitlist

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not isinstance(current_user, User) or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS'])

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    total_users = User.query.filter_by(role='user').count()
    total_staff = Staff.query.count()
    total_treks = Trek.query.count()
    total_bookings = Booking.query.count()
    pending_approvals = Staff.query.filter_by(status='pending').count()
    open_treks = Trek.query.filter_by(status='Open').count()

    recent_bookings = (Booking.query
                       .order_by(Booking.booking_date.desc())
                       .limit(10).all())
    recent_staff = (Staff.query
                    .order_by(Staff.created_at.desc())
                    .limit(5).all())

    trek_status_counts = {}
    for status_name in ['Pending', 'Approved', 'Open', 'Closed', 'Completed']:
        trek_status_counts[status_name] = Trek.query.filter_by(status=status_name).count()

    difficulty_counts = {}
    for difficulty_level in ['Easy', 'Moderate', 'Hard']:
        difficulty_counts[difficulty_level] = Trek.query.filter_by(difficulty=difficulty_level).count()

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        total_staff=total_staff,
        total_treks=total_treks,
        total_bookings=total_bookings,
        pending_approvals=pending_approvals,
        open_treks=open_treks,
        recent_bookings=recent_bookings,
        recent_staff=recent_staff,
        trek_status_counts=trek_status_counts,
        difficulty_counts=difficulty_counts
    )


@admin_bp.route('/treks')
@admin_required
def treks():
    search_query = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Trek.query
    if search_query:
        query = query.filter(
            Trek.name.ilike(f'%{search_query}%') |
            Trek.location.ilike(f'%{search_query}%')
        )
    if status_filter:
        query = query.filter_by(status=status_filter)

    treks_paginated = query.order_by(Trek.created_at.desc()).paginate(page=page, per_page=10)
    all_staff = Staff.query.filter_by(status='approved', blacklisted=False).all()
    return render_template(
        'admin/treks.html',
        treks=treks_paginated,
        q=search_query,
        status_filter=status_filter,
        all_staff=all_staff
    )


@admin_bp.route('/treks/add', methods=['GET', 'POST'])
@admin_required
def add_trek():
    all_staff = Staff.query.filter_by(status='approved', blacklisted=False).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        difficulty = request.form.get('difficulty', '').strip()
        duration_days = request.form.get('duration_days', 0)
        total_slots = request.form.get('total_slots', 0)
        price = request.form.get('price', 0.0)
        staff_id = request.form.get('staff_id') or None
        guide_gender_req = request.form.get('guide_gender_req', 'Any')
        status = request.form.get('status', 'Pending')
        start_date_str = request.form.get('start_date', '')
        end_date_str = request.form.get('end_date', '')

        tomorrow_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
        if not all([name, location, difficulty, duration_days, total_slots]):
            flash('Please fill all required fields.', 'danger')
            return render_template('admin/add_trek.html', all_staff=all_staff, tomorrow_str=tomorrow_str)

        if staff_id:
            staff = db.session.get(Staff, int(staff_id))
            if guide_gender_req != 'Any' and staff.gender != guide_gender_req:
                flash(f"Cannot assign {staff.name} ({staff.gender}) because this trek requires a {guide_gender_req} guide.", 'danger')
                return render_template('admin/add_trek.html', all_staff=all_staff, tomorrow_str=tomorrow_str)

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
        if start_date is None or start_date <= date.today():
            flash('Trek start date must be in the future (tomorrow or later).', 'danger')
            return render_template('admin/add_trek.html', all_staff=all_staff, tomorrow_str=tomorrow_str)

        end_date = start_date + timedelta(days=int(duration_days)) if start_date else None

        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], unique_name))
                image_filename = unique_name

        weather_type = request.form.get('weather_type', 'Warm')
        itinerary = request.form.get('itinerary', '').strip()
        meeting_point = request.form.get('meeting_point', '').strip()
        is_kid_friendly = request.form.get('is_kid_friendly') == 'on'
        if difficulty != 'Easy':
            is_kid_friendly = False
        wheelchair_accessible = request.form.get('wheelchair_accessible') == 'on'
        visually_impaired_friendly = request.form.get('visually_impaired_friendly') == 'on'

        trek = Trek(
            name=name,
            location=location,
            description=description,
            difficulty=difficulty,
            duration_days=int(duration_days),
            total_slots=int(total_slots),
            available_slots=int(total_slots),
            price=float(price),
            staff_id=int(staff_id) if staff_id else None,
            guide_gender_req=guide_gender_req,
            status=status,
            start_date=start_date,
            end_date=end_date,
            image_filename=image_filename,
            weather_type=weather_type,
            itinerary=itinerary,
            meeting_point=meeting_point,
            staff_assignment_status='Pending' if staff_id else 'Accepted',
            is_kid_friendly=is_kid_friendly,
            wheelchair_accessible=wheelchair_accessible,
            visually_impaired_friendly=visually_impaired_friendly
        )
        db.session.add(trek)
        db.session.commit()
        flash(f'Trek "{name}" added successfully!', 'success')
        return redirect(url_for('admin.treks'))

    tomorrow_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
    return render_template('admin/add_trek.html', all_staff=all_staff, tomorrow_str=tomorrow_str)


@admin_bp.route('/treks/<int:trek_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    all_staff = Staff.query.filter_by(status='approved', blacklisted=False).all()

    if request.method == 'POST':
        trek.name = request.form.get('name', trek.name).strip()
        trek.location = request.form.get('location', trek.location).strip()
        trek.description = request.form.get('description', '').strip()
        trek.difficulty = request.form.get('difficulty', trek.difficulty)
        trek.duration_days = int(request.form.get('duration_days', trek.duration_days))
        trek.total_slots = int(request.form.get('total_slots', trek.total_slots))
        trek.available_slots = int(request.form.get('available_slots', trek.available_slots))
        trek.price = float(request.form.get('price', trek.price))
        staff_id = request.form.get('staff_id') or None
        if staff_id:
            new_staff_id = int(staff_id)
            if trek.staff_id != new_staff_id:
                trek.staff_id = new_staff_id
                trek.staff_assignment_status = 'Pending'
        else:
            trek.staff_id = None
            trek.staff_assignment_status = 'Accepted'

        guide_gender_req = request.form.get('guide_gender_req', 'Any')

        if staff_id:
            staff = db.session.get(Staff, int(staff_id))
            if guide_gender_req != 'Any' and staff.gender != guide_gender_req:
                flash(f"Cannot assign {staff.name} ({staff.gender}) because this trek requires a {guide_gender_req} guide.", 'danger')
                tomorrow_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
                return render_template('admin/edit_trek.html', trek=trek, all_staff=all_staff, today=date.today(), tomorrow_str=tomorrow_str)

        trek.guide_gender_req = guide_gender_req
        trek.weather_type = request.form.get('weather_type', trek.weather_type)
        trek.itinerary = request.form.get('itinerary', '').strip()
        trek.meeting_point = request.form.get('meeting_point', '').strip()
        
        is_kid_friendly = request.form.get('is_kid_friendly') == 'on'
        if trek.difficulty != 'Easy':
            is_kid_friendly = False
        trek.is_kid_friendly = is_kid_friendly
        trek.wheelchair_accessible = request.form.get('wheelchair_accessible') == 'on'
        trek.visually_impaired_friendly = request.form.get('visually_impaired_friendly') == 'on'
        new_status = request.form.get('status', trek.status)
        if new_status != trek.status:
            trek.status = new_status
            if new_status == 'Completed':
                Booking.query.filter_by(trek_id=trek.id, status='Booked').update({Booking.status: 'Completed'})
            elif new_status in ('Open', 'Closed', 'Approved', 'Pending'):
                Booking.query.filter_by(trek_id=trek.id, status='Completed').update({Booking.status: 'Booked'})
        start_date_str = request.form.get('start_date', '')
        new_start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
        if new_start_date:
            if new_start_date != trek.start_date and new_start_date <= date.today():
                flash('Trek start date must be in the future (tomorrow or later).', 'danger')
                tomorrow_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
                return render_template('admin/edit_trek.html', trek=trek, all_staff=all_staff, today=date.today(), tomorrow_str=tomorrow_str)
            trek.start_date = new_start_date

        if trek.start_date and trek.duration_days:
            trek.end_date = trek.start_date + timedelta(days=trek.duration_days)
        trek.updated_at = datetime.utcnow()

        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], unique_name))
                trek.image_filename = unique_name

        db.session.commit()
        flash('Trek updated successfully!', 'success')
        return redirect(url_for('admin.treks'))

    tomorrow_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
    return render_template('admin/edit_trek.html', trek=trek, all_staff=all_staff, today=date.today(), tomorrow_str=tomorrow_str)


@admin_bp.route('/treks/<int:trek_id>/delete', methods=['POST'])
@admin_required
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash(f'Trek "{trek.name}" deleted.', 'success')
    return redirect(url_for('admin.treks'))



@admin_bp.route('/staff')
@admin_required
def staff():
    search_query = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Staff.query
    if search_query:
        query = query.filter(
            Staff.name.ilike(f'%{search_query}%') |
            Staff.username.ilike(f'%{search_query}%') |
            Staff.email.ilike(f'%{search_query}%')
        )
    if status_filter:
        query = query.filter_by(status=status_filter)

    staff_members = query.order_by(Staff.created_at.desc()).paginate(page=page, per_page=10)
    return render_template(
        'admin/staff.html',
        staff=staff_members,
        q=search_query,
        status_filter=status_filter
    )


@admin_bp.route('/staff/<int:staff_id>/approve', methods=['POST'])
@admin_required
def approve_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    staff_member.status = 'approved'
    db.session.commit()
    flash(f'{staff_member.name} has been approved.', 'success')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/<int:staff_id>/reject', methods=['POST'])
@admin_required
def reject_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    staff_member.status = 'rejected'
    db.session.commit()
    flash(f'{staff_member.name} has been rejected.', 'warning')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/<int:staff_id>/blacklist', methods=['POST'])
@admin_required
def blacklist_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    staff_member.blacklisted = not staff_member.blacklisted
    action_taken = 'blacklisted' if staff_member.blacklisted else 'un-blacklisted'
    db.session.commit()
    flash(f'{staff_member.name} has been {action_taken}.', 'warning')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/<int:staff_id>/delete', methods=['POST'])
@admin_required
def delete_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    Trek.query.filter_by(staff_id=staff_id).update({Trek.staff_id: None})
    
    db.session.delete(staff_member)
    db.session.commit()
    flash(f'Staff member "{staff_member.name}" has been removed.', 'success')
    return redirect(url_for('admin.staff'))



@admin_bp.route('/trekkers')
@admin_required
def trekkers():
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = User.query.filter_by(role='user')
    if search_query:
        query = query.filter(
            User.name.ilike(f'%{search_query}%') |
            User.username.ilike(f'%{search_query}%') |
            User.email.ilike(f'%{search_query}%')
        )

    registered_users = query.order_by(User.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('admin/trekkers.html', users=registered_users, q=search_query)


@admin_bp.route('/trekkers/<int:user_id>/blacklist', methods=['POST'])
@admin_required
def blacklist_user(user_id):
    user = User.query.get_or_404(user_id)
    user.blacklisted = not user.blacklisted
    action_taken = 'blacklisted' if user.blacklisted else 'un-blacklisted'
    db.session.commit()
    flash(f'{user.name} has been {action_taken}.', 'warning')
    return redirect(url_for('admin.trekkers'))


@admin_bp.route('/trekkers/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    treks_to_promote = []
    for booking in user.bookings:
        if booking.status == 'Booked':
            booking.trek.available_slots += booking.num_people
            treks_to_promote.append(booking.trek_id)
            
    db.session.delete(user)
    db.session.commit()
    for t_id in treks_to_promote:
        Waitlist.promote(t_id)
    flash(f'Trekker "{user.name}" has been deleted.', 'success')
    return redirect(url_for('admin.trekkers'))



@admin_bp.route('/bookings')
@admin_required
def bookings():
    page = request.args.get('page', 1, type=int)
    trek_filter = request.args.get('trek_id', '')
    status_filter = request.args.get('status', '')

    query = Booking.query
    if trek_filter:
        query = query.filter_by(trek_id=int(trek_filter))
    if status_filter:
        query = query.filter_by(status=status_filter)

    bookings_paginated = query.order_by(Booking.booking_date.desc()).paginate(page=page, per_page=15)
    all_treks = Trek.query.order_by(Trek.name).all()
    return render_template('admin/bookings.html',
                           bookings=bookings_paginated,
                           all_treks=all_treks,
                           trek_filter=trek_filter,
                           status_filter=status_filter)


@admin_bp.route('/export/bookings')
@admin_required
def export_bookings():
    bookings = Booking.query.all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Trekker', 'Trek', 'Booking Date', 'Status', 'Payment'])
    for booking in bookings:
        writer.writerow([
            booking.id,
            booking.trekker.name if booking.trekker else '',
            booking.trek.name if booking.trek else '',
            booking.booking_date.strftime('%Y-%m-%d'),
            booking.status,
            booking.payment_status
        ])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='bookings_export.csv'
    )


@admin_bp.route('/export/treks')
@admin_required
def export_treks():
    treks = Trek.query.all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Location', 'Difficulty', 'Duration', 'Slots', 'Available', 'Price', 'Status'])
    for trek in treks:
        writer.writerow([
            trek.id, trek.name, trek.location, trek.difficulty,
            trek.duration_days, trek.total_slots, trek.available_slots,
            trek.price, trek.status
        ])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='treks_export.csv'
    )
