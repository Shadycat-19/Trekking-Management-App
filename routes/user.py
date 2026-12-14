from datetime import date
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from extensions import db
from models import User, Trek, Booking, Staff, Waitlist, GroupMember, Rating

user_bp = Blueprint('user', __name__)


def trekker_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not isinstance(current_user, User) or current_user.role != 'user':
            abort(403)
        if current_user.blacklisted:
            flash('Your account has been blacklisted.', 'danger')
            from flask_login import logout_user
            logout_user()
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@user_bp.route('/dashboard')
@trekker_required
def dashboard():
    upcoming_bookings = (Booking.query
                         .filter_by(user_id=current_user.id, status='Booked')
                         .order_by(Booking.booking_date.desc()).all())
    completed = (Booking.query
                 .filter_by(user_id=current_user.id, status='Completed')
                 .count())
    cancelled = (Booking.query
                 .filter_by(user_id=current_user.id, status='Cancelled')
                 .count())
    return render_template('user/dashboard.html',
                           upcoming_bookings=upcoming_bookings,
                           completed=completed,
                           cancelled=cancelled)


@user_bp.route('/treks')
@trekker_required
def browse_treks():
    q = request.args.get('q', '')
    difficulty = request.args.get('difficulty', '')
    duration = request.args.get('duration', '')
    language = request.args.get('language', '')
    kid_friendly = request.args.get('kid_friendly') == 'on'
    wheelchair = request.args.get('wheelchair') == 'on'
    vi_friendly = request.args.get('vi_friendly') == 'on'
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)

    query = Trek.query.filter(Trek.status.in_(['Open']))
    if q:
        query = query.filter(
            Trek.name.ilike(f'%{q}%') | Trek.location.ilike(f'%{q}%')
        )
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if duration:
        try:
            d = int(duration)
            query = query.filter(Trek.duration_days <= d)
        except ValueError:
            pass
    if language:
        query = query.join(Trek.assigned_staff).filter(Staff.languages.ilike(f'%{language}%'))
    if kid_friendly:
        query = query.filter_by(is_kid_friendly=True)
    if wheelchair:
        query = query.filter_by(wheelchair_accessible=True)
    if vi_friendly:
        query = query.filter_by(visually_impaired_friendly=True)

    sort_by = request.args.get('sort_by', '')
    if sort_by == 'wheelchair':
        query = query.order_by(Trek.wheelchair_accessible.desc(), Trek.created_at.desc())
    elif sort_by == 'vi_friendly':
        query = query.order_by(Trek.visually_impaired_friendly.desc(), Trek.created_at.desc())
    elif sort_by == 'female_guide':
        query = query.order_by(Trek.guide_gender_req.desc(), Trek.created_at.desc())
    elif sort_by == 'price_asc':
        query = query.order_by(Trek.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Trek.price.desc())
    elif sort_by == 'duration_asc':
        query = query.order_by(Trek.duration_days.asc())
    else:
        query = query.order_by(Trek.created_at.desc())
    treks = query.paginate(page=page, per_page=9)
    return render_template('user/browse_treks.html',
                           treks=treks, q=q,
                           difficulty=difficulty,
                           duration=duration,
                           language=language,
                           kid_friendly=kid_friendly,
                           wheelchair=wheelchair,
                           vi_friendly=vi_friendly,
                           sort_by=sort_by,
                           status=status)


@user_bp.route('/treks/<int:trek_id>', endpoint='view_trek')
@trekker_required
def View_Trek(trek_id):
    TrekId = trek_id
    TrekObj = Trek.query.get_or_404(TrekId)
    AlreadyBooked = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=TrekId,
        status='Booked'
    ).first()
    CompletedBooking = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=TrekId,
        status='Completed'
    ).first()
    AllGuides = Staff.query.filter_by(status='approved', blacklisted=False).all()
    OnWaitlist = Waitlist.query.filter_by(user_id=current_user.id, trek_id=TrekId).first()

    BookingsBooked = Booking.query.filter_by(trek_id=TrekId, status='Booked').all()
    GenderDistribution = {'Male': 0, 'Female': 0, 'Other': 0}
    for BookingObj in BookingsBooked:
        if BookingObj.trekker and BookingObj.trekker.gender in GenderDistribution:
            GenderDistribution[BookingObj.trekker.gender] += BookingObj.num_people

    TrekAvg, TrekCount = Rating.Avg_For_Trek(TrekId)
    MyTrekRating = Rating.query.filter_by(user_id=current_user.id, trek_id=TrekId).first()
    GuideAvg, GuideCount = (None, 0)
    MyGuideRating = None
    if TrekObj.staff_id:
        GuideAvg, GuideCount = Rating.Avg_For_Staff(TrekObj.staff_id)
        MyGuideRating = Rating.query.filter_by(user_id=current_user.id, staff_id=TrekObj.staff_id).first()
    TrekReviews = Rating.query.filter_by(trek_id=TrekId).order_by(Rating.created_at.desc()).limit(10).all()

    return render_template('user/view_trek.html',
                           trek=TrekObj,
                           already_booked=AlreadyBooked,
                           completed_booking=CompletedBooking,
                           today=date.today(),
                           all_guides=AllGuides,
                           on_waitlist=OnWaitlist,
                           bookings_booked=BookingsBooked,
                           gender_distribution=GenderDistribution,
                           trek_avg=TrekAvg, trek_count=TrekCount,
                           guide_avg=GuideAvg, guide_count=GuideCount,
                           my_trek_rating=MyTrekRating,
                           my_guide_rating=MyGuideRating,
                           trek_reviews=TrekReviews)


@user_bp.route('/treks/<int:trek_id>/book', methods=['POST'])
@trekker_required
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if trek.status not in ('Open',):
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user.view_trek', trek_id=trek_id))

    if trek.start_date is None or trek.start_date <= date.today():
        flash('You can only book treks that start in the future (tomorrow or later).', 'danger')
        return redirect(url_for('user.view_trek', trek_id=trek_id))

    try:
        num_people = int(request.form.get('num_people', 1))
        if num_people < 1:
            num_people = 1
    except ValueError:
        num_people = 1

    # Parse group members details
    group_members = []
    if num_people > 1:
        for i in range(2, num_people + 1):
            m_name = request.form.get(f'member_name_{i}', '').strip()
            m_age_str = request.form.get(f'member_age_{i}', '')
            m_age = int(m_age_str) if m_age_str.isdigit() else None
            m_gender = request.form.get(f'member_gender_{i}', 'Male')
            m_emergency_name = request.form.get(f'member_emergency_name_{i}', '').strip()
            m_emergency_phone = request.form.get(f'member_emergency_phone_{i}', '').strip()
            m_medical = request.form.get(f'member_medical_{i}', '').strip()
            m_disabilities = request.form.get(f'member_disabilities_{i}', '').strip()
            if m_name:
                group_members.append(GroupMember(
                    name=m_name,
                    age=m_age,
                    gender=m_gender,
                    emergency_contact_name=m_emergency_name,
                    emergency_contact_phone=m_emergency_phone,
                    medical_conditions=m_medical,
                    disabilities=m_disabilities
                ))

    existing = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek_id, status='Booked'
    ).first()
    if existing:
        flash('You have already booked this trek.', 'warning')
        return redirect(url_for('user.view_trek', trek_id=trek_id))

    # Waitlist check: if available slots are fewer than the requested number of people
    if trek.available_slots < num_people:
        # Check if already on the waitlist
        existing_wait = Waitlist.query.filter_by(user_id=current_user.id, trek_id=trek_id).first()
        if existing_wait:
            flash('You are already on the waitlist for this trek.', 'warning')
        else:
            waitlist_entry = Waitlist(user_id=current_user.id, trek_id=trek_id, num_people=num_people)
            db.session.add(waitlist_entry)
            db.session.flush() # get waitlist_entry.id
            for m in group_members:
                m.waitlist_id = waitlist_entry.id
                db.session.add(m)
            db.session.commit()
            flash(f'Trek "{trek.name}" is full for {num_people} people. You have been placed on the waitlist.', 'info')
        return redirect(url_for('user.booking_history'))

    female_guide_requested = request.form.get('request_female_guide') == 'on'
    if current_user.gender != 'Female':
        female_guide_requested = False
    sign_language_guide_requested = request.form.get('request_sign_language_guide') == 'on'

    requested_staff_id_str = request.form.get('requested_staff_id')
    requested_staff_id = int(requested_staff_id_str) if requested_staff_id_str and requested_staff_id_str.isdigit() else None

    if requested_staff_id:
        requested_guide = Staff.query.get(requested_staff_id)
        if requested_guide and trek.guide_gender_req != 'Any' and requested_guide.gender != trek.guide_gender_req:
            flash(f"Cannot request {requested_guide.name} ({requested_guide.gender}) because this trek requires a {trek.guide_gender_req} guide.", 'danger')
            return redirect(url_for('user.view_trek', trek_id=trek_id))

    booking = Booking(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked',
        payment_status='Paid',
        female_guide_requested=female_guide_requested,
        sign_language_guide_requested=sign_language_guide_requested,
        requested_staff_id=requested_staff_id,
        num_people=num_people
    )
    trek.available_slots -= num_people
    db.session.add(booking)
    db.session.flush() # get booking.id
    for m in group_members:
        m.booking_id = booking.id
        db.session.add(m)
    db.session.commit()
    flash(f'Successfully booked "{trek.name}"! Enjoy your trek!', 'success')
    return redirect(url_for('user.booking_history'))


@user_bp.route('/bookings')
@trekker_required
def booking_history():
    bookings = (Booking.query
                .filter_by(user_id=current_user.id)
                .order_by(Booking.booking_date.desc()).all())
    waitlists = (Waitlist.query
                 .filter_by(user_id=current_user.id)
                 .order_by(Waitlist.created_at.desc()).all())
    return render_template('user/booking_history.html', bookings=bookings, waitlists=waitlists)


@user_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@trekker_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        abort(403)
    if booking.status != 'Booked':
        flash('Only active bookings can be cancelled.', 'warning')
        return redirect(url_for('user.booking_history'))

    booking.status = 'Cancelled'
    booking.payment_status = 'Refunded'
    booking.trek.available_slots += booking.num_people
    db.session.commit()
    Waitlist.promote(booking.trek_id)
    flash('Booking cancelled and refund initiated.', 'success')
    return redirect(url_for('user.booking_history'))


@user_bp.route('/profile/edit', methods=['GET', 'POST'])
@trekker_required
def edit_profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        emergency_contact_name = request.form.get('emergency_contact_name', '').strip()
        emergency_contact_phone = request.form.get('emergency_contact_phone', '').strip()
        medical_conditions = request.form.get('medical_conditions', '').strip()
        allergies = request.form.get('allergies', '').strip()

        if not name or not email:
            flash('Name and email are required.', 'danger')
            return render_template('user/edit_profile.html')

        existing = User.query.filter_by(email=email).first()
        if existing and existing.id != current_user.id:
            flash('Email already in use.', 'danger')
            return render_template('user/edit_profile.html')

        current_user.name = name
        current_user.email = email
        current_user.phone = phone
        current_user.age = int(age) if age.isdigit() else current_user.age
        current_user.gender = gender
        current_user.emergency_contact_name = emergency_contact_name
        current_user.emergency_contact_phone = emergency_contact_phone
        current_user.medical_conditions = medical_conditions
        current_user.allergies = allergies
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user.dashboard'))

    return render_template('user/edit_profile.html')


@user_bp.route('/profile/change-password', methods=['GET', 'POST'])
@trekker_required
def change_password():
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')
        confirm_pw = request.form.get('confirm_password', '')

        if not current_user.check_password(current_pw):
            flash('Current password is incorrect.', 'danger')
            return render_template('user/change_password.html')
        if len(new_pw) < 6:
            flash('New password must be at least 6 characters.', 'danger')
            return render_template('user/change_password.html')
        if new_pw != confirm_pw:
            flash('Passwords do not match.', 'danger')
            return render_template('user/change_password.html')

        current_user.set_password(new_pw)
        db.session.commit()
        flash('Password changed successfully!', 'success')
        return redirect(url_for('user.dashboard'))

    return render_template('user/change_password.html')


@user_bp.route('/guides', endpoint='view_guides')
@trekker_required
def View_Guides():
    AllGuides = Staff.query.filter_by(status='approved', blacklisted=False).all()
    GuideRatings = {}
    UserCompletedGuides = set()
    UserRatingsMap = {}
    UserReviewsMap = {}
    
    UserRatings = Rating.query.filter_by(user_id=current_user.id).filter(Rating.staff_id.isnot(None)).all()
    UserRatingsMap = {R.staff_id: R.stars for R in UserRatings}
    UserReviewsMap = {R.staff_id: R.review for R in UserRatings}

    for Guide in AllGuides:
        Avg, Count = Rating.Avg_For_Staff(Guide.id)
        GuideRatings[Guide.id] = {'avg': Avg, 'count': Count}
        
        LedTreks = Trek.query.filter_by(staff_id=Guide.id).all()
        if LedTreks:
            LedIds = [T.id for T in LedTreks]
            Completed = Booking.query.filter(
                Booking.user_id == current_user.id,
                Booking.trek_id.in_(LedIds),
                Booking.status == 'Completed'
            ).first()
            if Completed:
                UserCompletedGuides.add(Guide.id)
                
    return render_template('user/guides.html', 
                           all_guides=AllGuides, 
                           guide_ratings=GuideRatings,
                           user_completed_guides=UserCompletedGuides,
                           user_ratings_map=UserRatingsMap,
                           user_reviews_map=UserReviewsMap)


@user_bp.route('/treks/<int:trek_id>/group-info')
@trekker_required
def group_trek_info(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    user_booking = Booking.query.filter_by(user_id=current_user.id, trek_id=trek_id, status='Booked').first()
    if not user_booking:
        flash('You must have an active booking to access the group coordination page.', 'danger')
        return redirect(url_for('user.booking_history'))

    bookings = Booking.query.filter_by(trek_id=trek_id, status='Booked').all()
    
    # Calculate gender distribution
    gender_distribution = {'Male': 0, 'Female': 0, 'Other': 0}
    for b in bookings:
        if b.trekker and b.trekker.gender in gender_distribution:
            gender_distribution[b.trekker.gender] += b.num_people

    return render_template('user/group_info.html', trek=trek, bookings=bookings, gender_distribution=gender_distribution)


@user_bp.route('/treks/<int:trek_id>/rate', methods=['POST'], endpoint='rate_trek')
@trekker_required
def Rate_Trek(trek_id):
    TrekId = trek_id
    TrekObj = Trek.query.get_or_404(TrekId)
    Completed = Booking.query.filter_by(
        user_id=current_user.id, trek_id=TrekId, status='Completed'
    ).first()
    if not Completed:
        flash('You can only rate treks you have completed.', 'danger')
        return redirect(url_for('user.view_trek', trek_id=TrekId))

    try:
        Stars = int(request.form.get('stars', 0))
        if not 1 <= Stars <= 5:
            raise ValueError
    except (ValueError, TypeError):
        flash('Please select a star rating between 1 and 5.', 'danger')
        return redirect(url_for('user.view_trek', trek_id=TrekId))

    Review = request.form.get('review', '').strip()
    Existing = Rating.query.filter_by(user_id=current_user.id, trek_id=TrekId).first()
    if Existing:
        Existing.stars = Stars
        Existing.review = Review
        flash('Your trek rating has been updated!', 'success')
    else:
        RatingObj = Rating(user_id=current_user.id, trek_id=TrekId, stars=Stars, review=Review)
        db.session.add(RatingObj)
        flash('Thanks for rating this trek!', 'success')
    db.session.commit()
    return redirect(url_for('user.view_trek', trek_id=TrekId))


@user_bp.route('/guides/<int:staff_id>/rate', methods=['POST'], endpoint='rate_guide')
@trekker_required
def Rate_Guide(staff_id):
    StaffId = staff_id
    GuideObj = Staff.query.get_or_404(StaffId)
    LedTrek = Trek.query.filter_by(staff_id=StaffId).all()
    LedTrekIds = [T.id for T in LedTrek]
    Completed = Booking.query.filter(
        Booking.user_id == current_user.id,
        Booking.trek_id.in_(LedTrekIds),
        Booking.status == 'Completed'
    ).first() if LedTrekIds else None
    if not Completed:
        flash('You can only rate guides you have trekked with.', 'danger')
        return redirect(url_for('user.view_guides'))

    try:
        Stars = int(request.form.get('stars', 0))
        if not 1 <= Stars <= 5:
            raise ValueError
    except (ValueError, TypeError):
        flash('Please select a star rating between 1 and 5.', 'danger')
        return redirect(url_for('user.view_guides'))

    Review = request.form.get('review', '').strip()
    Existing = Rating.query.filter_by(user_id=current_user.id, staff_id=StaffId).first()
    if Existing:
        Existing.stars = Stars
        Existing.review = Review
        flash(f'Your rating for {GuideObj.name} has been updated!', 'success')
    else:
        RatingObj = Rating(user_id=current_user.id, staff_id=StaffId, stars=Stars, review=Review)
        db.session.add(RatingObj)
        flash(f'Thanks for rating {GuideObj.name}!', 'success')
    db.session.commit()
    return redirect(url_for('user.view_guides'))
