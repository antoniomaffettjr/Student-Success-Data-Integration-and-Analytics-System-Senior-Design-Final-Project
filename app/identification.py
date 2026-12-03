"""Simulated RFID/NFC identification workflow.

A real reader (e.g. a USB NFC reader in keyboard mode) types the card's UID
into the focused text box, exactly as manual entry does here. The UID is only
a lookup key: it maps to a student through the id_cards table and is checked
for format and ACTIVE status before anything is read or written.
"""
import re
import sqlite3
from datetime import datetime

UID_RE = re.compile(r"^[0-9A-F]{8}$")


def normalize_uid(raw):
    """'a1 b2 c3 d4', 'A1:B2:C3:D4' -> 'A1B2C3D4'; anything else -> None."""
    if raw is None:
        return None
    uid = re.sub(r"[\s:\-]", "", str(raw)).upper()
    return uid if UID_RE.match(uid) else None


def lookup_card(conn, raw_uid):
    """Return (student_row or None, message)."""
    uid = normalize_uid(raw_uid)
    if uid is None:
        return None, "Invalid card format. A card ID is 8 hexadecimal characters (0-9, A-F)."
    row = conn.execute(
        """SELECT c.card_uid, c.status, s.student_id, s.first_name, s.last_name, s.email, s.classification
           FROM id_cards c JOIN students s ON s.student_id = c.student_id
           WHERE c.card_uid = ?""", (uid,)).fetchone()
    if row is None:
        return None, f"Card {uid} is not recognized. It may not be registered to a student."
    if row["status"] != "ACTIVE":
        return None, f"Card {uid} is marked {row['status']}. Please see the front desk for a replacement."
    return row, f"Card accepted: {row['first_name']} {row['last_name']} ({row['student_id']})"


def participation_summary(conn, student_id, term=None):
    """One student's service use, plus courses and grades."""
    p = {"sid": student_id, "term": term}
    summary = conn.execute(
        """SELECT
             (SELECT COUNT(*) FROM tutoring_sessions
               WHERE student_id = :sid AND (:term IS NULL OR term_code = :term)) AS tutoring_sessions,
             (SELECT COALESCE(SUM(duration_minutes), 0) FROM tutoring_sessions
               WHERE student_id = :sid AND (:term IS NULL OR term_code = :term)) AS tutoring_minutes,
             (SELECT COUNT(*) FROM coaching_appointments
               WHERE student_id = :sid AND status = 'Completed'
                 AND (:term IS NULL OR term_code = :term)) AS coaching_completed,
             (SELECT COUNT(*) FROM coaching_appointments
               WHERE student_id = :sid AND status = 'No-Show'
                 AND (:term IS NULL OR term_code = :term)) AS coaching_no_shows,
             (SELECT COUNT(*) FROM workshop_attendance wa JOIN workshops w ON w.workshop_id = wa.workshop_id
               WHERE wa.student_id = :sid AND (:term IS NULL OR w.term_code = :term)) AS workshops_attended
        """, p).fetchone()
    courses = conn.execute(
        """SELECT t.term_name AS term, c.subject_code || ' ' || c.course_number AS course, c.title,
                  s.crn, e.midterm_grade, COALESCE(e.final_grade, 'Not posted') AS final_grade,
                  (SELECT COUNT(*) FROM tutoring_sessions ts
                    WHERE ts.student_id = e.student_id AND ts.course_id = s.course_id
                      AND ts.term_code = s.term_code) AS tutoring_visits
           FROM enrollments e
           JOIN sections s ON s.section_id = e.section_id
           JOIN courses  c ON c.course_id  = s.course_id
           JOIN terms    t ON t.term_code  = s.term_code
           WHERE e.student_id = :sid AND (:term IS NULL OR s.term_code = :term)
           ORDER BY s.term_code DESC, course""", p).fetchall()
    return dict(summary), [dict(r) for r in courses]


def record_workshop_attendance(conn, raw_uid, workshop_id, now=None):
    """Card scan -> workshop check-in (INSERT). Returns (ok, message)."""
    student, msg = lookup_card(conn, raw_uid)
    if student is None:
        return False, msg
    workshop = conn.execute("SELECT title, workshop_date FROM workshops WHERE workshop_id = ?",
                            (workshop_id,)).fetchone()
    if workshop is None:
        return False, "Selected workshop does not exist."
    ts = (now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    try:
        with conn:   # transaction: commit on success, roll back on error
            conn.execute(
                """INSERT INTO workshop_attendance (workshop_id, student_id, check_in_method, check_in_time)
                   VALUES (?, ?, 'Card Scan', ?)""", (workshop_id, student["student_id"], ts))
    except sqlite3.IntegrityError:
        return False, (f"{student['first_name']} {student['last_name']} is already checked in to "
                       f"'{workshop['title']}'. No duplicate was recorded.")
    return True, (f"Checked in {student['first_name']} {student['last_name']} to "
                  f"'{workshop['title']}' ({workshop['workshop_date']}).")


def report_card_lost(conn, raw_uid):
    """Deactivate a card (UPDATE) so it can no longer be used. Returns (ok, message)."""
    uid = normalize_uid(raw_uid)
    if uid is None:
        return False, "Invalid card format."
    with conn:
        cur = conn.execute("UPDATE id_cards SET status = 'LOST' WHERE card_uid = ? AND status = 'ACTIVE'", (uid,))
    if cur.rowcount == 0:
        return False, f"No active card {uid} was found, so nothing was changed."
    return True, f"Card {uid} is now marked LOST and will be refused at future scans."
