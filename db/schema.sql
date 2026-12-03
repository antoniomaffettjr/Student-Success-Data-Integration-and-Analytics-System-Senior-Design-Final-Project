-- Student Success Data Integration and Analytics System
-- SQLite schema (CCIS 493, Fall 2026)
-- All data in this database is FICTIONAL.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS import_log;
DROP TABLE IF EXISTS workshop_attendance;
DROP TABLE IF EXISTS workshops;
DROP TABLE IF EXISTS coaching_appointments;
DROP TABLE IF EXISTS tutoring_sessions;
DROP TABLE IF EXISTS enrollments;
DROP TABLE IF EXISTS sections;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS id_cards;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS terms;

-- Banner-style term: 6-digit code YYYYMM (e.g. 202601 = Spring 2026, 202608 = Fall 2026)
CREATE TABLE terms (
    term_code   TEXT PRIMARY KEY CHECK (length(term_code) = 6 AND term_code GLOB '[0-9]*'),
    term_name   TEXT NOT NULL UNIQUE,
    start_date  TEXT NOT NULL,   -- ISO YYYY-MM-DD
    end_date    TEXT NOT NULL,
    CHECK (start_date < end_date)
);

-- One row per student. student_id is the stable identifier used to link every source system.
-- Fictional Banner-style ID: 9 digits starting with 900.
CREATE TABLE students (
    student_id      TEXT PRIMARY KEY CHECK (length(student_id) = 9 AND student_id GLOB '900[0-9][0-9][0-9][0-9][0-9][0-9]'),
    first_name      TEXT NOT NULL,
    last_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE CHECK (email LIKE '%@%'),
    classification  TEXT NOT NULL CHECK (classification IN ('Freshman','Sophomore','Junior','Senior'))
);

-- Fictional RFID/NFC card. A student can have several cards over time (lost/replaced),
-- but only ACTIVE cards are accepted by the scan workflow.
CREATE TABLE id_cards (
    card_uid     TEXT PRIMARY KEY CHECK (length(card_uid) = 8),   -- 8 hex chars, like a MIFARE UID
    student_id   TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    status       TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','LOST','INACTIVE')),
    issued_date  TEXT NOT NULL
);

-- Catalog course (Banner: subject code + course number), independent of term.
CREATE TABLE courses (
    course_id       INTEGER PRIMARY KEY,
    subject_code    TEXT NOT NULL CHECK (subject_code = upper(subject_code) AND length(subject_code) BETWEEN 2 AND 4),
    course_number   TEXT NOT NULL CHECK (length(course_number) = 4 AND course_number GLOB '[0-9][0-9][0-9][0-9]'),
    title           TEXT NOT NULL,
    credit_hours    INTEGER NOT NULL CHECK (credit_hours BETWEEN 1 AND 6),
    UNIQUE (subject_code, course_number)
);

-- Section = a specific offering of a course in a term. CRN is unique within a term.
CREATE TABLE sections (
    section_id      INTEGER PRIMARY KEY,
    crn             TEXT NOT NULL CHECK (length(crn) = 5),
    term_code       TEXT NOT NULL REFERENCES terms(term_code),
    course_id       INTEGER NOT NULL REFERENCES courses(course_id),
    section_number  TEXT NOT NULL,
    instructor      TEXT NOT NULL,
    UNIQUE (term_code, crn),
    UNIQUE (term_code, course_id, section_number)
);

-- Student enrolled in a section, with fictional midterm and final grades.
CREATE TABLE enrollments (
    enrollment_id   INTEGER PRIMARY KEY,
    student_id      TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    section_id      INTEGER NOT NULL REFERENCES sections(section_id),
    midterm_grade   TEXT CHECK (midterm_grade IN ('A','B','C','D','F')),
    final_grade     TEXT CHECK (final_grade IN ('A','B','C','D','F','W')),
    UNIQUE (student_id, section_id)
);

-- Tutoring visit (source: WCOnline export). Tutors record the course, not the section,
-- so a session links to the catalog course + term.
CREATE TABLE tutoring_sessions (
    session_id        INTEGER PRIMARY KEY,
    student_id        TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    course_id         INTEGER NOT NULL REFERENCES courses(course_id),
    term_code         TEXT NOT NULL REFERENCES terms(term_code),
    session_date      TEXT NOT NULL,
    duration_minutes  INTEGER NOT NULL CHECK (duration_minutes BETWEEN 5 AND 240),
    modality          TEXT NOT NULL CHECK (modality IN ('In-Person','Online')),
    source_system     TEXT NOT NULL,
    source_record_id  TEXT NOT NULL,
    UNIQUE (source_system, source_record_id)       -- re-running the import never duplicates rows
);

-- Success-coaching appointment (source: EAB Navigate export).
CREATE TABLE coaching_appointments (
    appointment_id    INTEGER PRIMARY KEY,
    student_id        TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    term_code         TEXT NOT NULL REFERENCES terms(term_code),
    appointment_date  TEXT NOT NULL,
    coach_name        TEXT NOT NULL,
    reason            TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('Completed','No-Show','Cancelled')),
    source_system     TEXT NOT NULL,
    source_record_id  TEXT NOT NULL,
    UNIQUE (source_system, source_record_id)
);

CREATE TABLE workshops (
    workshop_id     INTEGER PRIMARY KEY,
    title           TEXT NOT NULL,
    term_code       TEXT NOT NULL REFERENCES terms(term_code),
    workshop_date   TEXT NOT NULL,
    topic           TEXT NOT NULL,
    location        TEXT NOT NULL,
    UNIQUE (title, workshop_date)
);

-- Workshop check-in (source: Microsoft Forms export OR a card scan in the app).
CREATE TABLE workshop_attendance (
    attendance_id    INTEGER PRIMARY KEY,
    workshop_id      INTEGER NOT NULL REFERENCES workshops(workshop_id) ON DELETE CASCADE,
    student_id       TEXT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    check_in_method  TEXT NOT NULL CHECK (check_in_method IN ('Form','Card Scan','Manual')),
    check_in_time    TEXT NOT NULL,
    UNIQUE (workshop_id, student_id)                 -- a student checks in once per workshop
);

-- Rows that could not be imported, and why. Used to demonstrate data standardization.
CREATE TABLE import_log (
    log_id         INTEGER PRIMARY KEY,
    source_system  TEXT NOT NULL,
    source_row     INTEGER NOT NULL,
    raw_value      TEXT,
    action         TEXT NOT NULL CHECK (action IN ('CORRECTED','REJECTED')),
    reason         TEXT NOT NULL,
    logged_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Indexes for the report queries
CREATE INDEX idx_tutoring_student  ON tutoring_sessions(student_id);
CREATE INDEX idx_tutoring_course   ON tutoring_sessions(course_id, term_code);
CREATE INDEX idx_coaching_student  ON coaching_appointments(student_id);
CREATE INDEX idx_attendance_student ON workshop_attendance(student_id);
CREATE INDEX idx_enroll_section    ON enrollments(section_id);
