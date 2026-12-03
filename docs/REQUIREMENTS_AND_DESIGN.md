# Requirements and Design

## 1. Client problem

The Office of Student Success runs tutoring, success coaching, and workshops, but each service keeps records in a different system: WCOnline (tutoring), EAB Navigate (coaching), and Microsoft Forms/Excel (workshop sign-ins). Course enrollments and grades come from Banner reports.

**Current workflow:** to answer a question like *"Which students in College Algebra used tutoring, and how did their grades change?"*, staff export spreadsheets from each system and match them by hand.

**Limitations of the current workflow**
- Student IDs are entered differently in each system (`900123456`, `900-12-3456`, blank, mistyped), so records do not match automatically.
- Course names are inconsistent (`MATH 1111`, `math1111`, `Math 1111 - College Algebra`).
- Manual matching is slow, error-prone, and hard to repeat each term.
- No single view shows which students use several services.
- Workshop attendance depends on students typing their own ID correctly into a form.

## 2. Intended users

| User | Needs |
|---|---|
| Director, Office of Student Success | Term-level participation and outcome reports for planning and reporting |
| Tutoring coordinator | Tutoring demand by course; how often students return |
| Success coaches | Quick summary of one student's service use and courses before a meeting |
| Workshop staff / front desk | Fast, accurate check-in by scanning a student card |

## 3. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | Import at least three source datasets (tutoring, coaching, workshops) | Essential |
| FR2 | Standardize student IDs, Banner course codes, term codes, dates, and statuses | Essential |
| FR3 | Link all records to one stable student identifier | Essential |
| FR4 | Distinguish catalog courses, sections (CRN), and terms (Banner conventions) | Essential |
| FR5 | Log rows that were corrected or rejected during import, with a reason | Essential |
| FR6 | Provide 5 SQL reports: tutoring by course, participation by service, multi-service students, tutoring frequency, midterm-to-final grade patterns | Essential |
| FR7 | Filter reports by term and by subject or course | Essential |
| FR8 | Display at least two meaningful visualizations | Essential |
| FR9 | Accept a fictional RFID/NFC card ID and show the student's participation summary | Essential |
| FR10 | Record workshop attendance from a card scan, preventing duplicate check-ins | Essential |
| FR11 | Give clear feedback for invalid, unknown, or inactive cards | Essential |
| FR12 | Mark a card as lost so it is refused afterwards | Optional (implemented) |
| FR13 | Download report results as CSV | Optional (implemented) |
| FR14 | Show the SQL behind each report | Optional (implemented) |
| FR15 | Staff login and role-based access | Optional (future work) |
| FR16 | Upload new export files through the web interface | Optional (future work) |

## 4. How the application addresses the problem

- The **import script** replaces manual spreadsheet matching. It applies the same rules every time and records every change it makes, so the results can be audited.
- **One database with foreign keys** means each report is a single SQL query instead of a manual merge.
- The **dashboard and reports** answer the client's questions directly and can be filtered by term and course.
- **Card scanning** removes typed IDs from workshop check-in, which was the main source of ID errors in the Forms data.

## 5. System architecture

```mermaid
flowchart LR
    subgraph Sources["Source exports (fictional CSV)"]
        A[WCOnline tutoring]
        B[EAB Navigate coaching]
        C[MS Forms workshop sign-ins]
        D[Banner: students, courses, sections, enrollments, grades]
        E[Card office: card UIDs]
    end
    Sources --> F["scripts/init_db.py<br/>+ app/standardize.py<br/>clean, match, validate"]
    F --> G[("SQLite<br/>student_success.db")]
    F --> L[("import_log<br/>corrected / rejected rows")]
    G --> H["app/reports.py<br/>5 SQL reports"]
    G --> I["app/identification.py<br/>card lookup, check-in, report lost"]
    H --> J["streamlit_app.py<br/>Dashboard · Reports · Card Scan · Data Quality"]
    I --> J
    K["NFC reader or keyboard<br/>(card UID)"] --> J
    J --> U((Staff user<br/>web browser))
```

| Layer | Technology | Responsibility |
|---|---|---|
| Interface | Streamlit | Pages, filters, charts, forms, user feedback |
| Application logic | Python modules in `app/` | Reports, card workflow, standardization rules |
| Data | SQLite | Tables, keys, constraints, transactions |
| Environment | GitHub Codespaces | Reproducible development and demo environment |

## 6. Database design

See [ERD.md](ERD.md) for the diagram and key design decisions. In short:
- `students.student_id` is the single key that links every source.
- `courses` (catalog) → `sections` (CRN + term) → `enrollments` (student + grades), following Banner conventions.
- Tutoring links to course + term because tutors record the course, not the section.
- CHECK, UNIQUE, and FOREIGN KEY constraints keep invalid or duplicate data out, even if application code has a bug.
- Each source is imported inside its own transaction, and card check-ins and card status changes are transactions too.

## 7. Data standardization rules

| Field | Standard | Rule |
|---|---|---|
| Student ID | 9 digits starting with `900` | Remove separators and spaces. A partial ID (e.g. 6 digits) is **not** completed by guessing; the row is matched by email or rejected |
| Course | Banner `SUBJ NNNN` | Regex extracts subject + 4-digit number from any variant |
| Term | Banner 6-digit code | Derived from the date: `202601` Spring 2026, `202608` Fall 2026. Dates outside any term are rejected |
| Dates | ISO `YYYY-MM-DD` | Parse each source's format |
| Coaching status | `Completed` / `No-Show` / `Cancelled` | Case- and punctuation-insensitive mapping; unknown values rejected |
| Tutoring modality | `In-Person` / `Online` | Mapping from location text |

## 8. Identification workflow (simulated RFID/NFC)

**In this prototype:** staff type or paste an 8-character card UID into the Card Scan page. The app normalizes it (uppercase, removes spaces and colons), checks the format, looks it up in `id_cards`, and checks that the card is `ACTIVE`. It then either shows the student's participation summary or inserts a workshop check-in.

**With real hardware:** a USB NFC/RFID reader (for example, an ACR122U or a generic 13.56 MHz reader in keyboard-emulation mode) reads the card's UID and "types" it into the focused text box, followed by Enter. The application code would not change. A reader could also be connected through a small device such as a micro:bit or Raspberry Pi that posts the UID to the app.

**Security limitations**
- A basic card UID is **not secret**. It can be read and cloned by inexpensive devices, so the UID should identify a student but never authenticate them on its own.
- The prototype has **no staff login**. Anyone with the URL could view summaries. Production use would require campus single sign-on, role-based access, and HTTPS.
- Participation and grade data are education records protected by FERPA. Production would need access controls, an audit log of who viewed which student, and a data-retention policy.
- Lost cards are handled by status (`LOST`), so a reported card is refused immediately.
- All SQL uses parameterized queries, so a typed card ID cannot change a query (SQL injection).
