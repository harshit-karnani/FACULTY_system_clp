import os
from datetime import datetime, time, timedelta
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import db_cursor, format_db_error, next_pk

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "faculty-leave-q11-secret")

VALID_REPORT_TABS = {"q04", "q05", "q06", "q07", "q08"}
VALID_LEAVE_STATUSES = {"PENDING", "APPROVED", "REJECTED"}


@app.template_filter("fmt_time")
def fmt_time_filter(value):
    """Format MySQL TIME (timedelta or time) as HH:MM."""
    if value is None:
        return ""
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = (total_seconds // 3600) % 24
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"
    if isinstance(value, (time, datetime)):
        return value.strftime("%H:%M")
    return str(value)[:5]


def parse_int(value, default=None):
    """Safely parse a string/int value into int, returning default on failure."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def dashboard_url_for_session():
    """Return the default landing dashboard URL for the current user role."""
    if session.get("role") == "ADMIN":
        return url_for("admin_dashboard")
    return url_for("faculty_dashboard")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access that page.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "ADMIN":
            flash("Administrator / HOD access is required for this action.", "danger")
            return redirect(url_for("faculty_dashboard"))
        return view(*args, **kwargs)

    return wrapped


# ---------------------------------------------------------------------------
# 1. Home & Authentication
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    kpis = {
        "total_faculty": 0,
        "approved_leaves": 0,
        "pending_requests": 0,
        "uncovered_classes": 0,
    }
    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT COUNT(*) AS cnt FROM faculty")
            kpis["total_faculty"] = cur.fetchone()["cnt"]

            cur.execute("SELECT COUNT(*) AS cnt FROM leave_request WHERE status = 'APPROVED'")
            kpis["approved_leaves"] = cur.fetchone()["cnt"]

            cur.execute("SELECT COUNT(*) AS cnt FROM leave_request WHERE status = 'PENDING'")
            kpis["pending_requests"] = cur.fetchone()["cnt"]

            cur.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM timetable AS t
                WHERE EXISTS (
                    SELECT 1
                    FROM leave_request AS lr
                    WHERE lr.faculty_id = t.faculty_id
                      AND lr.status = 'APPROVED'
                      AND t.class_date BETWEEN lr.start_date AND lr.end_date
                )
                  AND NOT EXISTS (
                    SELECT 1
                    FROM substitution AS s
                    WHERE s.slot_id = t.slot_id
                )
                """
            )
            kpis["uncovered_classes"] = cur.fetchone()["cnt"]
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return render_template("home.html", kpis=kpis)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        try:
            with db_cursor() as (_conn, cur):
                cur.execute(
                    """
                    SELECT u.user_id, u.faculty_id, u.email, u.password_hash, u.role,
                           f.first_name, f.last_name, d.department_name
                    FROM app_user AS u
                    JOIN faculty AS f ON f.faculty_id = u.faculty_id
                    JOIN department AS d ON d.department_id = f.department_id
                    WHERE u.email = %s
                    """,
                    (email,),
                )
                user = cur.fetchone()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["user_id"]
                session["faculty_id"] = user["faculty_id"]
                session["email"] = user["email"]
                session["role"] = user["role"]
                session["full_name"] = f"{user['first_name']} {user['last_name']}"
                session["department_name"] = user["department_name"]
                flash(f"Welcome back, {session['full_name']}.", "success")
                return redirect(dashboard_url_for_session())

            flash("Invalid email or password.", "danger")
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    departments = []
    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT department_id, department_name FROM department ORDER BY department_name")
            departments = cur.fetchall()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        department_id = parse_int(request.form.get("department_id"))
        phone_ext = request.form.get("phone_ext", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not all([first_name, last_name, department_id, email, password]):
            flash("Please complete all required fields.", "danger")
            return render_template("register.html", departments=departments)

        try:
            with db_cursor(commit=True) as (_conn, cur):
                new_faculty_id = next_pk(cur, "faculty")
                cur.execute(
                    """
                    INSERT INTO faculty (faculty_id, first_name, last_name, department_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (new_faculty_id, first_name, last_name, department_id),
                )

                if phone_ext:
                    cur.execute(
                        "INSERT INTO faculty_phone (faculty_id, phone_number) VALUES (%s, %s)",
                        (new_faculty_id, phone_ext),
                    )

                cur.execute(
                    """
                    INSERT INTO app_user (faculty_id, email, password_hash, role)
                    VALUES (%s, %s, %s, 'FACULTY')
                    """,
                    (new_faculty_id, email, generate_password_hash(password)),
                )

            flash("Account created successfully. You can now sign in.", "success")
            return redirect(url_for("login"))
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")

    return render_template("register.html", departments=departments)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# 2. Dashboards
# ---------------------------------------------------------------------------

@app.route("/faculty/dashboard")
@login_required
def faculty_dashboard():
    faculty_id = session["faculty_id"]
    profile = None
    phones = []
    qualifications = []
    leaves = []
    timetable = []
    substitutions = []

    try:
        with db_cursor() as (_conn, cur):
            cur.execute(
                """
                SELECT f.faculty_id, f.first_name, f.last_name, d.department_name
                FROM faculty AS f
                JOIN department AS d ON d.department_id = f.department_id
                WHERE f.faculty_id = %s
                """,
                (faculty_id,),
            )
            profile = cur.fetchone()

            cur.execute(
                "SELECT phone_number FROM faculty_phone WHERE faculty_id = %s ORDER BY phone_number",
                (faculty_id,),
            )
            phones = [r["phone_number"] for r in cur.fetchall()]

            cur.execute(
                "SELECT degree, institution FROM faculty_qualification WHERE faculty_id = %s ORDER BY degree, institution",
                (faculty_id,),
            )
            qualifications = [f"{r['degree']} ({r['institution']})" for r in cur.fetchall()]

            cur.execute(
                """
                SELECT lr.leave_id, lt.type_name, lr.start_date, lr.end_date,
                       DATEDIFF(lr.end_date, lr.start_date) + 1 AS total_days,
                       lr.status,
                       CONCAT(rev.first_name, ' ', rev.last_name) AS reviewer_name
                FROM leave_request AS lr
                JOIN leave_type AS lt ON lt.leave_type_id = lr.leave_type_id
                LEFT JOIN faculty AS rev ON rev.faculty_id = lr.reviewer_id
                WHERE lr.faculty_id = %s
                ORDER BY lr.start_date DESC, lr.leave_id DESC
                """,
                (faculty_id,),
            )
            leaves = cur.fetchall()

            cur.execute(
                """
                SELECT slot_id, subject, class_date, start_time, end_time
                FROM timetable
                WHERE faculty_id = %s
                ORDER BY class_date, start_time
                """,
                (faculty_id,),
            )
            timetable = cur.fetchall()

            cur.execute(
                """
                SELECT s.leave_id, s.assignment_no, t.slot_id, t.subject,
                       t.class_date, t.start_time, t.end_time,
                       CONCAT(orig.first_name, ' ', orig.last_name) AS original_faculty
                FROM substitution AS s
                JOIN timetable AS t ON t.slot_id = s.slot_id
                JOIN faculty AS orig ON orig.faculty_id = t.faculty_id
                WHERE s.substitute_id = %s
                ORDER BY t.class_date, t.start_time
                """,
                (faculty_id,),
            )
            substitutions = cur.fetchall()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return render_template(
        "faculty_dashboard.html",
        profile=profile,
        phones=phones,
        qualifications=qualifications,
        leaves=leaves,
        timetable=timetable,
        substitutions=substitutions,
    )


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    kpis = {
        "pending_reviews": 0,
        "uncovered_slots": 0,
        "active_substitutions": 0,
        "total_faculty": 0,
    }
    pending_leaves = []
    uncovered_slots = []

    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT COUNT(*) AS cnt FROM leave_request WHERE status = 'PENDING'")
            kpis["pending_reviews"] = cur.fetchone()["cnt"]

            cur.execute("SELECT COUNT(*) AS cnt FROM substitution")
            kpis["active_substitutions"] = cur.fetchone()["cnt"]

            cur.execute("SELECT COUNT(*) AS cnt FROM faculty")
            kpis["total_faculty"] = cur.fetchone()["cnt"]

            cur.execute(
                """
                SELECT lr.leave_id, lr.faculty_id,
                       CONCAT(f.first_name, ' ', f.last_name) AS applicant_name,
                       d.department_name, lt.type_name,
                       lr.start_date, lr.end_date,
                       DATEDIFF(lr.end_date, lr.start_date) + 1 AS total_days
                FROM leave_request AS lr
                JOIN faculty AS f ON f.faculty_id = lr.faculty_id
                JOIN department AS d ON d.department_id = f.department_id
                JOIN leave_type AS lt ON lt.leave_type_id = lr.leave_type_id
                WHERE lr.status = 'PENDING'
                ORDER BY lr.start_date, lr.leave_id
                """
            )
            pending_leaves = cur.fetchall()

            cur.execute(
                """
                SELECT t.slot_id, t.subject, t.class_date, t.start_time, t.end_time,
                       f.faculty_id, CONCAT(f.first_name, ' ', f.last_name) AS applicant_name,
                       d.department_name, lr.leave_id
                FROM timetable AS t
                JOIN faculty AS f ON f.faculty_id = t.faculty_id
                JOIN department AS d ON d.department_id = f.department_id
                JOIN leave_request AS lr
                  ON lr.faculty_id = t.faculty_id
                 AND lr.status = 'APPROVED'
                 AND t.class_date BETWEEN lr.start_date AND lr.end_date
                WHERE NOT EXISTS (
                    SELECT 1 FROM substitution AS s WHERE s.slot_id = t.slot_id
                )
                ORDER BY t.class_date, t.start_time, t.slot_id
                """
            )
            uncovered_slots = cur.fetchall()
            kpis["uncovered_slots"] = len(uncovered_slots)
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return render_template(
        "admin_dashboard.html",
        kpis=kpis,
        pending_leaves=pending_leaves,
        uncovered_slots=uncovered_slots,
    )


# ---------------------------------------------------------------------------
# 3. Leave Requests (CREATE / UPDATE / DELETE)
# ---------------------------------------------------------------------------

@app.route("/leaves/new", methods=["GET", "POST"])
@login_required
def leave_new():
    leave_types = []
    faculty_list = []
    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT leave_type_id, type_name FROM leave_type ORDER BY type_name")
            leave_types = cur.fetchall()
            if session.get("role") == "ADMIN":
                cur.execute(
                    "SELECT faculty_id, first_name, last_name FROM faculty ORDER BY first_name, last_name"
                )
                faculty_list = cur.fetchall()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    if request.method == "POST":
        leave_type_id = parse_int(request.form.get("leave_type_id"))
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        if session.get("role") == "ADMIN" and request.form.get("faculty_id"):
            target_faculty_id = parse_int(request.form.get("faculty_id"))
        else:
            target_faculty_id = session["faculty_id"]

        if not leave_type_id or not target_faculty_id or not start_date or not end_date:
            flash("Please complete all required fields.", "danger")
            return render_template("leave_new.html", leave_types=leave_types, faculty_list=faculty_list)

        try:
            with db_cursor(commit=True) as (_conn, cur):
                next_leave_id = next_pk(cur, "leave_request")
                cur.execute(
                    """
                    INSERT INTO leave_request
                        (leave_id, faculty_id, leave_type_id, start_date, end_date, status, reviewer_id)
                    VALUES (%s, %s, %s, %s, %s, 'PENDING', NULL)
                    """,
                    (next_leave_id, target_faculty_id, leave_type_id, start_date, end_date),
                )

            flash(f"Leave request #{next_leave_id} submitted with PENDING status.", "success")
            return redirect(dashboard_url_for_session())
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")

    return render_template("leave_new.html", leave_types=leave_types, faculty_list=faculty_list)


@app.route("/admin/leaves/<int:leave_id>/review", methods=["GET", "POST"])
@admin_required
def leave_review(leave_id):
    leave_row = None
    reviewers = []

    try:
        with db_cursor() as (_conn, cur):
            cur.execute(
                """
                SELECT lr.*, lt.type_name,
                       CONCAT(f.first_name, ' ', f.last_name) AS applicant_name,
                       d.department_name
                FROM leave_request AS lr
                JOIN leave_type AS lt ON lt.leave_type_id = lr.leave_type_id
                JOIN faculty AS f ON f.faculty_id = lr.faculty_id
                JOIN department AS d ON d.department_id = f.department_id
                WHERE lr.leave_id = %s
                """,
                (leave_id,),
            )
            leave_row = cur.fetchone()
            cur.execute(
                "SELECT faculty_id, first_name, last_name FROM faculty ORDER BY first_name, last_name"
            )
            reviewers = cur.fetchall()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    if not leave_row:
        flash(f"Leave request #{leave_id} not found.", "danger")
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        reviewer_id = parse_int(request.form.get("reviewer_id"), session["faculty_id"])
        new_status = request.form.get("status", "PENDING").strip()
        new_end_date = request.form.get("end_date", "").strip() or str(leave_row["end_date"])

        if reviewer_id == leave_row["faculty_id"]:
            flash("Workflow rule: a faculty member cannot review their own leave request.", "danger")
            return render_template("leave_review.html", leave_row=leave_row, reviewers=reviewers)

        try:
            with db_cursor(commit=True) as (_conn, cur):
                cur.execute(
                    """
                    UPDATE leave_request
                    SET status = %s, reviewer_id = %s, end_date = %s
                    WHERE leave_id = %s
                    """,
                    (new_status, reviewer_id, new_end_date, leave_id),
                )
            flash(f"Leave request #{leave_id} updated to {new_status}.", "success")
            return redirect(url_for("admin_dashboard"))
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")

    return render_template("leave_review.html", leave_row=leave_row, reviewers=reviewers)


@app.route("/leaves/<int:leave_id>/delete", methods=["POST"])
@login_required
def leave_delete(leave_id):
    try:
        with db_cursor(commit=True) as (_conn, cur):
            if session.get("role") == "ADMIN":
                cur.execute(
                    "DELETE FROM leave_request WHERE leave_id = %s AND status = 'PENDING'",
                    (leave_id,),
                )
            else:
                cur.execute(
                    """
                    DELETE FROM leave_request
                    WHERE leave_id = %s AND faculty_id = %s AND status = 'PENDING'
                    """,
                    (leave_id, session["faculty_id"]),
                )
            if cur.rowcount == 0:
                flash("Only PENDING leave requests you own can be cancelled.", "warning")
            else:
                flash(f"Leave request #{leave_id} cancelled and deleted.", "success")
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return redirect(dashboard_url_for_session())


# ---------------------------------------------------------------------------
# 4. Substitutions & Atomic Approval Transaction
# ---------------------------------------------------------------------------

def _load_substitution_options():
    """Fetch leaves, timetable slots, and faculty list for substitution forms."""
    leaves = []
    slots = []
    faculty_list = []
    with db_cursor() as (_conn, cur):
        cur.execute(
            """
            SELECT lr.leave_id, lr.faculty_id, lr.status, lr.start_date, lr.end_date,
                   CONCAT(f.first_name, ' ', f.last_name) AS applicant_name
            FROM leave_request AS lr
            JOIN faculty AS f ON f.faculty_id = lr.faculty_id
            ORDER BY lr.leave_id DESC
            """
        )
        leaves = cur.fetchall()

        cur.execute(
            """
            SELECT t.slot_id, t.subject, t.class_date, t.start_time, t.end_time,
                   CONCAT(f.first_name, ' ', f.last_name) AS faculty_name
            FROM timetable AS t
            JOIN faculty AS f ON f.faculty_id = t.faculty_id
            ORDER BY t.class_date, t.start_time
            """
        )
        slots = cur.fetchall()

        cur.execute(
            "SELECT faculty_id, first_name, last_name FROM faculty ORDER BY first_name, last_name"
        )
        faculty_list = cur.fetchall()

    pending_leaves = [row for row in leaves if row["status"] == "PENDING"]
    return leaves, pending_leaves, slots, faculty_list


@app.route("/admin/substitutions/new", methods=["GET", "POST"])
@admin_required
def substitution_new():
    pre_leave_id = request.args.get("leave_id", type=int)
    pre_slot_id = request.args.get("slot_id", type=int)

    leaves, pending_leaves, slots, faculty_list = [], [], [], []
    try:
        leaves, pending_leaves, slots, faculty_list = _load_substitution_options()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    if request.method == "POST":
        action = request.form.get("action", "assign")
        leave_id = parse_int(request.form.get("leave_id"))
        slot_id = parse_int(request.form.get("slot_id"))
        substitute_id = parse_int(request.form.get("substitute_id"))

        if not all([leave_id, slot_id, substitute_id]):
            flash("Please select a valid leave request, timetable slot, and substitute faculty.", "danger")
            return redirect(url_for("substitution_new"))

        try:
            with db_cursor(commit=True) as (_conn, cur):
                if action == "approve_and_assign":
                    cur.execute(
                        "SELECT faculty_id, status FROM leave_request WHERE leave_id = %s",
                        (leave_id,),
                    )
                    target_leave = cur.fetchone()
                    if not target_leave or target_leave["status"] != "PENDING":
                        flash("Atomic approval requires a PENDING leave request.", "danger")
                        return redirect(url_for("substitution_new"))
                    if target_leave["faculty_id"] == session["faculty_id"]:
                        flash("Workflow rule: a faculty member cannot review their own leave request.", "danger")
                        return redirect(url_for("substitution_new"))

                    cur.execute(
                        """
                        UPDATE leave_request
                        SET status = 'APPROVED', reviewer_id = %s
                        WHERE leave_id = %s AND status = 'PENDING'
                        """,
                        (session["faculty_id"], leave_id),
                    )

                next_no = next_pk(cur, "substitution", leave_id=leave_id)
                cur.execute(
                    """
                    INSERT INTO substitution (leave_id, assignment_no, slot_id, substitute_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (leave_id, next_no, slot_id, substitute_id),
                )

            if action == "approve_and_assign":
                flash(
                    f"Transaction committed: Leave #{leave_id} approved and Substitute assigned (Assignment #{next_no}).",
                    "success",
                )
            else:
                flash(
                    f"Substitution assigned for Leave #{leave_id} (Assignment #{next_no}).",
                    "success",
                )
            return redirect(url_for("admin_dashboard"))
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")

    return render_template(
        "substitution_new.html",
        leaves=leaves,
        pending_leaves=pending_leaves,
        slots=slots,
        faculty_list=faculty_list,
        pre_leave_id=pre_leave_id,
        pre_slot_id=pre_slot_id,
    )


# ---------------------------------------------------------------------------
# 5. Master Data Management (Departments, Faculty, Timetable)
# ---------------------------------------------------------------------------

def _handle_master_action(action):
    """Execute one master-data mutation inside an explicit transaction."""
    with db_cursor(commit=True) as (_conn, cur):
        if action == "add_department":
            dept_name = request.form.get("department_name", "").strip()
            if not dept_name:
                flash("Department name cannot be empty.", "danger")
                return
            next_id = next_pk(cur, "department")
            cur.execute(
                "INSERT INTO department (department_id, department_name) VALUES (%s, %s)",
                (next_id, dept_name),
            )
            flash(f"Department '{dept_name}' added (ID {next_id}).", "success")

        elif action == "delete_department":
            dept_id = parse_int(request.form.get("department_id"))
            if dept_id is None:
                flash("Invalid department ID.", "danger")
                return
            cur.execute("DELETE FROM department WHERE department_id = %s", (dept_id,))
            flash(f"Department #{dept_id} deleted.", "success")

        elif action == "add_faculty":
            first_name = request.form.get("first_name", "").strip() or None
            last_name = request.form.get("last_name", "").strip() or None
            dept_id = parse_int(request.form.get("department_id"))
            phone_num = request.form.get("phone_number", "").strip()
            degree = request.form.get("degree", "").strip()
            institution = request.form.get("institution", "").strip()

            if dept_id is None:
                flash("Please select a valid department.", "danger")
                return

            next_id = next_pk(cur, "faculty")
            cur.execute(
                """
                INSERT INTO faculty (faculty_id, first_name, last_name, department_id)
                VALUES (%s, %s, %s, %s)
                """,
                (next_id, first_name, last_name, dept_id),
            )
            if phone_num:
                cur.execute(
                    "INSERT INTO faculty_phone (faculty_id, phone_number) VALUES (%s, %s)",
                    (next_id, phone_num),
                )
            if degree:
                cur.execute(
                    "INSERT INTO faculty_qualification (faculty_id, degree, institution) VALUES (%s, %s, %s)",
                    (next_id, degree, institution or "Not Specified"),
                )
            flash(f"Faculty member added (ID {next_id}).", "success")

        elif action == "add_timetable":
            faculty_id = parse_int(request.form.get("faculty_id"))
            subject = request.form.get("subject", "").strip()
            class_date = request.form.get("class_date", "").strip()
            start_time = request.form.get("start_time", "").strip()
            end_time = request.form.get("end_time", "").strip()

            if not all([faculty_id, subject, class_date, start_time, end_time]):
                flash("Please complete all timetable slot fields.", "danger")
                return

            next_id = next_pk(cur, "timetable")
            cur.execute(
                """
                INSERT INTO timetable (slot_id, faculty_id, subject, class_date, start_time, end_time)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (next_id, faculty_id, subject, class_date, start_time, end_time),
            )
            flash(f"Timetable slot #{next_id} scheduled.", "success")


@app.route("/admin/master", methods=["GET", "POST"])
@admin_required
def master_data():
    if request.method == "POST":
        action = request.form.get("action", "")
        try:
            _handle_master_action(action)
        except mysql.connector.Error as err:
            flash(format_db_error(err), "danger")
        return redirect(url_for("master_data"))

    departments = []
    faculty_rows = []
    timetable_rows = []
    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT department_id, department_name FROM department ORDER BY department_id")
            departments = cur.fetchall()

            cur.execute(
                """
                SELECT f.faculty_id, f.first_name, f.last_name, d.department_name,
                       GROUP_CONCAT(DISTINCT fp.phone_number SEPARATOR ', ') AS phones,
                       GROUP_CONCAT(DISTINCT CONCAT(fq.degree, ' (', fq.institution, ')') ORDER BY fq.degree SEPARATOR ', ') AS qualifications
                FROM faculty AS f
                JOIN department AS d ON d.department_id = f.department_id
                LEFT JOIN faculty_phone AS fp ON fp.faculty_id = f.faculty_id
                LEFT JOIN faculty_qualification AS fq ON fq.faculty_id = f.faculty_id
                GROUP BY f.faculty_id, f.first_name, f.last_name, d.department_name
                ORDER BY f.faculty_id
                """
            )
            faculty_rows = cur.fetchall()

            cur.execute(
                """
                SELECT t.slot_id, t.subject, t.class_date, t.start_time, t.end_time,
                       CONCAT(f.first_name, ' ', f.last_name) AS faculty_name
                FROM timetable AS t
                JOIN faculty AS f ON f.faculty_id = t.faculty_id
                ORDER BY t.class_date DESC, t.start_time
                """
            )
            timetable_rows = cur.fetchall()
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return render_template(
        "master_data.html",
        departments=departments,
        faculty_rows=faculty_rows,
        timetable_rows=timetable_rows,
    )


# ---------------------------------------------------------------------------
# 6. SQL Reports (Q04 - Q08 + Stored Procedure)
# ---------------------------------------------------------------------------

def _fetch_report_rows(cur, active_tab: str, roster_date: str, dept_id: int | None):
    """Run the SQL query or stored procedure corresponding to active_tab."""
    if active_tab == "q04":
        cur.execute(
            """
            SELECT lr.leave_id,
                   CONCAT(f.first_name, ' ', f.last_name) AS applicant,
                   lt.type_name,
                   lr.start_date,
                   DATEDIFF(lr.end_date, lr.start_date) + 1 AS total_days
            FROM leave_request AS lr
            JOIN faculty AS f ON f.faculty_id = lr.faculty_id
            JOIN leave_type AS lt ON lt.leave_type_id = lr.leave_type_id
            WHERE lr.status = 'APPROVED'
            ORDER BY lr.start_date, lr.leave_id
            """
        )
        return cur.fetchall()

    if active_tab == "q05":
        cur.execute(
            """
            SELECT s.leave_id, s.assignment_no, t.slot_id, t.subject,
                   t.class_date, t.start_time, t.end_time,
                   CONCAT(orig.first_name, ' ', orig.last_name) AS absent_faculty,
                   CONCAT(sub.first_name, ' ', sub.last_name) AS substitute_faculty
            FROM substitution AS s
            JOIN timetable AS t ON t.slot_id = s.slot_id
            JOIN faculty AS orig ON orig.faculty_id = t.faculty_id
            JOIN faculty AS sub ON sub.faculty_id = s.substitute_id
            WHERE t.class_date = %s
            ORDER BY t.start_time, t.slot_id
            """,
            (roster_date,),
        )
        return cur.fetchall()

    if active_tab == "q06":
        cur.execute(
            """
            SELECT lr.leave_id,
                   CONCAT(f.first_name, ' ', f.last_name) AS applicant,
                   lt.type_name,
                   lr.start_date,
                   lr.end_date,
                   DATEDIFF(lr.end_date, lr.start_date) + 1 AS total_days
            FROM leave_request AS lr
            JOIN faculty AS f ON f.faculty_id = lr.faculty_id
            JOIN leave_type AS lt ON lt.leave_type_id = lr.leave_type_id
            WHERE lr.status = 'APPROVED'
              AND (DATEDIFF(lr.end_date, lr.start_date) + 1) > (
                  SELECT AVG(DATEDIFF(end_date, start_date) + 1)
                  FROM leave_request
                  WHERE status = 'APPROVED'
              )
            ORDER BY total_days DESC, lr.leave_id
            """
        )
        return cur.fetchall()

    if active_tab == "q07":
        if dept_id is not None:
            cur.callproc("sp_get_uncovered_slots_by_dept", (dept_id,))
            for res in cur.stored_results():
                return res.fetchall()
            return []

        cur.execute(
            """
            SELECT t.slot_id, t.subject, t.class_date, t.start_time, t.end_time,
                   CONCAT(f.first_name, ' ', f.last_name) AS original_faculty
            FROM timetable AS t
            JOIN faculty AS f ON f.faculty_id = t.faculty_id
            WHERE EXISTS (
                SELECT 1
                FROM leave_request AS lr
                WHERE lr.faculty_id = t.faculty_id
                  AND lr.status = 'APPROVED'
                  AND t.class_date BETWEEN lr.start_date AND lr.end_date
            )
              AND NOT EXISTS (
                SELECT 1
                FROM substitution AS s
                WHERE s.slot_id = t.slot_id
            )
            ORDER BY t.class_date, t.start_time, t.slot_id
            """
        )
        return cur.fetchall()

    if active_tab == "q08":
        cur.execute(
            """
            SELECT f.faculty_id,
                   CONCAT(f.first_name, ' ', f.last_name) AS substitute_faculty,
                   d.department_name,
                   COUNT(*) AS classes_covered
            FROM substitution AS s
            JOIN faculty AS f ON f.faculty_id = s.substitute_id
            JOIN department AS d ON d.department_id = f.department_id
            GROUP BY f.faculty_id, f.first_name, f.last_name, d.department_name
            HAVING COUNT(*) >= 2
            ORDER BY classes_covered DESC, f.faculty_id
            """
        )
        return cur.fetchall()

    return []


@app.route("/reports")
@login_required
def reports():
    roster_date = request.args.get("roster_date", "2026-12-08").strip() or "2026-12-08"
    dept_id_raw = request.args.get("dept_id", "").strip()
    dept_id = parse_int(dept_id_raw)
    active_tab = request.args.get("tab", "q04").strip()
    if active_tab not in VALID_REPORT_TABS:
        active_tab = "q04"

    rows_by_tab = {tab: [] for tab in VALID_REPORT_TABS}
    departments = []

    try:
        with db_cursor() as (_conn, cur):
            cur.execute("SELECT department_id, department_name FROM department ORDER BY department_name")
            departments = cur.fetchall()
            rows_by_tab[active_tab] = _fetch_report_rows(cur, active_tab, roster_date, dept_id)
    except mysql.connector.Error as err:
        flash(format_db_error(err), "danger")

    return render_template(
        "reports.html",
        active_tab=active_tab,
        roster_date=roster_date,
        dept_id=dept_id_raw if dept_id is not None else "",
        departments=departments,
        q04_rows=rows_by_tab["q04"],
        q05_rows=rows_by_tab["q05"],
        q06_rows=rows_by_tab["q06"],
        q07_rows=rows_by_tab["q07"],
        q08_rows=rows_by_tab["q08"],
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
