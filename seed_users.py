from werkzeug.security import generate_password_hash
from db import get_db_connection


CREATE_APP_USER_SQL = """
CREATE TABLE IF NOT EXISTS app_user (
    user_id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    faculty_id SMALLINT UNSIGNED NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'FACULTY',
    CONSTRAINT fk_app_user_faculty FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id) ON DELETE CASCADE,
    CONSTRAINT ck_app_user_role CHECK (role IN ('ADMIN', 'FACULTY'))
)
"""

DROP_TRIGGER_SQL = "DROP TRIGGER IF EXISTS trg_validate_substitution"

CREATE_TRIGGER_SQL = """
CREATE TRIGGER trg_validate_substitution
BEFORE INSERT ON substitution
FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(20);
    DECLARE v_leave_faculty SMALLINT UNSIGNED;
    DECLARE v_start_date DATE;
    DECLARE v_end_date DATE;
    DECLARE v_slot_faculty SMALLINT UNSIGNED;
    DECLARE v_class_date DATE;

    SELECT status, faculty_id, start_date, end_date
      INTO v_status, v_leave_faculty, v_start_date, v_end_date
      FROM leave_request
     WHERE leave_id = NEW.leave_id;

    SELECT faculty_id, class_date
      INTO v_slot_faculty, v_class_date
      FROM timetable
     WHERE slot_id = NEW.slot_id;

    IF v_status <> 'APPROVED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Substitutions can only be assigned to APPROVED leaves.';
    END IF;

    IF v_slot_faculty <> v_leave_faculty THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Selected timetable slot does not belong to the leave applicant.';
    END IF;

    IF v_class_date < v_start_date OR v_class_date > v_end_date THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Timetable slot date falls outside the approved leave date range.';
    END IF;

    IF NEW.substitute_id = v_slot_faculty THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A faculty member cannot be assigned as their own substitute.';
    END IF;
END
"""

DROP_PROC_SQL = "DROP PROCEDURE IF EXISTS sp_get_uncovered_slots_by_dept"

CREATE_PROC_SQL = """
CREATE PROCEDURE sp_get_uncovered_slots_by_dept(IN p_dept_id SMALLINT UNSIGNED)
BEGIN
    SELECT
        t.slot_id,
        t.subject,
        t.class_date,
        t.start_time,
        t.end_time,
        CONCAT(f.first_name, ' ', f.last_name) AS original_faculty
    FROM timetable AS t
    JOIN faculty AS f ON f.faculty_id = t.faculty_id
    WHERE f.department_id = p_dept_id
      AND EXISTS (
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
    ORDER BY t.class_date, t.start_time, t.slot_id;
END
"""

DEMO_USERS = [
    (109, "admin@college.edu", "admin123", "ADMIN", "Lakshmi Iyer (HOD Reviewer)"),
    (101, "ananya@college.edu", "faculty123", "FACULTY", "Ananya Rao"),
    (102, "kiran@college.edu", "faculty123", "FACULTY", "Kiran Hegde"),
    (110, "aditya@college.edu", "faculty123", "FACULTY", "Aditya Shetty"),
]


def main():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        cursor.execute(CREATE_APP_USER_SQL)
        cursor.execute(DROP_TRIGGER_SQL)
        cursor.execute(CREATE_TRIGGER_SQL)
        cursor.execute(DROP_PROC_SQL)
        cursor.execute(CREATE_PROC_SQL)

        upsert_sql = """
            INSERT INTO app_user (faculty_id, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                email = VALUES(email),
                password_hash = VALUES(password_hash),
                role = VALUES(role)
        """
        for faculty_id, email, plain_pw, role, _label in DEMO_USERS:
            pw_hash = generate_password_hash(plain_pw)
            cursor.execute(upsert_sql, (faculty_id, email, pw_hash, role))

        conn.commit()
        print("Database extras initialized (app_user, trg_validate_substitution, sp_get_uncovered_slots_by_dept).")
        print("\nDemo Login Credentials:")
        print("-" * 72)
        for faculty_id, email, plain_pw, role, label in DEMO_USERS:
            print(f"  [{role:<7}] {label:<28} | {email:<20} | {plain_pw} (ID: {faculty_id})")
        print("-" * 72)
    except Exception as exc:
        conn.rollback()
        raise exc
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
