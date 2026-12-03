"""
Generate FICTIONAL source data for the Student Success project.

Outputs (in data/raw/):
  Clean "Banner-style" reference files:
    banner_students.csv, banner_courses.csv, banner_sections.csv,
    banner_enrollments.csv, card_office_cards.csv, workshop_catalog.csv
  Three messy source-system exports (the integration challenge):
    wconline_tutoring.csv    - tutoring visits
    eab_coaching.csv         - success-coaching appointments
    msforms_workshops.csv    - workshop sign-in form responses

Every name, ID, and grade here is made up. A fixed random seed makes the
output identical every run, so the reports are reproducible.

Usage:  python scripts/generate_data.py
"""
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 493
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

TERMS = [
    # term_code, name, start, end
    ("202601", "Spring 2026", date(2026, 1, 12), date(2026, 5, 8)),
    ("202608", "Fall 2026", date(2026, 8, 17), date(2026, 12, 11)),
]

COURSES = [
    # subject, number, title, credits, difficulty (0-1, higher = harder)
    ("MATH", "1111", "College Algebra", 3, 0.55),
    ("MATH", "1113", "Precalculus", 3, 0.60),
    ("CSC", "1301", "Principles of Computer Science I", 4, 0.50),
    ("CHEM", "1111", "General Chemistry I", 4, 0.65),
    ("BIOL", "1107", "Principles of Biology I", 4, 0.45),
    ("ENGL", "1101", "English Composition I", 3, 0.25),
    ("ECON", "2105", "Principles of Macroeconomics", 3, 0.40),
    ("PSYC", "1101", "Introduction to Psychology", 3, 0.20),
]

FIRST = ["Jordan", "Aaliyah", "Marcus", "Imani", "Darius", "Kiara", "Malik", "Nia",
         "Elijah", "Zoe", "Isaiah", "Jada", "Caleb", "Amara", "Xavier", "Brianna",
         "Andre", "Simone", "Terrence", "Destiny", "Miles", "Layla", "Cameron", "Tiana",
         "Devon", "Gabrielle", "Jalen", "Maya", "Quincy", "Sasha"]
LAST = ["Washington", "Brooks", "Coleman", "Jenkins", "Harris", "Bryant", "Mitchell",
        "Reed", "Foster", "Simmons", "Patterson", "Hayes", "Graham", "Wallace", "Porter",
        "Sanders", "Hughes", "Price", "Bennett", "Ellis", "Dixon", "Tucker", "Gaines",
        "Lawson", "Pierce"]
INSTRUCTORS = ["Dr. Okafor", "Dr. Little", "Prof. Ramirez", "Dr. Chen", "Prof. Adeyemi",
               "Dr. Whitfield", "Prof. Nguyen", "Dr. Barnes"]
COACHES = ["Coach Rivers", "Coach Hamilton", "Coach Daniels"]
COACH_REASONS = ["Academic Planning", "Time Management", "Midterm Grade Concern",
                 "Financial Aid Referral", "Study Skills", "Registration Help"]

WORKSHOPS = [
    # title, term, date, topic, location
    ("Study Smarter, Not Harder", "202601", date(2026, 2, 4), "Study Skills", "Trevor Arnett 101"),
    ("Midterm Survival Kit", "202601", date(2026, 3, 2), "Test Preparation", "Online (Zoom)"),
    ("Time Management Bootcamp", "202601", date(2026, 3, 25), "Time Management", "Trevor Arnett 101"),
    ("Finals Week Game Plan", "202601", date(2026, 4, 22), "Test Preparation", "Online (Zoom)"),
    ("Welcome Back: Goal Setting", "202608", date(2026, 8, 26), "Goal Setting", "Student Center 210"),
    ("Note-Taking That Works", "202608", date(2026, 9, 16), "Study Skills", "Trevor Arnett 101"),
    ("Midterm Survival Kit", "202608", date(2026, 10, 7), "Test Preparation", "Online (Zoom)"),
    ("Beating Procrastination", "202608", date(2026, 10, 28), "Time Management", "Student Center 210"),
    ("Finals Week Game Plan", "202608", date(2026, 11, 18), "Test Preparation", "Online (Zoom)"),
]

GRADES = ["F", "D", "C", "B", "A"]


def rand_date(rng, start, end):
    return start + timedelta(days=rng.randint(0, (end - start).days))


def grade_from_score(score):
    if score >= 0.85: return "A"
    if score >= 0.70: return "B"
    if score >= 0.55: return "C"
    if score >= 0.42: return "D"
    return "F"


# ---------- messy-format helpers (simulate real export inconsistencies) ----------
def messy_student_id(rng, sid):
    r = rng.random()
    if r < 0.70: return sid
    if r < 0.82: return f"{sid[:3]}-{sid[3:5]}-{sid[5:]}"   # 900-12-3456
    if r < 0.92: return f"  {sid} "                          # stray whitespace
    return ""                                                 # missing; must match on email


def messy_course(rng, subj, num, title):
    return rng.choice([
        f"{subj} {num}", f"{subj} {num}", f"{subj.lower()}{num}",
        f"{subj}-{num}", f"{subj.title()} {num} - {title}",
    ])


def write_csv(name, header, rows):
    with open(RAW / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote {name:28s} {len(rows):5d} rows")


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---------------- students + cards ----------------
    students = []
    used_ids, used_names = set(), set()
    while len(students) < 80:
        sid = f"900{rng.randint(100000, 999999)}"
        fn, ln = rng.choice(FIRST), rng.choice(LAST)
        if sid in used_ids or (fn, ln) in used_names:
            continue
        used_ids.add(sid); used_names.add((fn, ln))
        email = f"{fn.lower()}.{ln.lower()}@students.example.edu"
        cls = rng.choice(["Freshman", "Freshman", "Sophomore", "Sophomore", "Junior", "Senior"])
        ability = min(max(rng.gauss(0.68, 0.14), 0.25), 0.98)     # hidden, drives grades
        engagement = rng.random()                                   # hidden, drives service use
        students.append(dict(id=sid, fn=fn, ln=ln, email=email, cls=cls,
                             ability=ability, engagement=engagement))

    cards = []
    for s in students:
        uid = f"{rng.getrandbits(32):08X}"
        cards.append((uid, s["id"], "ACTIVE", "2026-01-05"))
        if rng.random() < 0.06:   # a few students lost an earlier card
            cards.append((f"{rng.getrandbits(32):08X}", s["id"], "LOST", "2025-08-15"))

    # ---------------- courses / sections ----------------
    courses = [(i + 1, *c) for i, c in enumerate(COURSES)]   # course_id, subj, num, title, cr, diff
    sections = []    # section_id, crn, term, course_id, sec_no, instructor
    sid_counter, crn_counter = 1, 20101
    for term_code, *_ in TERMS:
        for c in courses:
            for sec_no in (["01", "02"] if c[5] >= 0.5 else ["01"]):
                sections.append((sid_counter, str(crn_counter), term_code, c[0], sec_no,
                                 rng.choice(INSTRUCTORS)))
                sid_counter += 1; crn_counter += 7

    # ---------------- enrollments ----------------
    enrollments = []   # dicts so tutoring can reference them
    for term_code, *_ in TERMS:
        term_sections = [s for s in sections if s[2] == term_code]
        for st in students:
            chosen_courses = rng.sample(courses, rng.randint(3, 4))
            for c in chosen_courses:
                sec = rng.choice([s for s in term_sections if s[3] == c[0]])
                enrollments.append(dict(student=st, course=c, section=sec, term=term_code))

    # ---------------- tutoring (WCOnline) ----------------
    tutoring_rows, appt_no = [], 10001
    tutoring_count = {}   # (student_id, course_id, term) -> visits
    for e in enrollments:
        st, c, term = e["student"], e["course"], e["term"]
        tstart, tend = next((t[2], t[3]) for t in TERMS if t[0] == term)
        need = c[5] * 0.6 + (1 - st["ability"]) * 0.6 + st["engagement"] * 0.5
        visits = 0
        if need > 0.75:
            visits = rng.choices([0, 1, 2, 3, 5, 8], weights=[2, 3, 3, 2, 2, 1])[0]
        tutoring_count[(st["id"], c[0], term)] = visits
        for _ in range(visits):
            d = rand_date(rng, tstart + timedelta(days=10), tend - timedelta(days=5))
            length = rng.choice([30, 30, 45, 60, 60, 90])
            tutoring_rows.append([
                f"WC-{appt_no}", messy_student_id(rng, st["id"]), st["email"],
                f"{st['ln']}, {st['fn']}", messy_course(rng, c[1], c[2], c[3]),
                d.strftime("%m/%d/%Y"),
                rng.choice([f"{length}", f"{length} min"]),
                rng.choice(["Online", "online", "In Person", "Tutoring Center"]),
            ])
            appt_no += 1

    # Problem rows that the importer must catch:
    first = students[0]
    tutoring_rows.append(tutoring_rows[3][:])                                     # exact duplicate export row
    tutoring_rows.append([f"WC-{appt_no}", "900000001", "unknown.person@students.example.edu",
                          "Person, Unknown", "MATH 1111", "09/15/2026", "60", "Online"])        # unknown student
    tutoring_rows.append([f"WC-{appt_no+1}", first["id"], first["email"],
                          f"{first['ln']}, {first['fn']}", "HIST 9999", "09/18/2026", "60", "Online"])  # unknown course
    tutoring_rows.append([f"WC-{appt_no+2}", first["id"], first["email"],
                          f"{first['ln']}, {first['fn']}", "MATH 1111", "07/04/2026", "60", "Online"])  # outside any term
    tutoring_rows.append([f"WC-{appt_no+3}", first["id"], first["email"],
                          f"{first['ln']}, {first['fn']}", "MATH 1111", "10/02/2026", "", "Online"])    # missing length
    rng.shuffle(tutoring_rows)

    # ---------------- grades (fictional; mild association with tutoring) ----------------
    enrollment_rows = []
    for i, e in enumerate(enrollments, start=1):
        st, c, term = e["student"], e["course"], e["term"]
        mid_score = st["ability"] - c[5] * 0.25 + 0.12 + rng.gauss(0, 0.08)
        visits = tutoring_count[(st["id"], c[0], term)]
        final_score = mid_score + min(visits, 6) * 0.015 + rng.gauss(0, 0.07)
        mid = grade_from_score(mid_score)
        fin = grade_from_score(final_score)
        if mid in ("D", "F") and rng.random() < 0.15:
            fin = "W"
        if term == "202608":
            fin = ""   # Fall 2026 finals are not posted yet (term ends Dec 11)
        enrollment_rows.append([st["id"], e["section"][1], term, mid, fin])

    # ---------------- coaching (EAB Navigate) ----------------
    coaching_rows, eab_no = [], 50001
    status_variants = {
        "Completed": ["Completed", "completed", "COMPLETED"],
        "No-Show": ["No Show", "NO-SHOW", "no-show"],
        "Cancelled": ["Cancelled", "Canceled"],
    }
    for term_code, _, tstart, tend in TERMS:
        for st in students:
            if st["engagement"] < 0.45 and st["ability"] > 0.6:
                continue
            n = rng.choices([0, 1, 2, 3, 4], weights=[3, 3, 2, 1, 1])[0]
            for _ in range(n):
                d = rand_date(rng, tstart + timedelta(days=7), tend - timedelta(days=3))
                dt = datetime(d.year, d.month, d.day, rng.choice([9, 10, 11, 13, 14, 15]),
                              rng.choice([0, 30]))
                status = rng.choices(["Completed", "No-Show", "Cancelled"], weights=[7, 2, 1])[0]
                sid_out = st["id"] if rng.random() > 0.08 else ""
                coaching_rows.append([
                    f"EAB-{eab_no}", sid_out, f"{st['ln']}, {st['fn']}", st["email"],
                    dt.strftime("%Y-%m-%d %H:%M"), rng.choice(COACHES),
                    rng.choice(COACH_REASONS), rng.choice(status_variants[status]),
                ])
                eab_no += 1
    coaching_rows.append([f"EAB-{eab_no}", "900123", "Nobody, Test", "test.nobody@students.example.edu",
                          "2026-10-12 10:00", "Coach Rivers", "Study Skills", "Completed"])   # malformed ID
    coaching_rows.append([f"EAB-{eab_no+1}", first["id"], f"{first['ln']}, {first['fn']}", first["email"],
                          "2026-10-13 10:00", "Coach Rivers", "Study Skills", "Rescheduled"])  # unknown status

    # ---------------- workshop sign-ins (Microsoft Forms) ----------------
    form_rows, resp_no = [], 1
    for (title, term_code, wdate, _topic, _loc) in WORKSHOPS:
        for st in students:
            if rng.random() < st["engagement"] * 0.45:
                t = datetime(wdate.year, wdate.month, wdate.day, 12, rng.randint(0, 25))
                typed = st["id"]
                r = rng.random()
                if r < 0.10: typed = st["id"][3:]          # forgot the 900 prefix
                elif r < 0.15: typed = st["id"][:-1]       # typo: dropped a digit
                elif r < 0.20: typed = ""                  # left blank
                form_rows.append([
                    resp_no, t.strftime("%m/%d/%Y %H:%M:%S"), st["email"],
                    f"{st['fn']} {st['ln']}", typed, title,
                ])
                resp_no += 1
                if rng.random() < 0.04:                    # double submission
                    form_rows.append([resp_no, t.strftime("%m/%d/%Y %H:%M:%S"), st["email"],
                                      f"{st['fn']} {st['ln']}", typed, title])
                    resp_no += 1
    form_rows.append([resp_no, "10/07/2026 12:05:00", "visitor@gmail.com", "Guest Visitor",
                      "", "Midterm Survival Kit"])          # not a student: no ID, unknown email

    # ---------------- write files ----------------
    print(f"Writing fictional data to {RAW}")
    write_csv("banner_students.csv",
              ["student_id", "first_name", "last_name", "email", "classification"],
              [[s["id"], s["fn"], s["ln"], s["email"], s["cls"]] for s in students])
    write_csv("card_office_cards.csv", ["card_uid", "student_id", "status", "issued_date"], cards)
    write_csv("banner_courses.csv", ["subject_code", "course_number", "title", "credit_hours"],
              [[c[1], c[2], c[3], c[4]] for c in courses])
    write_csv("banner_sections.csv",
              ["crn", "term_code", "subject_code", "course_number", "section_number", "instructor"],
              [[s[1], s[2], courses[s[3] - 1][1], courses[s[3] - 1][2], s[4], s[5]] for s in sections])
    write_csv("banner_enrollments.csv",
              ["student_id", "crn", "term_code", "midterm_grade", "final_grade"], enrollment_rows)
    write_csv("workshop_catalog.csv", ["title", "term_code", "workshop_date", "topic", "location"],
              [[w[0], w[1], w[2].isoformat(), w[3], w[4]] for w in WORKSHOPS])
    write_csv("wconline_tutoring.csv",
              ["Appointment ID", "Student ID", "Client Email", "Client Name", "Course",
               "Appointment Date", "Length", "Location"], tutoring_rows)
    write_csv("eab_coaching.csv",
              ["Appointment ID", "Student ID", "Student Name", "Email", "Start Time",
               "Staff Member", "Appointment Reason", "Status"], coaching_rows)
    write_csv("msforms_workshops.csv",
              ["ID", "Start time", "Email", "Name", "Student ID (900#)",
               "Which workshop are you attending?"], form_rows)


if __name__ == "__main__":
    main()
