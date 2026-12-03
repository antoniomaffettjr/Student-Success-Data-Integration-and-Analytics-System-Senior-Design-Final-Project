"""
Student Success Data Integration and Analytics System
Run:  streamlit run streamlit_app.py
All data is fictional.
"""
import streamlit as st

from app import db, reports
from app import identification as idf

st.set_page_config(page_title="Student Success Analytics", page_icon="📊", layout="wide")

try:
    conn = db.get_conn()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

def nice(name):
    """'unique_students' -> 'Unique students' for table headers and chart axes."""
    return name.replace("_", " ").capitalize()


def bar(df, x, y, horizontal=False):
    """Bar chart with readable axis titles. Horizontal bars keep long course labels readable."""
    st.bar_chart(df.rename(columns=nice), x=nice(x), y=nice(y), horizontal=horizontal)


TERMS = db.terms(conn)                       # [(code, name), ...]
TERM_LABELS = {"All terms": None, **{name: code for code, name in TERMS}}

st.sidebar.title("Student Success")
st.sidebar.caption("Office of Student Success · fictional data")
page = st.sidebar.radio("Go to", ["Dashboard", "Reports", "Card Scan", "Data Quality"])
term_label = st.sidebar.selectbox("Term", list(TERM_LABELS), index=1)
term = TERM_LABELS[term_label]
st.sidebar.divider()
st.sidebar.caption("Reports show associations between service use and grades, "
                   "not proof that a service caused a change.")


# =============================================================== Dashboard
if page == "Dashboard":
    st.title("Student Success Dashboard")
    st.caption(f"Showing: {term_label}")

    part = reports.participation_by_service(conn, term)
    multi = reports.multi_service_students(conn, term, min_services=0)

    cols = st.columns(4)
    cols[0].metric("Enrolled students", len(multi))
    cols[0].caption("with at least one course this term")
    for col, (_, row) in zip(cols[1:], part.iterrows()):
        col.metric(f"{row['service'].replace('Success ', '')} users", int(row["unique_students"]))
        col.caption(f"{row['pct_of_enrolled_students']}% of enrolled students")

    left, right = st.columns(2)
    with left:
        st.subheader("Students using each service")
        bar(part, "service", "unique_students")
    with right:
        st.subheader("Tutoring sessions by course")
        subject = st.selectbox("Subject", ["All"] + db.subjects(conn))
        by_course = reports.tutoring_by_course(conn, term, None if subject == "All" else subject)
        bar(by_course, "course", "sessions", horizontal=True)

    st.subheader("Average grade change (midterm → final) by tutoring frequency")
    grades = reports.grade_patterns(conn, term)
    if grades.empty:
        st.info("No final grades are posted for this term yet. Choose Spring 2026 or All terms in the sidebar.")
    else:
        bar(grades, "frequency", "avg_change")
        st.caption("Grade points: A=4, B=3, C=2, D=1, F=0. Withdrawals (W) are excluded from averages. "
                   "This shows an association only; students who seek tutoring may differ in other ways.")

    st.subheader("How many services do students use?")
    dist = multi.groupby("services_used").size().reset_index(name="students")
    dist["services_used"] = dist["services_used"].astype(str) + " service(s)"
    bar(dist, "services_used", "students")


# =============================================================== Reports
elif page == "Reports":
    st.title("Reports")
    name = st.selectbox("Choose a report", list(reports.REPORTS))
    fn, sql = reports.REPORTS[name]

    if name.startswith("1"):
        subject = st.selectbox("Subject", ["All"] + db.subjects(conn))
        df = fn(conn, term, None if subject == "All" else subject)
    elif name.startswith("2"):
        df = fn(conn, term)
    elif name.startswith("3"):
        min_s = st.slider("Minimum number of services used", 1, 3, 2)
        df = fn(conn, term, min_s)
    else:
        course_opts = {"All courses": None, **{label: cid for cid, label in db.courses(conn)}}
        course = course_opts[st.selectbox("Course", list(course_opts))]
        df = fn(conn, term, course)

    st.caption(f"{len(df)} row(s) · {term_label}")
    if df.empty:
        if name.startswith("5"):
            st.info("No final grades are posted for this selection yet. Fall 2026 finals post after Dec 11.")
        else:
            st.info("No records match these filters.")
    else:
        st.dataframe(df.rename(columns=nice), hide_index=True)
        chart_cols = {"1": ("course", "students_tutored"), "2": ("service", "unique_students"),
                      "3": ("student", "services_used"), "4": ("frequency", "enrollments"),
                      "5": ("frequency", "avg_change")}
        x, y = chart_cols[name[0]]
        if not name.startswith("3"):
            bar(df, x, y, horizontal=name.startswith("1"))
        st.download_button("Download CSV", df.to_csv(index=False),
                           file_name=f"report_{name[0]}_{term or 'all'}.csv", mime="text/csv")
    with st.expander("Show the SQL behind this report"):
        st.code(sql.strip(), language="sql")


# =============================================================== Card Scan
elif page == "Card Scan":
    st.title("Card Scan (simulated RFID/NFC)")
    st.write("Scan a card or type its 8-character ID. A USB NFC reader in keyboard mode "
             "types the ID into this box the same way.")

    action = st.radio("Action", ["View participation summary", "Check in to a workshop", "Report card lost"],
                      horizontal=True)
    workshop_id = None
    if action == "Check in to a workshop":
        ws = db.workshops(conn, term)
        if not ws:
            st.warning("No workshops for this term.")
        else:
            labels = {label: wid for wid, label in ws}
            workshop_id = labels[st.selectbox("Workshop", list(labels))]

    with st.form("scan", clear_on_submit=True):
        raw_uid = st.text_input("Card ID", placeholder="e.g. 81677077")
        submitted = st.form_submit_button("Scan")

    if submitted:
        if not raw_uid.strip():
            st.error("Please scan or enter a card ID.")
        elif action == "View participation summary":
            student, msg = idf.lookup_card(conn, raw_uid)
            if student is None:
                st.error(msg)
            else:
                st.success(msg)
                summary, courses = idf.participation_summary(conn, student["student_id"], term)
                c = st.columns(4)
                c[0].metric("Tutoring sessions", summary["tutoring_sessions"])
                c[0].caption(f"{summary['tutoring_minutes']} minutes total")
                c[1].metric("Coaching (completed)", summary["coaching_completed"])
                c[1].caption(f"{summary['coaching_no_shows']} no-shows")
                c[2].metric("Workshops attended", summary["workshops_attended"])
                c[3].metric("Classification", student["classification"])
                st.subheader("Courses")
                st.dataframe([{nice(k): v for k, v in r.items()} for r in courses], hide_index=True)
        elif action == "Check in to a workshop":
            if workshop_id is None:
                st.error("Choose a workshop first.")
            else:
                ok, msg = idf.record_workshop_attendance(conn, raw_uid, workshop_id)
                (st.success if ok else st.warning)(msg)
        else:
            ok, msg = idf.report_card_lost(conn, raw_uid)
            (st.success if ok else st.error)(msg)

    with st.expander("Sample cards for testing (fictional)"):
        st.dataframe(db.query_df(conn, """
            SELECT c.card_uid, c.status, s.first_name || ' ' || s.last_name AS student, s.student_id
            FROM id_cards c JOIN students s ON s.student_id = c.student_id
            ORDER BY c.status DESC, s.last_name LIMIT 12"""), hide_index=True)


# =============================================================== Data Quality
else:
    st.title("Data Quality and Standardization")
    st.markdown("""
Each source system records the same facts differently. Before loading, every row is converted to one standard:

| Field | Standard | Examples fixed |
|---|---|---|
| Student ID | 9 digits starting with 900 | `900-12-3456` → `900123456`; missing ID matched by email |
| Course | Banner subject + number | `math1111`, `Math 1111 - College Algebra` → `MATH 1111` |
| Term | Banner 6-digit code from the date | 2026-09-15 → `202608` (Fall 2026) |
| Dates | ISO `YYYY-MM-DD` | `09/15/2026` → `2026-09-15` |
| Status | Completed / No-Show / Cancelled | `NO-SHOW`, `no show` → `No-Show` |

Partial IDs such as `123456` are **never** completed by guessing. The row is matched by email or rejected.
""")
    counts = db.query_df(conn, """
        SELECT source_system, action, COUNT(*) AS rows FROM import_log
        GROUP BY source_system, action ORDER BY source_system, action""")
    loaded = db.query_df(conn, """
        SELECT 'WCOnline' AS source_system, COUNT(*) AS loaded FROM tutoring_sessions
        UNION ALL SELECT 'EAB Navigate', COUNT(*) FROM coaching_appointments
        UNION ALL SELECT 'Microsoft Forms', COUNT(*) FROM workshop_attendance WHERE check_in_method = 'Form'""")
    a, b = st.columns(2)
    a.subheader("Rows loaded");   a.dataframe(loaded, hide_index=True)
    b.subheader("Rows corrected or rejected"); b.dataframe(counts, hide_index=True)

    action = st.selectbox("Show", ["REJECTED", "CORRECTED"])
    source = st.selectbox("Source", ["All", "WCOnline", "EAB Navigate", "Microsoft Forms"])
    st.dataframe(db.query_df(conn, """
        SELECT source_system, source_row, raw_value, reason FROM import_log
        WHERE action = :action AND (:source IS NULL OR source_system = :source)
        ORDER BY source_system, source_row""",
        {"action": action, "source": None if source == "All" else source}), hide_index=True)

conn.close()
