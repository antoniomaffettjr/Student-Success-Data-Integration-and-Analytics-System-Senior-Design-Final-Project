# Known Limitations and Future Improvements

## Limitations

| Area | Limitation |
|---|---|
| **Data** | All data is fictional and generated. Real exports may have formats and errors not covered by the current standardization rules |
| **Grades and causation** | Grade reports show associations only. Students who choose tutoring may differ in motivation, course load, or prior preparation, so the reports cannot show that tutoring *caused* a grade change |
| **Fall 2026 grades** | Final grades for the current term are not posted, so report 5 only covers Spring 2026 |
| **Security** | No staff login or role-based access. Anyone with the app URL can view student summaries. This is acceptable for a fictional prototype but not for real records (FERPA) |
| **Card UIDs** | Basic RFID/NFC UIDs can be read and cloned. The UID identifies a student but does not prove identity |
| **Hardware** | Card scanning is simulated by typing the UID. It has not been tested with a physical reader |
| **Imports** | Source files are imported by running `scripts/init_db.py`, which rebuilds the whole database. There is no upload page and no incremental import |
| **Term dates** | Term codes and dates are defined in `init_db.py` rather than loaded from a Banner term table |
| **Email matching** | When an ID is missing or invalid, the student is matched by email. This assumes each email belongs to exactly one student |
| **Concurrency** | SQLite allows one writer at a time. That is fine for a small office but not for many simultaneous check-in stations |

## Recommended future improvements

1. Add campus single sign-on and roles (director, coach, front desk), plus an audit log of who viewed each student record.
2. Add an upload page that accepts new export files and shows a preview of corrections and rejections before committing.
3. Test with a USB NFC reader in keyboard-emulation mode at a real workshop check-in table.
4. Load terms from Banner instead of hard-coding them.
5. For outcome analysis, compare similar students (same course, similar midterm grade) to reduce bias in the grade-pattern report.
6. Move to PostgreSQL if several offices or check-in stations need to write data at the same time.
