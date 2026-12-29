-- Faculty Leave and Substitution System (Course 1BCS303, Project Q11)
-- Supplemental tables, triggers, and stored procedures for faculty_leave_q11.

USE faculty_leave_q11;

CREATE TABLE IF NOT EXISTS app_user (
    user_id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    faculty_id SMALLINT UNSIGNED NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'FACULTY',
    CONSTRAINT fk_app_user_faculty FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id) ON DELETE CASCADE,
    CONSTRAINT ck_app_user_role CHECK (role IN ('ADMIN', 'FACULTY'))
);

DROP TRIGGER IF EXISTS trg_validate_substitution;
DELIMITER //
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
END //
DELIMITER ;

DROP PROCEDURE IF EXISTS sp_get_uncovered_slots_by_dept;
DELIMITER //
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
END //
DELIMITER ;
