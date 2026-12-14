# Trekking Management App

A role-based **Trekking Management Web Application** built with **Flask**, **Flask-SQLAlchemy**, and **Flask-Login**. It supports **Trekkers**, **Guides/Staff**, and **Administrators** with trek discovery, group bookings, automatic waitlisting, accessibility & guide preferences, staff assignment workflows, ratings, and CSV reporting.

---

## Features

### Trekker Portal
- **Browse & Filter Treks:** Search by trek name or location; filter by difficulty (`Easy`, `Moderate`, `Hard`), max duration, guide language, and accessibility options (kid-friendly, wheelchair-accessible, visually-impaired-friendly); sort by price, duration, or accessibility.
- **Trek Details & Packing Lists:** View itinerary, meeting point, dates, guide details, ratings, and dynamic packing lists tailored to the trek's `weather_type` (`Warm`, `Cold`, `Rainy`).
- **Solo & Group Bookings:** Book for one or more participants with per-member details (age, gender, emergency contact, medical conditions, disabilities).
- **Guide Preferences:** Request a female guide, a sign-language-capable guide, or a specific approved guide (validated against trek requirements).
- **Automatic Waitlist & Promotion:** Automatically adds bookings to a FIFO waitlist when available slots are insufficient and promotes waitlisted entries when slots free up upon cancellation.
- **Bookings, Group Info & Reviews:** View booking history, cancel bookings, inspect group info for booked treks, edit profile/medical info, change password, and rate/review completed treks and guides.

### Staff / Guide Portal
- **Guide Onboarding:** Register as staff with experience, spoken languages, and sign-language proficiency (requires admin approval before access).
- **Assignment Management:** Accept or decline newly assigned treks, or opt out of accepted assignments.
- **Trek Operations:** Update available slots and trek status (`Open`, `Closed`, `Completed`) and view enrolled trekkers along with booking/group details.

### Admin Portal
- **Dashboard Analytics:** Overview of total trekkers, staff, treks, bookings, pending staff approvals, and counts by trek status and difficulty.
- **Trek Management:** Create, edit, and delete treks with cover image uploads (`png`, `jpg`, `jpeg`, `gif`, `webp`), guide assignment, accessibility flags, itinerary, and dates.
- **Staff & Trekker Moderation:** Approve, reject, blacklist, or delete staff accounts; blacklist or delete trekker accounts.
- **Bookings & CSV Exports:** Inspect all bookings and export `bookings_export.csv` and `treks_export.csv`.

---

## Tech Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug (`pbkdf2:sha256` password hashing)
- **Database:** SQLite (`instance/trekking.db` by default, configurable via `DATABASE_URL`)
- **Frontend:** Jinja2 HTML templates, CSS (`static/css/style.css`)

---

## Project Structure

```text
TrekkingManagementApp/
├── app.py                  # Flask application factory, error handlers, default admin seeding
├── config.py               # Configuration (SECRET_KEY, SQLALCHEMY_DATABASE_URI, uploads)
├── extensions.py           # SQLAlchemy and LoginManager instances
├── models.py               # User, Staff, Trek, Booking, Waitlist, GroupMember, Rating models
├── requirements.txt        # Python dependencies
├── credentials.txt         # Mock seed account credentials for testing
├── routes/
│   ├── __init__.py
│   ├── auth.py             # Login, logout, trekker & staff registration
│   ├── user.py             # Trekker dashboard, browsing, booking, profile, ratings
│   ├── staff.py            # Guide dashboard, assignment responses, trek updates
│   └── admin.py            # Admin dashboard, CRUD, approvals, CSV exports
├── static/
│   ├── css/style.css
│   └── uploads/            # Uploaded trek images
├── templates/
│   ├── base.html
│   ├── 403.html / 404.html / 500.html
│   ├── auth/               # Login and registration templates
│   ├── user/               # Trekker templates
│   ├── staff/              # Staff/Guide templates
│   └── admin/              # Admin templates
└── instance/
    └── trekking.db         # Pre-seeded SQLite database
```

---

## Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/Shadycat-19/Trekking-Management-App.git
   cd Trekking-Management-App
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```
   The server starts in debug mode at `http://127.0.0.1:5002`.

### Environment Variables (Optional)
- `SECRET_KEY`: Flask session secret key (defaults to a development fallback in `config.py`).
- `DATABASE_URL`: SQLAlchemy database URI (defaults to `sqlite:///instance/trekking.db`).

---

## Demo Accounts

The app seeds a default admin account (`admin` / `admin123`) on startup if missing, and `credentials.txt` lists all mock test accounts for Admin, Trekker, and Staff/Guide roles.
