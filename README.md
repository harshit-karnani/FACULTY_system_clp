# Faculty Leave & Substitution System (Course 1BCS303 · Project Q11)

A full-stack DBMS mini-project web application built with **Python 3.11+**, **Flask**, **raw parameterised SQL** (`mysql-connector-python`, no ORM), and **Bootstrap 5** with a custom institutional light-theme UI.

Designed around the `faculty_leave_q11` MySQL 8.0 database, the system manages faculty leave applications, HOD/Admin review routing, timetable slot mapping, and automated detection of uncovered classes with database-enforced integrity constraints, triggers, and stored procedures.

---

## Key Features

- **Role-Based Workspaces:**
  - **Faculty Portal (`/faculty/dashboard`):** View profile, phone extensions, qualifications, submitted leave requests (with `PENDING` cancellation), personal timetable, and assigned backup classes.
  - **HOD / Admin Dashboard (`/admin/dashboard`):** Live KPIs, pending leave review queue (`/admin/leaves/<id>/review`), and real-time uncovered approved-leave class alerts.
- **Atomic Transactions & Manual PK Generation:**
  - Core tables do not use `AUTO_INCREMENT`; every `INSERT` safely computes the next primary key inside the active transaction.
  - Atomic **Approve Pending Leave & Assign Substitute** workflow commits or rolls back `UPDATE leave_request` + `INSERT INTO substitution` together.
- **Database-Enforced Integrity:**
  - `BEFORE INSERT` trigger `trg_validate_substitution` blocks substitutions on non-approved leaves, mismatched faculty/date slots, and self-substitution (`SQLSTATE '45000'`).
  - Translates MySQL errors (`1062`, `1451`, `1452`, `3819`, `1048`, `1644`) into clear UI alert banners via `format_db_error()` in `db.py`.
- **SQL Reports & Stored Procedures (`/reports`):**
  - **Q04:** Approved leaves with total days (`DATEDIFF`).
  - **Q05:** Daily substitution roster with date filter and empty-state handling.
  - **Q06:** Approved leaves exceeding average duration (scalar subquery).
  - **Q07:** Uncovered approved-leave classes (correlated subqueries + `sp_get_uncovered_slots_by_dept` stored procedure).
  - **Q08:** Substitute faculty covering ≥ 2 classes (`GROUP BY` / `HAVING`).

---

## Tech Stack

- **Backend:** Python 3.11+, Flask 3.x, `mysql-connector-python`, `python-dotenv`, `werkzeug.security`
- **Database:** MySQL 8.0 (`faculty_leave_q11`)
- **Frontend:** HTML5, CSS3 (`static/css/style.css`), Bootstrap 5.3, Bootstrap Icons, Vanilla JS (`static/js/app.js`)

---

## Project Structure

```text
├── app.py                    # Flask routes, auth decorators, Jinja filters
├── db.py                     # MySQL connection helper & error translator
├── seed_users.py             # Initializes app_user, trigger, SP & demo accounts
├── test_db_constraints.py    # Non-destructive edge-case & trigger test suite
├── sql/
│   ├── schema.sql            # Core MySQL schema & seed data for faculty_leave_q11
│   └── init_extras.sql       # SQL reference for app_user, trigger & SP
├── static/
│   ├── css/style.css         # Custom institutional light-theme design system
│   └── js/app.js             # Quick-fill demo credentials, modals & table filter
├── templates/                # Jinja2 templates (public & sidebar layouts)
├── .env.example              # Environment variable template
├── .gitignore
└── requirements.txt
```

---

## Setup & Running (Windows PowerShell)

1. **Create and seed the `faculty_leave_q11` database:**
   Run `sql/schema.sql` in **MySQL Workbench**, or execute it from PowerShell:
   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p -e "SOURCE sql/schema.sql"
   ```
   *(Or in `cmd.exe`: `mysql -u root -p < sql/schema.sql`)*

2. **Configure `.env`:**
   ```powershell
   Copy-Item .env.example .env
   (Get-Content .env) -replace '^DB_PASSWORD=.*', 'DB_PASSWORD=YOUR_MYSQL_PASSWORD' | Set-Content .env
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Initialize `app_user`, trigger, stored procedure, and demo accounts:**
   ```powershell
   python seed_users.py
   ```

5. **Run the automated constraint & trigger test suite:**
   ```powershell
   python test_db_constraints.py
   ```

6. **Start the Flask server:**
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

---

## Demo Credentials

| Role | Name | Email | Password |
| :--- | :--- | :--- | :--- |
| `ADMIN` | Lakshmi Iyer (HOD Reviewer) | `admin@college.edu` | `admin123` |
| `FACULTY` | Ananya Rao | `ananya@college.edu` | `faculty123` |
| `FACULTY` | Kiran Hegde | `kiran@college.edu` | `faculty123` |
| `FACULTY` | Aditya Shetty | `aditya@college.edu` | `faculty123` |
