import os
from contextlib import contextmanager
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

# Core tables do not use AUTO_INCREMENT; map each table to (pk_column, default_base).
_PK_CONFIG = {
    "department": ("department_id", 0),
    "faculty": ("faculty_id", 100),
    "leave_type": ("leave_type_id", 0),
    "leave_request": ("leave_id", 200),
    "timetable": ("slot_id", 300),
}


def get_db_connection():
    """Create and return a MySQL connection with autocommit disabled."""
    load_dotenv(override=True)
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "faculty_leave_q11"),
        autocommit=False,
    )


@contextmanager
def db_cursor(commit=False):
    """Context manager yielding (conn, cursor) with buffered dictionary cursor."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        yield conn, cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def next_pk(cursor, table: str, leave_id: int | None = None) -> int:
    """Compute the next primary key inside the active transaction for non-AUTO_INCREMENT tables."""
    if table == "substitution":
        if leave_id is None:
            raise ValueError("leave_id is required to compute substitution.assignment_no")
        cursor.execute(
            "SELECT COALESCE(MAX(assignment_no), 0) + 1 AS next_id FROM substitution WHERE leave_id = %s",
            (leave_id,),
        )
        return cursor.fetchone()["next_id"]

    if table not in _PK_CONFIG:
        raise ValueError(f"Unsupported table for next_pk: {table}")

    pk_col, base = _PK_CONFIG[table]
    cursor.execute(f"SELECT COALESCE(MAX({pk_col}), {base}) + 1 AS next_id FROM {table}")
    return cursor.fetchone()["next_id"]


def format_db_error(err: mysql.connector.Error) -> str:
    """Translate mysql.connector.Error into a clear, user-friendly alert message."""
    errno = getattr(err, "errno", None)
    msg = getattr(err, "msg", str(err)) or str(err)

    if errno == 1062:
        lower = msg.lower()
        if "email" in lower:
            return "Duplicate entry: an account with this email address already exists."
        if "uq_timetable_start" in lower or "start_time" in lower:
            return (
                "Duplicate timetable slot: this faculty member already has a class "
                "scheduled at that date and start time (uq_timetable_start)."
            )
        if "uq_substitution_slot" in lower or "slot_id" in lower:
            return (
                "Duplicate substitution: this timetable slot already has an "
                "assigned substitute (uq_substitution_slot)."
            )
        if "department" in lower or "leave_type" in lower:
            return "Duplicate entry: a record with that name or code already exists."
        return f"Duplicate entry constraint violated (Error 1062): {msg}"

    if errno == 1451:
        return (
            "Cannot delete this record because it is referenced by existing "
            "faculty, leaves, timetables, or substitutions (ON DELETE RESTRICT)."
        )

    if errno == 1452:
        return (
            "Invalid reference: the selected department, faculty, leave type, "
            "or timetable slot does not exist."
        )

    if errno == 3819:
        return (
            "Validation failed: ensure End Date is on or after Start Date, "
            "Start Time is earlier than End Time, and Status is valid."
        )

    if errno == 1048:
        return "A mandatory field cannot be empty. Please complete all required fields."

    if errno == 1644:
        return msg

    return f"Database error ({errno}): {msg}"
