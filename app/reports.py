"""The five required SQL reports.

Each function takes optional filters. A filter of None means "all".
Pattern used everywhere:  (:term IS NULL OR x.term_code = :term)
keeps one parameterized query instead of building SQL strings.

Grades are converted to points (A=4 ... F=0) only to summarize patterns.
These reports describe ASSOCIATIONS between service use and grades; they do
not show that a service caused a grade change.
"""
from app.db import query_df

GRADE_POINTS = "CASE {g} WHEN 'A' THEN 4 WHEN 'B' THEN 3 WHEN 'C' THEN 2 WHEN 'D' THEN 1 WHEN 'F' THEN 0 END"

# Tutoring visits per enrollment (student + course + term), reused by reports 4 and 5.
_VISITS_CTE = """
visits AS (
    SELECT e.enrollment_id, e.student_id, s.course_id, s.term_code,
           e.midterm_grade, e.final_grade,
           (SELECT COUNT(*) FROM tutoring_sessions t
             WHERE t.student_id = e.student_id
               AND t.course_id  = s.course_id
               AND t.term_code  = s.term_code) AS tutoring_visits
    FROM enrollments e
    JOIN sections s ON s.section_id = e.section_id
    WHERE (:term IS NULL OR s.term_code = :term)
      AND (:course IS NULL OR s.course_id = :course)
),
bucketed AS (
    SELECT *, CASE WHEN tutoring_visits = 0 THEN '0 visits'
                   WHEN tutoring_visits = 1 THEN '1 visit'
                   WHEN tutoring_visits BETWEEN 2 AND 3 THEN '2-3 visits'
                   ELSE '4+ visits' END AS frequency,
              CASE WHEN tutoring_visits = 0 THEN 0
                   WHEN tutoring_visits = 1 THEN 1
                   WHEN tutoring_visits BETWEEN 2 AND 3 THEN 2
                   ELSE 3 END AS frequency_order
    FROM visits
)"""


# 1 ------------------------------------------------------------------------------
TUTORING_BY_COURSE = """
WITH enrolled AS (
    SELECT s.course_id, s.term_code, COUNT(*) AS enrolled
    FROM enrollments e JOIN sections s ON s.section_id = e.section_id
    GROUP BY s.course_id, s.term_code
),
tutoring AS (
    SELECT course_id, term_code,
           COUNT(*)                   AS sessions,
           COUNT(DISTINCT student_id) AS students_tutored,
           SUM(duration_minutes)      AS minutes
    FROM tutoring_sessions
    GROUP BY course_id, term_code
)
SELECT c.subject_code || ' ' || c.course_number AS course,
       c.title,
       t.term_name                                 AS term,
       en.enrolled,
       COALESCE(tu.students_tutored, 0)            AS students_tutored,
       ROUND(100.0 * COALESCE(tu.students_tutored, 0) / en.enrolled, 1) AS pct_enrolled_tutored,
       COALESCE(tu.sessions, 0)                    AS sessions,
       ROUND(COALESCE(tu.minutes, 0) / 60.0, 1)    AS tutoring_hours
FROM enrolled en
JOIN courses c ON c.course_id = en.course_id
JOIN terms   t ON t.term_code = en.term_code
LEFT JOIN tutoring tu ON tu.course_id = en.course_id AND tu.term_code = en.term_code
WHERE (:term IS NULL OR en.term_code = :term)
  AND (:subject IS NULL OR c.subject_code = :subject)
ORDER BY sessions DESC, course
"""


def tutoring_by_course(conn, term=None, subject=None):
    return query_df(conn, TUTORING_BY_COURSE, {"term": term, "subject": subject})


# 2 ------------------------------------------------------------------------------
PARTICIPATION_BY_SERVICE = """
WITH population AS (
    SELECT COUNT(DISTINCT e.student_id) AS n
    FROM enrollments e JOIN sections s ON s.section_id = e.section_id
    WHERE (:term IS NULL OR s.term_code = :term)
),
usage AS (
    SELECT 'Tutoring' AS service, COUNT(DISTINCT student_id) AS unique_students, COUNT(*) AS total_contacts
    FROM tutoring_sessions WHERE (:term IS NULL OR term_code = :term)
    UNION ALL
    SELECT 'Success Coaching', COUNT(DISTINCT student_id), COUNT(*)
    FROM coaching_appointments
    WHERE status = 'Completed' AND (:term IS NULL OR term_code = :term)
    UNION ALL
    SELECT 'Workshops', COUNT(DISTINCT wa.student_id), COUNT(*)
    FROM workshop_attendance wa JOIN workshops w ON w.workshop_id = wa.workshop_id
    WHERE (:term IS NULL OR w.term_code = :term)
)
SELECT u.service, u.unique_students, u.total_contacts,
       ROUND(100.0 * u.unique_students / p.n, 1) AS pct_of_enrolled_students,
       ROUND(1.0 * u.total_contacts / NULLIF(u.unique_students, 0), 1) AS contacts_per_student
FROM usage u CROSS JOIN population p
ORDER BY u.unique_students DESC
"""


def participation_by_service(conn, term=None):
    return query_df(conn, PARTICIPATION_BY_SERVICE, {"term": term})


# 3 ------------------------------------------------------------------------------
MULTI_SERVICE = """
WITH roster AS (
    SELECT DISTINCT e.student_id
    FROM enrollments e JOIN sections s ON s.section_id = e.section_id
    WHERE (:term IS NULL OR s.term_code = :term)
),
t AS (SELECT student_id, COUNT(*) n FROM tutoring_sessions
      WHERE (:term IS NULL OR term_code = :term) GROUP BY student_id),
c AS (SELECT student_id, COUNT(*) n FROM coaching_appointments
      WHERE status = 'Completed' AND (:term IS NULL OR term_code = :term) GROUP BY student_id),
w AS (SELECT wa.student_id, COUNT(*) n FROM workshop_attendance wa
      JOIN workshops ws ON ws.workshop_id = wa.workshop_id
      WHERE (:term IS NULL OR ws.term_code = :term) GROUP BY wa.student_id)
SELECT st.student_id,
       st.last_name || ', ' || st.first_name AS student,
       st.classification,
       COALESCE(t.n, 0) AS tutoring_sessions,
       COALESCE(c.n, 0) AS coaching_completed,
       COALESCE(w.n, 0) AS workshops_attended,
       (t.n IS NOT NULL) + (c.n IS NOT NULL) + (w.n IS NOT NULL) AS services_used
FROM roster r
JOIN students st ON st.student_id = r.student_id
LEFT JOIN t ON t.student_id = r.student_id
LEFT JOIN c ON c.student_id = r.student_id
LEFT JOIN w ON w.student_id = r.student_id
WHERE (t.n IS NOT NULL) + (c.n IS NOT NULL) + (w.n IS NOT NULL) >= :min_services
ORDER BY services_used DESC, student
"""


def multi_service_students(conn, term=None, min_services=2):
    return query_df(conn, MULTI_SERVICE, {"term": term, "min_services": min_services})


# 4 ------------------------------------------------------------------------------
TUTORING_FREQUENCY = f"""
WITH {_VISITS_CTE}
SELECT frequency,
       COUNT(*)                   AS enrollments,
       COUNT(DISTINCT student_id) AS students,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_enrollments,
       SUM(tutoring_visits)       AS total_visits
FROM bucketed
GROUP BY frequency, frequency_order
ORDER BY frequency_order
"""


def tutoring_frequency(conn, term=None, course=None):
    return query_df(conn, TUTORING_FREQUENCY, {"term": term, "course": course})


# 5 ------------------------------------------------------------------------------
GRADE_PATTERNS = f"""
WITH {_VISITS_CTE},
graded AS (
    SELECT frequency, frequency_order, final_grade,
           {GRADE_POINTS.format(g='midterm_grade')} AS mid_pts,
           {GRADE_POINTS.format(g='final_grade')}   AS fin_pts
    FROM bucketed
    WHERE midterm_grade IS NOT NULL AND final_grade IS NOT NULL
)
SELECT frequency,
       COUNT(fin_pts)                                        AS graded_enrollments,  -- excludes W
       ROUND(AVG(CASE WHEN fin_pts IS NOT NULL THEN mid_pts END), 2) AS avg_midterm_points,
       ROUND(AVG(fin_pts), 2)                                AS avg_final_points,
       ROUND(AVG(fin_pts - mid_pts), 2)                      AS avg_change,
       ROUND(100.0 * SUM(fin_pts > mid_pts) / NULLIF(COUNT(fin_pts), 0), 1) AS pct_improved,
       ROUND(100.0 * SUM(fin_pts = mid_pts) / NULLIF(COUNT(fin_pts), 0), 1) AS pct_same,
       ROUND(100.0 * SUM(fin_pts < mid_pts) / NULLIF(COUNT(fin_pts), 0), 1) AS pct_declined,
       SUM(final_grade = 'W')                                AS withdrawals
FROM graded
GROUP BY frequency, frequency_order
ORDER BY frequency_order
"""


def grade_patterns(conn, term=None, course=None):
    return query_df(conn, GRADE_PATTERNS, {"term": term, "course": course})


REPORTS = {
    "1. Tutoring by course": (tutoring_by_course, TUTORING_BY_COURSE),
    "2. Participation by service type": (participation_by_service, PARTICIPATION_BY_SERVICE),
    "3. Students using multiple services": (multi_service_students, MULTI_SERVICE),
    "4. Tutoring frequency": (tutoring_frequency, TUTORING_FREQUENCY),
    "5. Midterm-to-final grade patterns": (grade_patterns, GRADE_PATTERNS),
}
