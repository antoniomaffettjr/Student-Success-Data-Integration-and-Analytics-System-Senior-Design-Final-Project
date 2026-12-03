# Student Success Data Integration and Analytics System

**CCIS 493 Senior Design Capstone · Fall 2026 · Clark Atlanta University**
**Client:** Office of Student Success · **Developer:** Antonio Maffett Jr.

A Streamlit web application that combines tutoring, success-coaching, and workshop records from separate (simulated) campus systems into a single SQLite database. It then provides SQL reports, a filterable dashboard, and a simulated RFID/NFC card-scan workflow.

> **All data in this project is fictional.** No real student records, grades, or campus credentials are used. Reports describe *associations* between service use and grades. They do not show that a service caused a grade change.

---

## Features

| Area | What it does |
|---|---|
| **Data integration** | Imports 3 messy source exports (WCOnline tutoring, EAB Navigate coaching, Microsoft Forms workshop sign-ins), standardizes IDs, course codes, terms, dates, and statuses, and logs every corrected or rejected row |
| **Reports** | 5 SQL reports: tutoring by course, participation by service type, students using multiple services, tutoring frequency, midterm-to-final grade patterns. Each has filters, a chart, CSV download, and a "Show the SQL" panel |
| **Dashboard** | Term and subject filters, summary metrics, 4 charts |
| **Card Scan** | Enter or scan a fictional 8-character card UID to view a participation summary, check in to a workshop (INSERT), or report a card lost (UPDATE) |
| **Data Quality** | Shows the standardization rules and the import log |

## Project structure

```
├── streamlit_app.py          # Web interface (4 pages)
├── app/
│   ├── db.py                 # SQLite connection + lookup queries
│   ├── reports.py            # The 5 required SQL reports
│   ├── identification.py     # Card scan: lookup, check-in, report lost
│   └── standardize.py        # Data-standardization rules
├── db/schema.sql             # Tables, keys, constraints, indexes
├── scripts/
│   ├── generate_data.py      # Creates fictional source files in data/raw/
│   └── init_db.py            # Builds data/student_success.db and imports all sources
├── data/
│   ├── raw/                  # Fictional source exports (CSV)
│   └── student_success.db    # Built SQLite database
├── tests/                    # 19 automated tests (pytest)
└── docs/                     # ERD, requirements & design, testing, AI journal
```

## Setup

**Requirements:** Python 3.10+ (GitHub Codespaces recommended)

```bash
pip install -r requirements.txt
python scripts/generate_data.py   # optional: data/raw/ is already included
python scripts/init_db.py         # builds data/student_success.db
```

`init_db.py` deletes and rebuilds the database each time, so you can also run it to reset the data after a demo.

## Run the app

```bash
streamlit run streamlit_app.py
```

Open http://localhost:8501. In Codespaces, click **Open in Browser** in the pop-up, or open the **Ports** tab and click the globe icon next to port 8501.

## Run the tests

```bash
python -m pytest -v
```

Expected result: `19 passed`. The tests build their own temporary database, so `data/student_success.db` is never modified.

## Quick demo

1. **Data Quality:** see that 994 rows were loaded from 3 sources, 269 were auto-corrected, and 14 were rejected, each with a reason.
2. **Dashboard:** switch the **Term** filter between Spring 2026, Fall 2026, and All terms.
3. **Reports:** choose report 5 with term **Spring 2026**. Fall 2026 final grades are not posted yet.
4. **Card Scan:** try these fictional cards:

| Card UID | Result |
|---|---|
| `F7E55B62` | Active card: Kiara Bennett |
| `f7 e5 5b 62` | Same card (spaces and lowercase are normalized) |
| `530DE5FC` | Refused: card marked LOST |
| `00000000` | Refused: card not recognized |
| `ZZZ` | Refused: invalid format |

## Documentation

- [docs/ERD.md](docs/ERD.md): entity-relationship diagram and database design decisions
- [docs/REQUIREMENTS_AND_DESIGN.md](docs/REQUIREMENTS_AND_DESIGN.md): client problem, users, requirements, architecture, identification workflow
- [docs/TESTING.md](docs/TESTING.md): test cases with expected and actual results
- [docs/AI_DEVELOPMENT_JOURNAL.md](docs/AI_DEVELOPMENT_JOURNAL.md): AI-assisted development activities
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md): known limitations and future improvements
