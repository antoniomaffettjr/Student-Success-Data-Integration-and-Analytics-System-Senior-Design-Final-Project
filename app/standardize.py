"""
Data-standardization rules for the Student Success integration.

Each source system records the same facts differently. These pure functions
convert raw export values into ONE convention before anything is stored:

  Student ID   9 digits, starts with 900          "900-12-3456" -> "900123456"
  Course       Banner SUBJ + 4-digit number       "math1111", "Math 1111 - College Algebra" -> ("MATH", "1111")
  Term         Banner 6-digit code from the date  2026-09-15 -> "202608"
  Dates        ISO 8601 (YYYY-MM-DD)              "09/15/2026" -> "2026-09-15"
  Status       Completed | No-Show | Cancelled    "NO-SHOW", "no show" -> "No-Show"
  Modality     In-Person | Online                 "Tutoring Center" -> "In-Person"

Functions return None when a value cannot be standardized safely; the caller
logs the row instead of guessing.
"""
import re
from datetime import datetime

_COURSE_RE = re.compile(r"^\s*([A-Za-z]{2,4})\s*-?\s*(\d{4})\b")


def normalize_student_id(raw):
    """Return a 9-digit 900-prefixed ID, or None.

    Separators and whitespace are removed. Partial IDs (e.g. 6 digits typed
    without the 900 prefix) are NOT completed automatically, because guessing
    could attach a record to the wrong student; the caller falls back to email.
    """
    if raw is None:
        return None
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 9 and digits.startswith("900"):
        return digits
    return None


def normalize_email(raw):
    if raw is None:
        return None
    email = str(raw).strip().lower()
    return email if re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email) else None


def normalize_course(raw):
    """Return (SUBJECT, NUMBER) like ('MATH', '1111'), or None."""
    if raw is None:
        return None
    m = _COURSE_RE.match(str(raw))
    if not m:
        return None
    return m.group(1).upper(), m.group(2)


def parse_date(raw, formats=("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M")):
    """Return an ISO date string (YYYY-MM-DD), or None."""
    if raw is None or str(raw).strip() == "":
        return None
    text = str(raw).strip()
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_datetime(raw, formats=("%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S")):
    """Return an ISO datetime string (YYYY-MM-DD HH:MM:SS), or None."""
    if raw is None or str(raw).strip() == "":
        return None
    for fmt in formats:
        try:
            return datetime.strptime(str(raw).strip(), fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None


def term_for_date(iso_date, terms):
    """terms: iterable of (term_code, start_date, end_date) ISO strings.
    Return the term_code containing the date, or None (e.g. summer break)."""
    if iso_date is None:
        return None
    for code, start, end in terms:
        if start <= iso_date <= end:
            return code
    return None


def parse_minutes(raw):
    """'60', '60 min', ' 45 ' -> int; blank or nonsense -> None."""
    if raw is None:
        return None
    m = re.search(r"\d+", str(raw))
    return int(m.group()) if m else None


def normalize_status(raw):
    key = re.sub(r"[^a-z]", "", str(raw or "").lower())
    return {
        "completed": "Completed",
        "noshow": "No-Show",
        "cancelled": "Cancelled",
        "canceled": "Cancelled",
    }.get(key)


def normalize_modality(raw):
    key = str(raw or "").strip().lower()
    if key in ("online", "virtual", "zoom"):
        return "Online"
    if key in ("in person", "in-person", "tutoring center", "on campus"):
        return "In-Person"
    return None
