# Testing and Validation

Testing has two parts:
1. **Automated tests** (`tests/`, 19 tests, run with `python -m pytest -v`) check the standardization rules, import integrity, report correctness, and the card workflow against a freshly built test database.
2. **Manual UI tests** check what a user sees in the running Streamlit app.

Report correctness is verified by comparing each report against an **independent** SQL count from the raw table (for example, the total sessions in report 1 must equal `SELECT COUNT(*) FROM tutoring_sessions` for that term).

## Automated test results

Last run: `19 passed` (Dec 3, 2026, GitHub Codespaces, Python 3.14, pytest 9.2). To save the full output:
`python -m pytest -v > docs/test_results.txt`

| ID | Category | Test | Input | Expected | Actual | Status |
|---|---|---|---|---|---|---|
| T01 | Valid data | `test_student_id_formats` | `900-12-3456`, `" 900123456 "` | Both become `900123456` | As expected | Pass |
| T02 | Invalid input | `test_student_id_rejects_partial_or_missing` | `123456`, `90012345`, blank, None | `None`; ID is not guessed | As expected | Pass |
| T03 | Valid data | `test_course_variants_map_to_banner_code` | `math1111`, `MATH-1111`, `Math 1111 - College Algebra` | `("MATH", "1111")` | As expected | Pass |
| T04 | Edge case | `test_dates_and_terms` | Date `2026-07-04` (summer) | No term; row rejected | As expected | Pass |
| T05 | Valid / invalid | `test_status_modality_minutes` | `NO-SHOW`, `Canceled`, `Rescheduled`, `60 min`, blank | `No-Show`, `Cancelled`, None, 60, None | As expected | Pass |
| T06 | Database integrity | `test_import_has_no_orphans_or_duplicates` | Full import | 0 foreign-key violations; 0 duplicate source IDs | As expected | Pass |
| T07 | Invalid / nonexistent | `test_bad_source_rows_are_rejected_not_loaded` | Planted bad rows: `HIST 9999`, unknown student, summer date | Rejected and logged; not in tables | As expected | Pass |
| T08 | Report correctness | `test_report1_sessions_match_raw_table` | Report 1, Spring 2026 | Sum of sessions = raw count; % ≤ 100 | As expected | Pass |
| T09 | Report correctness | `test_report2_unique_tutoring_students` | Report 2, Fall 2026 | Tutoring unique students = `COUNT(DISTINCT student_id)` | As expected | Pass |
| T10 | Report correctness | `test_report3_min_services_filter` | Report 3, min services = 3 | Every row has `services_used = 3` | As expected | Pass |
| T11 | Report correctness | `test_report4_buckets_cover_every_enrollment` | Report 4, Spring 2026 | Buckets sum to total enrollments; % sums to 100 | As expected | Pass |
| T12 | Report correctness / edge case | `test_report5_percentages_and_unposted_term` | Report 5, Spring and Fall 2026 | Improved + same + declined = 100%; Fall returns no rows (finals not posted) | As expected (after correction, see below) | Pass |
| T13 | Valid data | `test_card_valid_lowercase_and_spaced` | `f7 e5 5b 62` | Normalized and accepted | As expected | Pass |
| T14 | Invalid input | `test_card_invalid_or_unknown[]` | Blank | "Invalid card format" | As expected | Pass |
| T15 | Invalid input | `test_card_invalid_or_unknown[XYZ]` | `XYZ` | "Invalid card format" | As expected | Pass |
| T16 | Unrecognized ID | `test_card_invalid_or_unknown[00000000]` | `00000000` | "not recognized" | As expected | Pass |
| T17 | Edge case | `test_lost_card_is_refused` | A `LOST` card | Refused with "LOST" message | As expected | Pass |
| T18 | Transaction accuracy | `test_checkin_inserts_once_then_blocks_duplicate` | Same card + workshop twice | 1st: +1 row. 2nd: refused, row count unchanged | As expected | Pass |
| T19 | Update operation | `test_report_lost_updates_status` | Report active card lost, then again | Status → `LOST`; card refused; 2nd attempt changes nothing | As expected | Pass |

## Manual UI tests

All manual tests were run in GitHub Codespaces on Dec 9, 2026 and appear in the recorded demonstration.

| ID | Page | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| M01 | Dashboard | Open app, Term = Fall 2026 | Metrics 80 / 51 / 50 / 33; 4 charts display | Metrics and charts displayed correctly (Dec 3) | Pass |
| M02 | Dashboard | Term = Fall 2026, scroll to grade chart | Info message: no final grades posted | Info message shown: final grades not posted (Dec 9, recorded demo) | Pass |
| M03 | Reports | Each of reports 1–5 with Spring 2026 | Table + chart display; "Show the SQL" works | All 5 reports displayed table and chart; SQL panel opened (Dec 9, recorded demo) | Pass |
| M04 | Reports | Report 1, Subject = MATH | Only MATH courses shown | Only MATH courses listed (Dec 9, recorded demo) | Pass |
| M05 | Reports | Download CSV on any report | CSV file downloads with same rows | CSV downloaded and opened; rows match the on-screen table (Dec 9) | Pass |
| M06 | Card Scan | View summary, card `F7E55B62` | Green success; Kiara Bennett's metrics and courses | Accepted; Kiara Bennett's metrics and courses shown (3 workshops) (Dec 9, recorded demo) | Pass |
| M07 | Card Scan | Check in `F7E55B62` to a workshop she did not attend, twice | 1st: success. 2nd: warning "already checked in" | 1st: checked in. 2nd: "already checked in" warning; summary then showed 4 workshops (Dec 9, recorded demo) | Pass |
| M08 | Card Scan | `ZZZ` | Red error: invalid card format | Invalid card format error (Dec 9, recorded demo) | Pass |
| M09 | Card Scan | `00000000` | Red error: not recognized | Not recognized error (Dec 9, recorded demo) | Pass |
| M10 | Card Scan | `530DE5FC` | Red error: card marked LOST | Marked LOST error (Dec 9, recorded demo) | Pass |
| M11 | Card Scan | Submit with empty box | Red error: please enter a card ID | Please scan or enter a card ID (Dec 9, recorded demo) | Pass |
| M12 | Data Quality | Show REJECTED, Source = All | 14 rejected rows, each with a reason | 14 rejected rows listed with reasons (Dec 9, recorded demo) | Pass |

After testing check-ins and lost cards, run `python scripts/init_db.py` to reset the database.

## Defects found and corrected

| # | Found by | Problem | Correction | Verified by |
|---|---|---|---|---|
| D1 | Reviewing import log output | IDs with only extra spaces were logged as "ID reformatted '900526105' -> 900526105", which hid what changed | Separate message: "extra whitespace trimmed from ID" | Re-ran import; reviewed log |
| D2 | Reviewing report 5 query before release | W (withdrawal) grades have no points but were counted in the denominator, so improved/same/declined did not total 100% | Exclude W from graded count and averages; report withdrawals in their own column | T12 |
| D3 | Manual UI test (M01) | Dashboard metrics were cut off ("51 stu…") and showed green ↑ arrows that implied an increase; course labels on the chart were rotated and unreadable | Metrics show the number only, with the percentage as a caption; horizontal bars for courses; readable column titles | M01 re-test |
| D4 | Setup in Codespaces | `pip install -r requirements.txt` failed: files were unzipped into a subfolder | Moved files to the repository root; README documents the correct layout | Install and tests succeeded |
| D5 | Setup in a new Codespace | `streamlit: command not found` after install (pip installed to the user folder, not on PATH) | Run the app with `python -m streamlit run streamlit_app.py` | App started successfully |
