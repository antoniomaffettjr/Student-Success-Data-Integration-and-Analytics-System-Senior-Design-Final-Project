"""Integration tests: reports and card workflow against a freshly built test database.
Run:  python -m pytest -v
(The test database is built in a temp folder, so data/student_success.db is never modified.)
"""
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from app import db, reports  # noqa: E402
from app import identification as idf  # noqa: E402
import init_db  # noqa: E402

SPRING, FALL = "202601", "202608"


@pytest.fixture()
def conn(tmp_path):
    path = tmp_path / "test.db"
    init_db.build(path)
    c = db.get_conn(path)
    yield c
    c.close()


def one(conn, sql, params=()):
    return conn.execute(sql, params).fetchone()[0]


def active_card(conn):
    return one(conn, "SELECT card_uid FROM id_cards WHERE status = 'ACTIVE' ORDER BY card_uid LIMIT 1")


# ---------------- import / integrity ----------------
def test_import_has_no_orphans_or_duplicates(conn):
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert one(conn, """SELECT COUNT(*) FROM (SELECT source_record_id FROM tutoring_sessions
                        GROUP BY source_record_id HAVING COUNT(*) > 1)""") == 0


def test_bad_source_rows_are_rejected_not_loaded(conn):
    assert one(conn, "SELECT COUNT(*) FROM tutoring_sessions t JOIN courses c USING(course_id) "
                     "WHERE c.subject_code = 'HIST'") == 0
    reasons = [r[0] for r in conn.execute("SELECT reason FROM import_log WHERE action = 'REJECTED'")]
    assert any("outside every term" in r for r in reasons)          # edge case: summer date
    assert any("unknown course" in r for r in reasons)
    assert any("no matching student" in r for r in reasons)


# ---------------- reports: compare to independent counts ----------------
def test_report1_sessions_match_raw_table(conn):
    df = reports.tutoring_by_course(conn, SPRING)
    assert df["sessions"].sum() == one(conn, "SELECT COUNT(*) FROM tutoring_sessions WHERE term_code = ?", (SPRING,))
    assert (df["pct_enrolled_tutored"] <= 100).all()


def test_report2_unique_tutoring_students(conn):
    df = reports.participation_by_service(conn, FALL).set_index("service")
    expected = one(conn, "SELECT COUNT(DISTINCT student_id) FROM tutoring_sessions WHERE term_code = ?", (FALL,))
    assert df.loc["Tutoring", "unique_students"] == expected


def test_report3_min_services_filter(conn):
    df = reports.multi_service_students(conn, None, 3)
    assert len(df) > 0 and (df["services_used"] == 3).all()


def test_report4_buckets_cover_every_enrollment(conn):
    df = reports.tutoring_frequency(conn, SPRING)
    total = one(conn, "SELECT COUNT(*) FROM enrollments JOIN sections USING(section_id) WHERE term_code = ?",
                (SPRING,))
    assert df["enrollments"].sum() == total
    assert abs(df["pct_of_enrollments"].sum() - 100) < 0.5


def test_report5_percentages_and_unposted_term(conn):
    df = reports.grade_patterns(conn, SPRING)
    assert ((df["pct_improved"] + df["pct_same"] + df["pct_declined"] - 100).abs() < 0.5).all()
    assert reports.grade_patterns(conn, FALL).empty      # Fall finals not posted yet


# ---------------- identification workflow ----------------
def test_card_valid_lowercase_and_spaced(conn):
    uid = active_card(conn)
    spaced = " ".join(uid[i:i + 2] for i in range(0, 8, 2)).lower()
    student, _ = idf.lookup_card(conn, spaced)
    assert student is not None


@pytest.mark.parametrize("raw,expected", [("", "Invalid"), ("XYZ", "Invalid"), ("00000000", "not recognized")])
def test_card_invalid_or_unknown(conn, raw, expected):
    student, msg = idf.lookup_card(conn, raw)
    assert student is None and expected in msg


def test_lost_card_is_refused(conn):
    lost = one(conn, "SELECT card_uid FROM id_cards WHERE status = 'LOST' LIMIT 1")
    student, msg = idf.lookup_card(conn, lost)
    assert student is None and "LOST" in msg


def test_checkin_inserts_once_then_blocks_duplicate(conn):
    uid = active_card(conn)
    sid = one(conn, "SELECT student_id FROM id_cards WHERE card_uid = ?", (uid,))
    wid = one(conn, """SELECT workshop_id FROM workshops WHERE workshop_id NOT IN
                       (SELECT workshop_id FROM workshop_attendance WHERE student_id = ?) LIMIT 1""", (sid,))
    before = one(conn, "SELECT COUNT(*) FROM workshop_attendance")
    ok, _ = idf.record_workshop_attendance(conn, uid, wid, now=datetime(2026, 12, 3, 12, 0))
    assert ok and one(conn, "SELECT COUNT(*) FROM workshop_attendance") == before + 1
    ok2, msg = idf.record_workshop_attendance(conn, uid, wid)
    assert not ok2 and "already checked in" in msg
    assert one(conn, "SELECT COUNT(*) FROM workshop_attendance") == before + 1


def test_report_lost_updates_status(conn):
    uid = active_card(conn)
    ok, _ = idf.report_card_lost(conn, uid)
    assert ok and one(conn, "SELECT status FROM id_cards WHERE card_uid = ?", (uid,)) == "LOST"
    assert idf.lookup_card(conn, uid)[0] is None
    assert idf.report_card_lost(conn, uid)[0] is False   # second time: nothing to change
