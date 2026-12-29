import sys
import mysql.connector
from db import get_db_connection


def run_test(name, fn):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        fn(conn, cursor)
        print(f"[PASS] {name}")
        return True
    except AssertionError as exc:
        print(f"[FAIL] {name}: {exc}")
        return False
    except Exception as exc:
        print(f"[FAIL] {name}: unexpected exception {type(exc).__name__}: {exc}")
        return False
    finally:
        conn.rollback()
        cursor.close()
        conn.close()


def expect_errno(cursor, sql, params, expected_errno):
    try:
        cursor.execute(sql, params)
    except mysql.connector.Error as err:
        assert err.errno == expected_errno, f"Expected errno {expected_errno}, got {err.errno} ({err.msg})"
        return
    raise AssertionError(f"Expected MySQL error {expected_errno}, but query succeeded.")


def test_ec01_empty_roster(_conn, cursor):
    sql = """
        SELECT s.leave_id, s.assignment_no, s.slot_id
        FROM substitution AS s
        JOIN timetable AS t ON t.slot_id = s.slot_id
        WHERE t.class_date = %s
    """
    cursor.execute(sql, ("2026-12-30",))
    rows = cursor.fetchall()
    assert len(rows) == 0, f"Expected 0 rows, got {len(rows)}"


def test_ec02_duplicate_substitution_slot(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(assignment_no), 0) + 1 AS next_no FROM substitution WHERE leave_id = %s", (201,))
    next_no = cursor.fetchone()["next_no"]
    sql = "INSERT INTO substitution (leave_id, assignment_no, slot_id, substitute_id) VALUES (%s, %s, %s, %s)"
    expect_errno(cursor, sql, (201, next_no, 301, 102), 1062)


def test_ec03_leave_end_before_start(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(leave_id), 200) + 1 AS next_id FROM leave_request")
    next_id = cursor.fetchone()["next_id"]
    sql = """
        INSERT INTO leave_request (leave_id, faculty_id, leave_type_id, start_date, end_date, status, reviewer_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    expect_errno(cursor, sql, (next_id, 101, 1, "2026-12-08", "2026-12-05", "PENDING", None), 3819)


def test_ec04_invalid_leave_status(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(leave_id), 200) + 1 AS next_id FROM leave_request")
    next_id = cursor.fetchone()["next_id"]
    sql = """
        INSERT INTO leave_request (leave_id, faculty_id, leave_type_id, start_date, end_date, status, reviewer_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    expect_errno(cursor, sql, (next_id, 101, 1, "2026-12-20", "2026-12-21", "CANCELLED", None), 3819)


def test_ec05_timetable_invalid_times(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(slot_id), 300) + 1 AS next_id FROM timetable")
    next_id = cursor.fetchone()["next_id"]
    sql = """
        INSERT INTO timetable (slot_id, faculty_id, subject, class_date, start_time, end_time)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    expect_errno(cursor, sql, (next_id, 101, "Test Subject", "2026-12-28", "11:00:00", "10:00:00"), 3819)


def test_ec06_nonexistent_faculty_fk(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(leave_id), 200) + 1 AS next_id FROM leave_request")
    next_id = cursor.fetchone()["next_id"]
    sql = """
        INSERT INTO leave_request (leave_id, faculty_id, leave_type_id, start_date, end_date, status, reviewer_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    expect_errno(cursor, sql, (next_id, 999, 1, "2026-12-20", "2026-12-21", "PENDING", None), 1452)


def test_ec07_delete_department_restrict(_conn, cursor):
    expect_errno(cursor, "DELETE FROM department WHERE department_id = %s", (1,), 1451)


def test_ec08_faculty_null_first_name(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(faculty_id), 100) + 1 AS next_id FROM faculty")
    next_id = cursor.fetchone()["next_id"]
    sql = "INSERT INTO faculty (faculty_id, first_name, last_name, department_id) VALUES (%s, %s, %s, %s)"
    expect_errno(cursor, sql, (next_id, None, "Tester", 1), 1048)


def test_trg01_pending_leave_substitution(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(assignment_no), 0) + 1 AS next_no FROM substitution WHERE leave_id = %s", (209,))
    next_no = cursor.fetchone()["next_no"]
    sql = "INSERT INTO substitution (leave_id, assignment_no, slot_id, substitute_id) VALUES (%s, %s, %s, %s)"
    expect_errno(cursor, sql, (209, next_no, 311, 102), 1644)


def test_trg02_self_substitution(_conn, cursor):
    cursor.execute("SELECT COALESCE(MAX(assignment_no), 0) + 1 AS next_no FROM substitution WHERE leave_id = %s", (205,))
    next_no = cursor.fetchone()["next_no"]
    sql = "INSERT INTO substitution (leave_id, assignment_no, slot_id, substitute_id) VALUES (%s, %s, %s, %s)"
    expect_errno(cursor, sql, (205, next_no, 311, 105), 1644)


def test_sp01_uncovered_slots_by_dept(_conn, cursor):
    cursor.callproc("sp_get_uncovered_slots_by_dept", (2,))
    rows = []
    for res in cursor.stored_results():
        rows = res.fetchall()
    slot_ids = [r["slot_id"] for r in rows]
    assert 311 in slot_ids, f"Expected slot_id 311 in results, got {rows}"


def main():
    tests = [
        ("EC-01: Daily roster for 2026-12-30 returns 0 rows", test_ec01_empty_roster),
        ("EC-02: Duplicate slot_id=301 in substitution raises 1062", test_ec02_duplicate_substitution_slot),
        ("EC-03: leave_request end_date < start_date raises 3819", test_ec03_leave_end_before_start),
        ("EC-04: leave_request status='CANCELLED' raises 3819", test_ec04_invalid_leave_status),
        ("EC-05: timetable start_time >= end_time raises 3819", test_ec05_timetable_invalid_times),
        ("EC-06: leave_request non-existent faculty_id=999 raises 1452", test_ec06_nonexistent_faculty_fk),
        ("EC-07: Deleting department_id=1 raises 1451", test_ec07_delete_department_restrict),
        ("EC-08: faculty with NULL first_name raises 1048", test_ec08_faculty_null_first_name),
        ("TRG-01: trg_validate_substitution blocks PENDING leave (1644)", test_trg01_pending_leave_substitution),
        ("TRG-02: trg_validate_substitution blocks self-substitution (1644)", test_trg02_self_substitution),
        ("SP-01: sp_get_uncovered_slots_by_dept(2) returns slot 311", test_sp01_uncovered_slots_by_dept),
    ]
    results = [run_test(name, fn) for name, fn in tests]
    passed = sum(1 for r in results if r)
    print(f"\nSummary: {passed}/{len(tests)} tests passed.")
    sys.exit(0 if passed == len(tests) else 1)


if __name__ == "__main__":
    main()
