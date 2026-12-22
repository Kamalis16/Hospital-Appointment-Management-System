import os
import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-demo-key-before-deployment")
DATABASE = os.path.join(os.path.dirname(__file__), "hospital.db")


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT NOT NULL,
            experience INTEGER NOT NULL DEFAULT 1,
            available_days TEXT NOT NULL DEFAULT 'Monday-Friday',
            available_time TEXT NOT NULL DEFAULT '09:00 AM - 05:00 PM'
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            reason TEXT,
            status TEXT NOT NULL DEFAULT 'Booked',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            FOREIGN KEY(doctor_id) REFERENCES doctors(id)
        );

        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        """)

        doctor_count = db.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
        if doctor_count == 0:
            doctors = [
                ("Dr. Ananya Ravi", "General Physician", 8, "Monday-Saturday", "09:00 AM - 01:00 PM"),
                ("Dr. Karthik Kumar", "Cardiology", 12, "Monday-Friday", "10:00 AM - 02:00 PM"),
                ("Dr. Meera S", "Dermatology", 7, "Monday-Saturday", "02:00 PM - 05:00 PM"),
                ("Dr. Arun Prakash", "Orthopedics", 10, "Monday-Friday", "09:00 AM - 12:00 PM"),
                ("Dr. Nivetha R", "Pediatrics", 6, "Tuesday-Saturday", "11:00 AM - 03:00 PM"),
            ]
            db.executemany(
                """INSERT INTO doctors
                (name, specialization, experience, available_days, available_time)
                VALUES (?, ?, ?, ?, ?)""", doctors
            )

        admin_count = db.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if admin_count == 0:
            db.execute(
                "INSERT INTO admins (username, password) VALUES (?, ?)",
                ("admin", generate_password_hash("Admin@123"))
            )


def patient_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "patient_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in as admin.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def home():
    with get_db() as db:
        doctors = db.execute("SELECT * FROM doctors ORDER BY name LIMIT 3").fetchall()
    return render_template("index.html", doctors=doctors)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not all([name, email, phone, password]):
            flash("Please fill in all fields.", "danger")
            return render_template("register.html")
        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return render_template("register.html")

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO patients (name, email, password, phone) VALUES (?, ?, ?, ?)",
                    (name, email, generate_password_hash(password), phone)
                )
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email address is already registered.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            patient = db.execute("SELECT * FROM patients WHERE email = ?", (email,)).fetchone()

        if patient and check_password_hash(patient["password"], password):
            session.clear()
            session["patient_id"] = patient["id"]
            session["patient_name"] = patient["name"]
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/doctors")
def doctors():
    with get_db() as db:
        doctor_list = db.execute("SELECT * FROM doctors ORDER BY specialization, name").fetchall()
    return render_template("doctors.html", doctors=doctor_list)


@app.route("/dashboard")
@patient_required
def dashboard():
    with get_db() as db:
        appointments = db.execute("""
            SELECT a.*, d.name AS doctor_name, d.specialization
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            WHERE a.patient_id = ?
            ORDER BY a.appointment_date DESC, a.appointment_time DESC
        """, (session["patient_id"],)).fetchall()
    return render_template("dashboard.html", appointments=appointments)


@app.route("/book/<int:doctor_id>", methods=["GET", "POST"])
@patient_required
def book_appointment(doctor_id):
    with get_db() as db:
        doctor = db.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if doctor is None:
        flash("Doctor not found.", "danger")
        return redirect(url_for("doctors"))

    if request.method == "POST":
        appointment_date = request.form.get("appointment_date", "")
        appointment_time = request.form.get("appointment_time", "")
        reason = request.form.get("reason", "").strip()

        try:
            chosen_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()
        except ValueError:
            chosen_date = None

        if not chosen_date or chosen_date < date.today():
            flash("Please choose today or a future date.", "danger")
            return render_template("book.html", doctor=doctor, min_date=date.today().isoformat())

        if not appointment_time:
            flash("Please select an appointment time.", "danger")
            return render_template("book.html", doctor=doctor, min_date=date.today().isoformat())

        with get_db() as db:
            conflict = db.execute("""
                SELECT id FROM appointments
                WHERE doctor_id = ? AND appointment_date = ?
                AND appointment_time = ? AND status = 'Booked'
            """, (doctor_id, appointment_date, appointment_time)).fetchone()

            if conflict:
                flash("That time slot is already booked. Please choose another.", "danger")
            else:
                db.execute("""
                    INSERT INTO appointments
                    (patient_id, doctor_id, appointment_date, appointment_time, reason)
                    VALUES (?, ?, ?, ?, ?)
                """, (session["patient_id"], doctor_id, appointment_date, appointment_time, reason))
                flash("Your appointment has been booked successfully.", "success")
                return redirect(url_for("dashboard"))

    return render_template("book.html", doctor=doctor, min_date=date.today().isoformat())


@app.route("/cancel/<int:appointment_id>", methods=["POST"])
@patient_required
def cancel_appointment(appointment_id):
    with get_db() as db:
        result = db.execute("""
            UPDATE appointments SET status = 'Cancelled'
            WHERE id = ? AND patient_id = ? AND status = 'Booked'
        """, (appointment_id, session["patient_id"]))
    if result.rowcount:
        flash("Appointment cancelled.", "success")
    else:
        flash("Appointment could not be cancelled.", "warning")
    return redirect(url_for("dashboard"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            admin = db.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        if admin and check_password_hash(admin["password"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin username or password.", "danger")
    return render_template("admin_login.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as db:
        stats = {
            "patients": db.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
            "doctors": db.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
            "appointments": db.execute("SELECT COUNT(*) FROM appointments").fetchone()[0],
            "booked": db.execute("SELECT COUNT(*) FROM appointments WHERE status = 'Booked'").fetchone()[0],
        }
        appointments = db.execute("""
            SELECT a.*, p.name AS patient_name, d.name AS doctor_name, d.specialization
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            ORDER BY a.appointment_date DESC, a.appointment_time DESC
        """).fetchall()
        doctors = db.execute("SELECT * FROM doctors ORDER BY name").fetchall()
    return render_template("admin_dashboard.html", stats=stats, appointments=appointments, doctors=doctors)


@app.route("/admin/appointment/<int:appointment_id>/status", methods=["POST"])
@admin_required
def update_appointment_status(appointment_id):
    status = request.form.get("status")
    if status not in ("Booked", "Completed", "Cancelled"):
        flash("Invalid appointment status.", "danger")
    else:
        with get_db() as db:
            db.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))
        flash("Appointment status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/doctors/add", methods=["POST"])
@admin_required
def add_doctor():
    name = request.form.get("name", "").strip()
    specialization = request.form.get("specialization", "").strip()
    experience = request.form.get("experience", "1")
    if not name or not specialization or not experience.isdigit() or int(experience) < 0:
        flash("Enter valid doctor details.", "danger")
    else:
        with get_db() as db:
            db.execute("""
                INSERT INTO doctors (name, specialization, experience)
                VALUES (?, ?, ?)
            """, (name, specialization, int(experience)))
        flash("Doctor added successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/doctors/<int:doctor_id>/delete", methods=["POST"])
@admin_required
def delete_doctor(doctor_id):
    with get_db() as db:
        used = db.execute("SELECT COUNT(*) FROM appointments WHERE doctor_id = ?", (doctor_id,)).fetchone()[0]
        if used:
            flash("This doctor has appointment records and cannot be deleted.", "warning")
        else:
            db.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
            flash("Doctor deleted.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
