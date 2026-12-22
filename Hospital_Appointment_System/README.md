# Hospital Appointment Management System

A beginner-friendly Python Flask web application for managing patient registration, doctor listings and hospital appointments. This is an academic demonstration project and is not intended for real patient data or clinical use.

## Features

### Patient
- Patient registration and login
- Password hashing
- View doctor directory and specializations
- Book appointments by date and time
- Prevent double-booking of the same doctor's time slot
- View appointment history
- Cancel an active booking

### Admin
- Separate admin login
- Dashboard statistics
- View all appointments
- Update appointment status
- Add and delete doctors (a doctor with appointment history cannot be deleted)

## Technologies
- Python
- Flask
- HTML
- CSS
- SQLite
- Werkzeug password hashing

## Requirements
- Python 3.9 or later
- VS Code (recommended)

## Run on Windows

1. Extract `Hospital_Appointment_System.zip`.
2. Open the extracted `Hospital_Appointment_System` folder in VS Code.
3. Open Terminal -> New Terminal.
4. (Optional but recommended) Create a virtual environment:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the application:

   ```bash
   python app.py
   ```

7. Open this address in your browser:

   `http://127.0.0.1:5000/`

The SQLite database file `hospital.db` is created automatically the first time the application starts.

## Admin demo login

- URL: `http://127.0.0.1:5000/admin/login`
- Username: `admin`
- Password: `Admin@123`

Change the demo password and secret key before any deployment. These credentials are only for local project demonstration.

## Suggested testing

1. Register a patient using a new email address.
2. Log in with that email and password.
3. Open Doctors and choose a doctor.
4. Book a future date and time.
5. Open My Appointments and confirm the booking appears.
6. Try booking the same doctor, date and time again; the application should reject the duplicate slot.
7. Cancel the appointment.
8. Log out and sign in as the demo admin.
9. Review the admin dashboard, update appointment status and add a doctor.

## Project structure

```text
Hospital_Appointment_System/
├── app.py
├── hospital.db             # created automatically on first run
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── doctors.html
│   ├── book.html
│   ├── dashboard.html
│   ├── admin_login.html
│   └── admin_dashboard.html
└── static/
    └── style.css
```

## Important notes
- This is a learning/demo application. Do not enter real patient or medical information.
- For production use, add CSRF protection, secure environment-based secrets, HTTPS, stronger validation, access controls, audit logging, backups and a privacy/security review.
- Doctor availability is a demonstration schedule. The app checks duplicate doctor/date/time bookings, but it does not yet enforce each doctor's weekday or working-hour schedule.
