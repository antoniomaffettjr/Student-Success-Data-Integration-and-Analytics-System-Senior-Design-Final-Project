"""
Build student_success.db from scratch:
  1. Create tables from db/schema.sql
  2. Load clean Banner-style reference data (terms, students, cards, courses, sections, enrollments, workshops)
  3. Import and standardize the three messy source exports:
       WCOnline tutoring, EAB Navigate coaching, Microsoft Forms workshop sign-ins
     Rows that are fixed are logged as CORRECTED; rows that cannot be trusted are logged as REJECTED.

Usage:  python scripts/init_db.py            (run scripts/generate_data.py first)
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.standardize import (normalize_course, normalize_email, normalize_modality,  # noqa: E402
                             normalize_status, normalize_student_id, parse_date,
                             parse_datetime, parse_minutes, term_for_date)

RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "student_success.db"
SCHEMA = ROOT / "db" / "schema.sql"

TERMS = [
    ("202601", "Spring 2026", "2026-01-12", "2026-05-08"),
    ("202608", "Fall 2026", "2026-08-17", "2026-12-11"),
]


def read_csv(name):
    with open(RAW / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class StudentResolver:
    """Matches a raw (id, email) pair from any source to one student_id."""

    def __init__(self, conn):
        self.ids = {r[0] for r in conn.execute("SELECT student_id FROM students")}
        self.by_email = {r[1]: r[0] for r in conn.execute("SELECT student_id, email FROM students")}

    def resolve(self, raw_id, raw_email):
        """Return (student_id or None, note or None)."""
        sid = normalize_student_id(raw_id)
        email = normalize_email(raw_email)
        if sid and sid in self.ids:
            if str(raw_id).strip() != sid:
                return sid, f"ID reformatted '{str(raw_id).strip()}' -> {sid}"
            if str(raw_id) != sid:
                return sid, f"extra whitespace trimmed from ID {sid}"
            return sid, None
        if email and email in self.by_email:
            matched = self.by_email[email]
            if not str(raw_id or "").strip():
                return matched, f"missing ID; matched by email to {matched}"
            return matched, f"invalid/unknown ID '{str(raw_id).strip()}'; matched by email to {matched}"
        return None, f"no matching student for ID '{str(raw_id or '').strip()}' / email '{raw_email}'"


def log(conn, source, row_num, raw, action, reason):
    conn.execute(
        "INSERT INTO import_log (source_system, source_row, raw_value, action, reason) VALUES (?, ?, ?, ?, ?)",
        (source, row_num, raw, action, reason),
    )


# ---------------------------------------------------------------- reference data
def load_reference(conn):
    conn.executemany("INSERT INTO terms VALUES (?, ?, ?, ?)", TERMS)
    conn.executemany(
        "INSERT INTO students (student_id, first_name, last_name, email, classification) VALUES (?, ?, ?, ?, ?)",
        [(r["student_id"], r["first_name"], r["last_name"], r["email"], r["classification"])
         for r in read_csv("banner_students.csv")])
    conn.executemany(
        "INSERT INTO id_cards (card_uid, student_id, status, issued_date) VALUES (?, ?, ?, ?)",
        [(r["card_uid"], r["student_id"], r["status"], r["issued_date"])
         for r in read_csv("card_office_cards.csv")])
    conn.executemany(
        "INSERT INTO courses (subject_code, course_number, title, credit_hours) VALUES (?, ?, ?, ?)",
        [(r["subject_code"], r["course_number"], r["title"], int(r["credit_hours"]))
         for r in read_csv("banner_courses.csv")])
    course_ids = {(s, n): cid for cid, s, n in conn.execute(
        "SELECT course_id, subject_code, course_number FROM courses")}
    conn.executemany(
        "INSERT INTO sections (crn, term_code, course_id, section_number, instructor) VALUES (?, ?, ?, ?, ?)",
        [(r["crn"], r["term_code"], course_ids[(r["subject_code"], r["course_number"])],
          r["section_number"], r["instructor"]) for r in read_csv("banner_sections.csv")])
    section_ids = {(t, crn): sid for sid, t, crn in conn.execute(
        "SELECT section_id, term_code, crn FROM sections")}
    conn.executemany(
        "INSERT INTO enrollments (student_id, section_id, midterm_grade, final_grade) VALUES (?, ?, ?, ?)",
        [(r["student_id"], section_ids[(r["term_code"], r["crn"])],
          r["midterm_grade"] or None, r["final_grade"] or None)
         for r in read_csv("banner_enrollments.csv")])
    conn.executemany(
        "INSERT INTO workshops (title, term_code, workshop_date, topic, location) VALUES (?, ?, ?, ?, ?)",
        [(r["title"], r["term_code"], r["workshop_date"], r["topic"], r["location"])
         for r in read_csv("workshop_catalog.csv")])


# ---------------------------------------------------------------- source 1: WCOnline
def import_tutoring(conn, resolver):
    src = "WCOnline"
    course_ids = {(s, n): cid for cid, s, n in conn.execute(
        "SELECT course_id, subject_code, course_number FROM courses")}
    stats = {"loaded": 0, "rejected": 0}
    for i, r in enumerate(read_csv("wconline_tutoring.csv"), start=2):   # row 1 = header
        raw = f"{r['Appointment ID']} | {r['Student ID']} | {r['Course']} | {r['Appointment Date']}"
        sid, note = resolver.resolve(r["Student ID"], r["Client Email"])
        course = normalize_course(r["Course"])
        d = parse_date(r["Appointment Date"])
        term = term_for_date(d, [(t[0], t[2], t[3]) for t in TERMS])
        minutes = parse_minutes(r["Length"])
        modality = normalize_modality(r["Location"])

        problem = None
        if sid is None: problem = note
        elif course is None or course not in course_ids: problem = f"unknown course '{r['Course']}'"
        elif d is None: problem = f"bad date '{r['Appointment Date']}'"
        elif term is None: problem = f"date {d} is outside every term"
        elif minutes is None: problem = "missing session length"
        elif modality is None: problem = f"unknown location '{r['Location']}'"
        if problem:
            log(conn, src, i, raw, "REJECTED", problem); stats["rejected"] += 1
            continue
        try:
            conn.execute(
                """INSERT INTO tutoring_sessions (student_id, course_id, term_code, session_date,
                       duration_minutes, modality, source_system, source_record_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (sid, course_ids[course], term, d, minutes, modality, src, r["Appointment ID"]))
        except sqlite3.IntegrityError as e:
            log(conn, src, i, raw, "REJECTED", f"duplicate or invalid record ({e})"); stats["rejected"] += 1
            continue
        if note:
            log(conn, src, i, raw, "CORRECTED", note)
        stats["loaded"] += 1
    return stats


# ---------------------------------------------------------------- source 2: EAB Navigate
def import_coaching(conn, resolver):
    src = "EAB Navigate"
    stats = {"loaded": 0, "rejected": 0}
    for i, r in enumerate(read_csv("eab_coaching.csv"), start=2):
        raw = f"{r['Appointment ID']} | {r['Student ID']} | {r['Start Time']} | {r['Status']}"
        sid, note = resolver.resolve(r["Student ID"], r["Email"])
        d = parse_date(r["Start Time"])
        term = term_for_date(d, [(t[0], t[2], t[3]) for t in TERMS])
        status = normalize_status(r["Status"])

        problem = None
        if sid is None: problem = note
        elif d is None: problem = f"bad date '{r['Start Time']}'"
        elif term is None: problem = f"date {d} is outside every term"
        elif status is None: problem = f"unknown status '{r['Status']}'"
        if problem:
            log(conn, src, i, raw, "REJECTED", problem); stats["rejected"] += 1
            continue
        try:
            conn.execute(
                """INSERT INTO coaching_appointments (student_id, term_code, appointment_date, coach_name,
                       reason, status, source_system, source_record_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (sid, term, d, r["Staff Member"].strip(), r["Appointment Reason"].strip(), status,
                 src, r["Appointment ID"]))
        except sqlite3.IntegrityError as e:
            log(conn, src, i, raw, "REJECTED", f"duplicate or invalid record ({e})"); stats["rejected"] += 1
            continue
        if note:
            log(conn, src, i, raw, "CORRECTED", note)
        stats["loaded"] += 1
    return stats


# ---------------------------------------------------------------- source 3: Microsoft Forms
def import_workshops(conn, resolver):
    src = "Microsoft Forms"
    workshops = {(t, d): wid for wid, t, d in conn.execute(
        "SELECT workshop_id, title, workshop_date FROM workshops")}
    stats = {"loaded": 0, "rejected": 0}
    for i, r in enumerate(read_csv("msforms_workshops.csv"), start=2):
        title = r["Which workshop are you attending?"].strip()
        raw = f"response {r['ID']} | {r['Student ID (900#)']} | {r['Email']} | {title}"
        sid, note = resolver.resolve(r["Student ID (900#)"], r["Email"])
        ts = parse_datetime(r["Start time"])
        wid = workshops.get((title, ts[:10])) if ts else None

        problem = None
        if sid is None: problem = note
        elif ts is None: problem = f"bad timestamp '{r['Start time']}'"
        elif wid is None: problem = f"no workshop '{title}' on {ts[:10]}"
        if problem:
            log(conn, src, i, raw, "REJECTED", problem); stats["rejected"] += 1
            continue
        try:
            conn.execute(
                """INSERT INTO workshop_attendance (workshop_id, student_id, check_in_method, check_in_time)
                   VALUES (?, ?, 'Form', ?)""", (wid, sid, ts))
        except sqlite3.IntegrityError:
            log(conn, src, i, raw, "REJECTED", "duplicate form submission (already checked in)")
            stats["rejected"] += 1
            continue
        if note:
            log(conn, src, i, raw, "CORRECTED", note)
        stats["loaded"] += 1
    return stats


def build(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())
    results = {}
    with conn:                       # one transaction: all reference data or none
        load_reference(conn)
    resolver = StudentResolver(conn)
    for name, fn in [("WCOnline tutoring", import_tutoring),
                     ("EAB Navigate coaching", import_coaching),
                     ("Microsoft Forms workshops", import_workshops)]:
        with conn:                   # each source imports atomically
            results[name] = fn(conn, resolver)
    conn.close()
    return results


if __name__ == "__main__":
    results = build()
    print(f"Built {DB_PATH}")
    for name, s in results.items():
        print(f"  {name:28s} loaded {s['loaded']:4d}   rejected {s['rejected']:3d}")
