"""
CareChart - patient care system for doctors and nurses.
CSC335 Database Systems final project
Tyler Jackson and Tony Branham-Wiggins

Built from the Flask + MySQL sample.
All queries use %s placeholders to prevent SQL injection.
"""

import os
from datetime import datetime
from functools import wraps

import mysql.connector
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
# Secret key for the login session
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Database connection settings
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "carechart_user"),
    "password": os.environ.get("DB_PASSWORD", "change_me"),
    "database": os.environ.get("DB_NAME", "carechart"),
}


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def query_all(sql, params=()):
    """Run a SELECT and return all matching rows."""
    if not sql:
        return []
    conn = get_connection()
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        conn.close()


def query_one(sql, params=()):
    """Run a SELECT and return the first row, or None."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run an INSERT, UPDATE, or DELETE and save the change."""
    if not sql:
        flash("This feature isn't available yet.", "warning")
        return None
    conn = get_connection()
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        conn.close()


@app.errorhandler(mysql.connector.Error)
def database_error(err):
    """Show database errors on an error page instead of crashing."""
    return render_template("error.html", message=str(err)), 500


# ---------------------------------------------------------------------------
# Form helpers
# ---------------------------------------------------------------------------

def form_int(name):
    """Read a whole number from the form."""
    value = request.form.get(name, "").strip()
    return int(value) if value else None


def form_float(name):
    """Read a decimal number from the form."""
    value = request.form.get(name, "").strip()
    return float(value) if value else None


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def login_required(role=None):
    """Require login, optionally for one role (Doctor or Nurse)."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "staff_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


# Send doctors and nurses to their own dashboard
def home_for_role():
    return url_for("doctor_dashboard") if session.get("role") == "Doctor" else url_for("nurse_dashboard")


@app.route("/")
def index():
    if "staff_id" not in session:
        return redirect(url_for("login"))
    return redirect(home_for_role())


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # Find the staff member by username
        sql = "SELECT staff_id, first_name, last_name, role, password FROM Staff WHERE username = %s"
        staff = query_one(sql, (username,))

        # Check the password and log them in
        if staff and staff["password"] == password:
            session.clear()
            session["staff_id"] = staff["staff_id"]
            session["role"] = staff["role"]
            prefix = "Dr. " if staff["role"] == "Doctor" else "Nurse "
            session["display_name"] = prefix + staff["last_name"]
            return redirect(home_for_role())
        flash("Wrong username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Doctor screens
# ---------------------------------------------------------------------------

@app.route("/doctor")
@login_required("Doctor")
def doctor_dashboard():
    # Doctor's current patients, most urgent first
    sql = """
        SELECT a.admission_id, p.first_name, p.last_name, r.room_number,
               s.level_name, a.admit_date, a.reason
        FROM Admission a
        JOIN Patient p ON a.patient_id = p.patient_id
        LEFT JOIN Room r ON a.room_id = r.room_id
        JOIN Severity s ON a.severity_id = s.severity_id
        WHERE a.doctor_id = %s AND a.discharge_date IS NULL
        ORDER BY s.priority, a.admit_date
    """
    patients = query_all(sql, (session["staff_id"],))
    return render_template("doctor.html", patients=patients)


@app.route("/admission/<int:admission_id>/prescribe", methods=["GET", "POST"])
@login_required("Doctor")
def prescribe(admission_id):
    if request.method == "POST":
        # Save a new prescription (start date is right now)
        sql = """
            INSERT INTO Prescription (admission_id, doctor_id, medication_id,
                                      dose, frequency, start_date)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """
        params = (
            admission_id,
            session["staff_id"],
            form_int("medication_id"),
            form_float("dose"),
            request.form.get("frequency", "").strip(),
        )
        if execute(sql, params) is not None:
            flash("Prescription saved.", "success")
            return redirect(url_for("patient_chart", admission_id=admission_id))

    # Medication list for the dropdown
    meds_sql = "SELECT medication_id, name, dosage_unit FROM Medication ORDER BY name"
    medications = query_all(meds_sql)
    return render_template("prescribe.html", admission_id=admission_id, medications=medications)


@app.route("/admission/<int:admission_id>/discharge", methods=["POST"])
@login_required("Doctor")
def discharge(admission_id):
    # Set the discharge date to now (only for this doctor's patient, if still admitted)
    sql = """
        UPDATE Admission
        SET discharge_date = NOW()
        WHERE admission_id = %s AND doctor_id = %s AND discharge_date IS NULL
    """
    changed = execute(sql, (admission_id, session["staff_id"]))
    if changed:
        flash("Patient discharged.", "success")
    elif changed == 0:
        flash("Couldn't discharge: not your patient, or already discharged.", "error")
    return redirect(url_for("doctor_dashboard"))


@app.route("/reports")
@login_required("Doctor")
def reports():
    # Patients per department and severity
    census_sql = """
        SELECT d.name AS department, s.level_name, COUNT(*) AS patient_count
        FROM Admission a
        JOIN Room r ON a.room_id = r.room_id
        JOIN Department d ON r.department_id = d.department_id
        JOIN Severity s ON a.severity_id = s.severity_id
        WHERE a.discharge_date IS NULL
        GROUP BY d.name, s.level_name, s.priority
        ORDER BY d.name, s.priority
    """

    # Average length of stay per department (discharged patients only)
    stay_sql = """
        SELECT d.name AS department,
               AVG(DATEDIFF(a.discharge_date, a.admit_date)) AS avg_stay_days
        FROM Admission a
        JOIN Room r ON a.room_id = r.room_id
        JOIN Department d ON r.department_id = d.department_id
        WHERE a.discharge_date IS NOT NULL
        GROUP BY d.name
        ORDER BY d.name
    """

    # Patients with no vitals in the last 4 hours
    overdue_sql = """
        SELECT a.admission_id, p.first_name, p.last_name, r.room_number, s.level_name
        FROM Admission a
        JOIN Patient p ON a.patient_id = p.patient_id
        LEFT JOIN Room r ON a.room_id = r.room_id
        JOIN Severity s ON a.severity_id = s.severity_id
        WHERE a.discharge_date IS NULL
          AND a.admission_id NOT IN (SELECT v.admission_id
                                     FROM Vitals v
                                     WHERE v.recorded_at >= NOW() - INTERVAL 4 HOUR)
        ORDER BY s.priority
    """

    return render_template(
        "reports.html",
        census=query_all(census_sql),
        stays=query_all(stay_sql),
        overdue=query_all(overdue_sql),
    )


# ---------------------------------------------------------------------------
# Nurse screens
# ---------------------------------------------------------------------------

@app.route("/nurse")
@login_required("Nurse")
def nurse_dashboard():
    # Nurse's assigned patients, most urgent first
    sql = """
        SELECT a.admission_id, p.first_name, p.last_name, r.room_number,
               s.level_name, p.allergies,
               (SELECT MAX(v.recorded_at)
                FROM Vitals v
                WHERE v.admission_id = a.admission_id) AS last_vitals
        FROM Admission a
        JOIN Patient p ON a.patient_id = p.patient_id
        LEFT JOIN Room r ON a.room_id = r.room_id
        JOIN Severity s ON a.severity_id = s.severity_id
        WHERE a.nurse_id = %s AND a.discharge_date IS NULL
        ORDER BY s.priority, a.admit_date
    """
    patients = query_all(sql, (session["staff_id"],))
    return render_template("nurse.html", patients=patients)


@app.route("/admission/<int:admission_id>/vitals", methods=["POST"])
@login_required("Nurse")
def record_vitals(admission_id):
    # Save a new vitals reading (recorded_at fills in the current time by itself)
    sql = """
        INSERT INTO Vitals (admission_id, nurse_id, temperature, heart_rate,
                            systolic_bp, diastolic_bp, oxygen_level)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        admission_id,
        session["staff_id"],
        form_float("temperature"),
        form_int("heart_rate"),
        form_int("systolic_bp"),
        form_int("diastolic_bp"),
        form_int("oxygen_level"),
    )
    if execute(sql, params) is not None:
        flash("Vitals saved.", "success")
    return redirect(url_for("patient_chart", admission_id=admission_id))


# ---------------------------------------------------------------------------
# Patient chart (shared by doctors and nurses)
# ---------------------------------------------------------------------------

@app.route("/admission/<int:admission_id>")
@login_required()
def patient_chart(admission_id):
    # Patient and admission details
    # Staff is joined twice: once as the doctor (doc), once as the nurse (nur)
    admission_sql = """
        SELECT a.admission_id, p.first_name, p.last_name, p.date_of_birth,
               p.allergies, r.room_number, d.name AS department, s.level_name,
               a.reason, a.admit_date, a.discharge_date,
               CONCAT(doc.first_name, ' ', doc.last_name) AS doctor_name,
               CONCAT(nur.first_name, ' ', nur.last_name) AS nurse_name
        FROM Admission a
        JOIN Patient p ON a.patient_id = p.patient_id
        LEFT JOIN Room r ON a.room_id = r.room_id
        LEFT JOIN Department d ON r.department_id = d.department_id
        JOIN Severity s ON a.severity_id = s.severity_id
        JOIN Staff doc ON a.doctor_id = doc.staff_id
        LEFT JOIN Staff nur ON a.nurse_id = nur.staff_id
        WHERE a.admission_id = %s
    """

    # Vitals history, newest first
    vitals_sql = """
        SELECT v.recorded_at, v.temperature, v.heart_rate, v.systolic_bp,
               v.diastolic_bp, v.oxygen_level,
               CONCAT(n.first_name, ' ', n.last_name) AS nurse_name
        FROM Vitals v
        JOIN Staff n ON v.nurse_id = n.staff_id
        WHERE v.admission_id = %s
        ORDER BY v.recorded_at DESC
    """

    # Prescriptions, active ones first (active = no end date yet)
    rx_sql = """
        SELECT m.name AS medication, rx.dose, m.dosage_unit, rx.frequency,
               rx.start_date, rx.end_date,
               CONCAT(doc.first_name, ' ', doc.last_name) AS doctor_name
        FROM Prescription rx
        JOIN Medication m ON rx.medication_id = m.medication_id
        JOIN Staff doc ON rx.doctor_id = doc.staff_id
        WHERE rx.admission_id = %s
        ORDER BY CASE WHEN rx.end_date IS NULL THEN 0 ELSE 1 END, rx.start_date DESC
    """

    admission = query_one(admission_sql, (admission_id,))
    if admission_sql and admission is None:
        abort(404)

    return render_template(
        "patient.html",
        admission_id=admission_id,
        admission=admission,
        vitals=query_all(vitals_sql, (admission_id,)),
        prescriptions=query_all(rx_sql, (admission_id,)),
    )


# Date formatting helper for the HTML pages
@app.context_processor
def template_helpers():
    def fmt_dt(value, pattern="%m/%d %I:%M %p"):
        return value.strftime(pattern) if isinstance(value, datetime) else (value or "")
    return {"fmt_dt": fmt_dt, "now": datetime.now()}


if __name__ == "__main__":
    # Start the app at http://localhost:3000
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="127.0.0.1", port=3000)
