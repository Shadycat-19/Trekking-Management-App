from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from extensions import db
from models import Staff, Trek, Booking

staff_bp = Blueprint('staff', __name__)


def staff_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not isinstance(current_user, Staff):
            abort(403)
        if current_user.blacklisted or current_user.status != 'approved':
            abort(403)
        return f(*args, **kwargs)
    return decorated


@staff_bp.route('/dashboard')
@staff_required
def dashboard():
    accepted_treks = Trek.query.filter_by(staff_id=current_user.id, staff_assignment_status='Accepted').all()
    pending_treks = Trek.query.filter_by(staff_id=current_user.id, staff_assignment_status='Pending').all()
    
    total_bookings = 0
    for t in accepted_treks:
        total_bookings += t.bookings.filter_by(status='Booked').count()

    upcoming = [t for t in accepted_treks if t.status in ('Open', 'Approved')]
    return render_template('staff/dashboard.html',
                           accepted_treks=accepted_treks,
                           pending_treks=pending_treks,
                           total_bookings=total_bookings,
                           upcoming=upcoming)


@staff_bp.route('/trek/<int:trek_id>/update', methods=['GET', 'POST'])
@staff_required
def update_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.staff_id != current_user.id:
        abort(403)

    if request.method == 'POST':
        new_slots = request.form.get('available_slots')
        new_status = request.form.get('status')

        if new_slots is not None:
            slots = int(new_slots)
            booked_count = trek.bookings.filter_by(status='Booked').count()
            if slots < booked_count:
                flash(f'Cannot set slots below current bookings ({booked_count}).', 'danger')
            else:
                trek.available_slots = slots
        if new_status in ('Open', 'Closed', 'Completed'):
            if trek.status != new_status:
                trek.status = new_status
                if new_status == 'Completed':
                    Booking.query.filter_by(trek_id=trek.id, status='Booked').update({Booking.status: 'Completed'})
                elif new_status in ('Open', 'Closed'):
                    Booking.query.filter_by(trek_id=trek.id, status='Completed').update({Booking.status: 'Booked'})
        db.session.commit()
        flash('Trek updated successfully.', 'success')
        return redirect(url_for('staff.dashboard'))

    return render_template('staff/update_trek.html', trek=trek)


@staff_bp.route('/trek/<int:trek_id>/trekkers')
@staff_required
def view_trekkers(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.staff_id != current_user.id:
        abort(403)
    bookings = trek.bookings.order_by(Booking.booking_date.desc()).all()
    return render_template('staff/trekkers.html', trek=trek, bookings=bookings)


@staff_bp.route('/trek/<int:trek_id>/accept', methods=['POST'])
@staff_required
def accept_assignment(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.staff_id != current_user.id:
        abort(403)
    trek.staff_assignment_status = 'Accepted'
    db.session.commit()
    flash(f'You have accepted the assignment for "{trek.name}".', 'success')
    return redirect(url_for('staff.dashboard'))


@staff_bp.route('/trek/<int:trek_id>/decline', methods=['POST'])
@staff_required
def decline_assignment(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.staff_id != current_user.id:
        abort(403)
    trek.staff_id = None
    trek.staff_assignment_status = 'Accepted'
    db.session.commit()
    flash(f'You have declined the assignment for "{trek.name}".', 'warning')
    return redirect(url_for('staff.dashboard'))


@staff_bp.route('/trek/<int:trek_id>/opt-out', methods=['POST'], endpoint='opt_out_trek')
@staff_required
def Opt_Out_Trek(trek_id):
    TrekId = trek_id
    CurrentTrek = Trek.query.get_or_404(TrekId)
    if CurrentTrek.staff_id != current_user.id:
        abort(403)
    if CurrentTrek.staff_assignment_status != 'Accepted':
        flash('You can only opt out of treks you have already accepted.', 'danger')
        return redirect(url_for('staff.dashboard'))
    CurrentTrek.staff_id = None
    CurrentTrek.staff_assignment_status = 'Accepted'
    db.session.commit()
    flash(f'You have opted out of "{CurrentTrek.name}". The trek remains active and will need a new guide assignment.', 'warning')
    return redirect(url_for('staff.dashboard'))
