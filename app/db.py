"""Database connection helpers. Every query in the app goes through here with
parameterized SQL (? or :name placeholders), never string-built SQL."""
import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "student_success.db"


def get_conn(db_path=DB_PATH):
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Run: python scripts/generate_data.py && python scripts/init_db.py")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query_df(conn, sql, params=None):
    return pd.read_sql_query(sql, conn, params=params or {})


# ---------- lookups for filters ----------
def terms(conn):
    return [(r["term_code"], r["term_name"]) for r in
            conn.execute("SELECT term_code, term_name FROM terms ORDER BY term_code DESC")]


def subjects(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT subject_code FROM courses ORDER BY 1")]


def courses(conn):
    return [(r["course_id"], f"{r['subject_code']} {r['course_number']} - {r['title']}") for r in
            conn.execute("SELECT course_id, subject_code, course_number, title FROM courses ORDER BY 2, 3")]


def workshops(conn, term_code=None):
    return [(r["workshop_id"], f"{r['workshop_date']}  {r['title']}") for r in conn.execute(
        """SELECT workshop_id, workshop_date, title FROM workshops
           WHERE (:term IS NULL OR term_code = :term) ORDER BY workshop_date DESC""", {"term": term_code})]
