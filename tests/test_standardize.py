"""Unit tests for the data-standardization rules.  Run:  python -m pytest -v"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.standardize import (normalize_course, normalize_modality, normalize_status,  # noqa: E402
                             normalize_student_id, parse_date, parse_minutes, term_for_date)

TERMS = [("202601", "2026-01-12", "2026-05-08"), ("202608", "2026-08-17", "2026-12-11")]


def test_student_id_formats():
    assert normalize_student_id("900123456") == "900123456"
    assert normalize_student_id("900-12-3456") == "900123456"
    assert normalize_student_id("  900123456 ") == "900123456"


def test_student_id_rejects_partial_or_missing():
    assert normalize_student_id("123456") is None        # no 900 prefix: never guessed
    assert normalize_student_id("90012345") is None      # 8 digits (typo)
    assert normalize_student_id("") is None
    assert normalize_student_id(None) is None


def test_course_variants_map_to_banner_code():
    for raw in ["MATH 1111", "math1111", "MATH-1111", "Math 1111 - College Algebra"]:
        assert normalize_course(raw) == ("MATH", "1111")
    assert normalize_course("College Algebra") is None


def test_dates_and_terms():
    assert parse_date("09/15/2026") == "2026-09-15"
    assert parse_date("2026-09-15 10:30") == "2026-09-15"
    assert parse_date("15/09/2026") is None
    assert term_for_date("2026-09-15", TERMS) == "202608"
    assert term_for_date("2026-02-01", TERMS) == "202601"
    assert term_for_date("2026-07-04", TERMS) is None    # edge case: summer break


def test_status_modality_minutes():
    assert normalize_status("NO-SHOW") == "No-Show"
    assert normalize_status("no show") == "No-Show"
    assert normalize_status("Canceled") == "Cancelled"
    assert normalize_status("Rescheduled") is None
    assert normalize_modality("Tutoring Center") == "In-Person"
    assert normalize_modality("online") == "Online"
    assert parse_minutes("60 min") == 60
    assert parse_minutes("") is None
