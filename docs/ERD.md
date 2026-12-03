# Entity-Relationship Diagram

GitHub renders this diagram automatically. To export an image for the slides, paste the code block into https://mermaid.live and download a PNG.

```mermaid
erDiagram
    TERMS ||--o{ SECTIONS : "offers"
    COURSES ||--o{ SECTIONS : "has"
    STUDENTS ||--o{ ENROLLMENTS : "enrolls in"
    SECTIONS ||--o{ ENROLLMENTS : "contains"
    STUDENTS ||--o{ ID_CARDS : "is issued"
    STUDENTS ||--o{ TUTORING_SESSIONS : "attends"
    COURSES ||--o{ TUTORING_SESSIONS : "is tutored in"
    TERMS ||--o{ TUTORING_SESSIONS : "occurs in"
    STUDENTS ||--o{ COACHING_APPOINTMENTS : "meets with coach"
    TERMS ||--o{ COACHING_APPOINTMENTS : "occurs in"
    TERMS ||--o{ WORKSHOPS : "schedules"
    WORKSHOPS ||--o{ WORKSHOP_ATTENDANCE : "records"
    STUDENTS ||--o{ WORKSHOP_ATTENDANCE : "checks in"

    TERMS {
        TEXT term_code PK "202608 = Fall 2026"
        TEXT term_name UK
        TEXT start_date
        TEXT end_date
    }
    STUDENTS {
        TEXT student_id PK "9 digits, 900xxxxxx"
        TEXT first_name
        TEXT last_name
        TEXT email UK
        TEXT classification
    }
    ID_CARDS {
        TEXT card_uid PK "8 hex chars"
        TEXT student_id FK
        TEXT status "ACTIVE, LOST, INACTIVE"
        TEXT issued_date
    }
    COURSES {
        INTEGER course_id PK
        TEXT subject_code "UK with number"
        TEXT course_number
        TEXT title
        INTEGER credit_hours
    }
    SECTIONS {
        INTEGER section_id PK
        TEXT crn "UK with term"
        TEXT term_code FK
        INTEGER course_id FK
        TEXT section_number
        TEXT instructor
    }
    ENROLLMENTS {
        INTEGER enrollment_id PK
        TEXT student_id FK
        INTEGER section_id FK
        TEXT midterm_grade
        TEXT final_grade
    }
    TUTORING_SESSIONS {
        INTEGER session_id PK
        TEXT student_id FK
        INTEGER course_id FK
        TEXT term_code FK
        TEXT session_date
        INTEGER duration_minutes
        TEXT modality
        TEXT source_record_id "UK with source"
    }
    COACHING_APPOINTMENTS {
        INTEGER appointment_id PK
        TEXT student_id FK
        TEXT term_code FK
        TEXT appointment_date
        TEXT coach_name
        TEXT reason
        TEXT status
        TEXT source_record_id "UK with source"
    }
    WORKSHOPS {
        INTEGER workshop_id PK
        TEXT title
        TEXT term_code FK
        TEXT workshop_date
        TEXT topic
        TEXT location
    }
    WORKSHOP_ATTENDANCE {
        INTEGER attendance_id PK
        INTEGER workshop_id FK
        TEXT student_id FK
        TEXT check_in_method "Form, Card Scan, Manual"
        TEXT check_in_time
    }
```

`IMPORT_LOG` is a standalone audit table and has no relationships. It records each source row that was CORRECTED or REJECTED during import.

## Key design decisions
- **One stable identifier.** Every source links to `students.student_id`. When a source's ID is missing or malformed, the importer falls back to matching on email. It never completes a partial ID, because a wrong guess would attach records to the wrong student.
- **Course vs. section vs. term (Banner).** `COURSES` is the catalog entry (MATH 1111). `SECTIONS` is one offering in one term, identified by CRN. Tutors record the course but not the section, so tutoring links to course + term. Grades depend on the section, so enrollments link to the section.
- **Less duplication.** Student names, course titles, and term names are each stored once and referenced by key everywhere else.
- **Integrity.** CHECK constraints limit allowed values (grades, statuses, ID formats), foreign keys enforce relationships, and UNIQUE constraints block duplicates (`source_system + source_record_id`; one check-in per student per workshop).
- **Cards are separate from students.** A student can have a lost card and a replacement. The scan workflow only accepts ACTIVE cards.
