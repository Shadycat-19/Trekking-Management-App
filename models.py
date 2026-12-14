from datetime import datetime
from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

_HASH_METHOD = 'pbkdf2:sha256'


class User(UserMixin, db.Model):
    """Trekker / Admin user model."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(10), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')  
    blacklisted = db.Column(db.Boolean, default=False)
    emergency_contact_name = db.Column(db.String(100), nullable=True)
    emergency_contact_phone = db.Column(db.String(20), nullable=True)
    medical_conditions = db.Column(db.Text, nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship('Booking', backref='trekker', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method=_HASH_METHOD)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return f"user-{self.id}"

    def __repr__(self):
        return f'<User {self.username}>'


class Staff(UserMixin, db.Model):
    """Trek Staff model."""
    __tablename__ = 'staff'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(10), nullable=True)
    experience = db.Column(db.String(200), nullable=True)
    address = db.Column(db.String(300), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    status = db.Column(db.String(20), default='pending')   
    blacklisted = db.Column(db.Boolean, default=False)
    languages = db.Column(db.String(200), nullable=False, default='English')
    knows_sign_language = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    treks = db.relationship('Trek', backref='assigned_staff', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method=_HASH_METHOD)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return f"staff-{self.id}"

    @property
    def approved(self):
        return self.status == 'approved'

    def __repr__(self):
        return f'<Staff {self.username}>'


class Trek(db.Model):
    """Trek model."""
    __tablename__ = 'treks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(20), nullable=False)   
    duration_days = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False, default=0)
    total_slots = db.Column(db.Integer, nullable=False, default=0)
    price = db.Column(db.Float, nullable=False, default=0.0)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Pending')  
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    image_filename = db.Column(db.String(200), nullable=True)
    guide_gender_req = db.Column(db.String(10), nullable=False, default='Any')  # 'Any', 'Female', 'Male'
    weather_type = db.Column(db.String(50), nullable=False, default='Warm')     # 'Warm', 'Cold', 'Rainy'
    itinerary = db.Column(db.Text, nullable=True)
    meeting_point = db.Column(db.String(200), nullable=True)
    staff_assignment_status = db.Column(db.String(20), nullable=False, default='Accepted') # 'Pending', 'Accepted'
    is_kid_friendly = db.Column(db.Boolean, nullable=False, default=False)
    wheelchair_accessible = db.Column(db.Boolean, nullable=False, default=False)
    visually_impaired_friendly = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bookings = db.relationship('Booking', backref='trek', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Trek {self.name}>'

    @property
    def packing_list(self):
        common_items = ["Sturdy hiking backpack", "Reusable water bottle", "Personal medical kit & toiletries", "Headlamp or flashlight with extra batteries", "Eco-friendly trash bag"]
        weather_items = {
            'Warm': ["Lightweight quick-dry shirts", "Hiking shorts or lightweight trousers", "Sun protection cap & sunglasses", "High-SPF sunscreen & lip balm", "Hydration pack / ORS packets"],
            'Cold': ["Thermal base layers (top & bottom)", "Fleece mid-layers", "Heavy down feather jacket (insulated)", "Woolen socks & insulated hiking gloves", "Warm beanie/balaclava", "Thermos flask"],
            'Rainy': ["Waterproof poncho or rain jacket", "Waterproof backpack rain cover", "Quick-dry synthetic clothing", "Waterproof trekking boots with high traction", "Dry bags/plastic zip-locks for electronics"]
        }
        return common_items + weather_items.get(self.weather_type, [])


class Booking(db.Model):
    """Booking model."""
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='Booked')  
    payment_status = db.Column(db.String(20), nullable=False, default='Paid')  
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=False)
    female_guide_requested = db.Column(db.Boolean, nullable=False, default=False)
    sign_language_guide_requested = db.Column(db.Boolean, nullable=False, default=False)
    requested_staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    num_people = db.Column(db.Integer, nullable=False, default=1)

    requested_staff = db.relationship('Staff', foreign_keys=[requested_staff_id])
    group_members = db.relationship('GroupMember', backref='booking', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Booking {self.id} - User {self.user_id} - Trek {self.trek_id}>'


class Waitlist(db.Model):
    """Waitlist model."""
    __tablename__ = 'waitlists'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=False)
    num_people = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='waitlist_entries')
    trek = db.relationship('Trek', backref='waitlist_entries')
    group_members = db.relationship('GroupMember', backref='waitlist', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Waitlist {self.id} - User {self.user_id} - Trek {self.trek_id}>'

    @classmethod
    def promote(cls, trek_id):
        from models import Trek, Booking, GroupMember
        trek = Trek.query.get(trek_id)
        if not trek:
            return
        
        entries = cls.query.filter_by(trek_id=trek_id).order_by(cls.created_at.asc()).all()
        for entry in entries:
            if trek.available_slots >= entry.num_people:
                booking = Booking(
                    user_id=entry.user_id,
                    trek_id=trek_id,
                    status='Booked',
                    payment_status='Paid',
                    num_people=entry.num_people
                )
                trek.available_slots -= entry.num_people
                db.session.add(booking)
                db.session.flush() # get booking.id

                # Update group members waitlist reference to booking reference
                GroupMember.query.filter_by(waitlist_id=entry.id).update({
                    GroupMember.booking_id: booking.id,
                    GroupMember.waitlist_id: None
                })

                db.session.delete(entry)
                db.session.commit()


class GroupMember(db.Model):
    __tablename__ = 'group_members'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=True)
    waitlist_id = db.Column(db.Integer, db.ForeignKey('waitlists.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    emergency_contact_name = db.Column(db.String(100), nullable=True)
    emergency_contact_phone = db.Column(db.String(20), nullable=True)
    medical_conditions = db.Column(db.Text, nullable=True)
    disabilities = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<GroupMember {self.id} - Name {self.name} - Booking {self.booking_id}>'


class Rating(db.Model):
    __tablename__ = 'ratings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    stars = db.Column(db.Integer, nullable=False)
    review = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'trek_id', name='uq_user_trek_rating'),
        db.UniqueConstraint('user_id', 'staff_id', name='uq_user_staff_rating'),
    )

    user = db.relationship('User', backref='ratings')
    trek = db.relationship('Trek', backref='ratings', foreign_keys=[trek_id])
    staff = db.relationship('Staff', backref='ratings', foreign_keys=[staff_id])

    @staticmethod
    def Avg_For_Trek(TrekId):
        from sqlalchemy import func
        Result = db.session.query(
            func.avg(Rating.stars), func.count(Rating.id)
        ).filter(Rating.trek_id == TrekId, Rating.stars.isnot(None)).first()
        Avg, Count = Result
        return (round(float(Avg), 1) if Avg else None, Count or 0)

    @staticmethod
    def Avg_For_Staff(StaffId):
        from sqlalchemy import func
        Result = db.session.query(
            func.avg(Rating.stars), func.count(Rating.id)
        ).filter(Rating.staff_id == StaffId, Rating.stars.isnot(None)).first()
        Avg, Count = Result
        return (round(float(Avg), 1) if Avg else None, Count or 0)

    def __repr__(self):
        return f'<Rating {self.id} - Stars {self.stars}>'
