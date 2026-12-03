# AI Development Journal

**AI tool used:** Claude (Anthropic), claude.ai chat, with file and code execution.
**How I used it:** to plan the schedule, propose the database design, generate fictional data, write and test Python and SQL, and troubleshoot the Codespaces setup. I ran every piece of code myself in GitHub Codespaces, checked the results, and requested changes when something was wrong.

> ✏️ *Draft. Review each entry and rewrite the "My evaluation" parts in your own words: what you checked, what you understood, what you would have done differently.*

---

### Entry 1 — Planning and timeline
| | |
|---|---|
| **Development task** | Understand the project brief and guidelines, and plan the work against the milestone dates |
| **AI tool and prompt** | Claude. Uploaded both PDFs: *"I also have a senior design project. The two files are the guidelines for the project. Can you help me with this and come up with a timeline?"* |
| **AI contribution** | Summarized the required features, built a day-by-day timeline to Dec 9, flagged the conflict with my Dec 8 cybersecurity final, and suggested Banner conventions (6-digit term codes, CRN for sections) |
| **My evaluation** | I compared the summary against the brief's "Minimum required features" and rubric to make sure nothing was missing. When I started later than planned, I compressed the timeline to the remaining days |
| **Result** | A prioritized plan: database → reports → card scan → testing → docs → presentation |

### Entry 2 — Database design
| | |
|---|---|
| **Development task** | Design the relational schema |
| **AI tool and prompt** | Claude: *"Ok I am ready to get started what is the first step?"* |
| **AI contribution** | Proposed 10 tables plus an import log, with primary and foreign keys, CHECK constraints, and UNIQUE constraints; explained linking tutoring to course + term and grades to section |
| **My evaluation** | I checked the tables against the entities listed in the brief (students, course offerings, enrollments, tutoring, coaching, workshops, attendance, outcomes). I verified integrity by running `PRAGMA foreign_key_check` (0 violations) and confirmed that the UNIQUE constraints block duplicate imports |
| **Result** | `db/schema.sql` and `docs/ERD.md` |

### Entry 3 — Fictional data and standardization rules
| | |
|---|---|
| **Development task** | Create three realistic but messy source datasets and the rules to clean them |
| **AI tool and prompt** | Claude (same session): generate fictional exports for WCOnline, EAB Navigate, and Microsoft Forms, and an importer that standardizes them |
| **AI contribution** | A seeded data generator that plants specific problems (mixed ID formats, course-name variants, duplicates, a summer date, an unknown course), plus `standardize.py` and `init_db.py` |
| **My evaluation** | I confirmed every planted problem was caught: 14 rejected rows, each with a reason. I agreed with the decision **not** to guess partial IDs, because attaching records to the wrong student is worse than rejecting a row. 5 unit tests pass |
| **Result** | 994 records loaded from 3 sources; 269 corrected; 14 rejected and logged |

### Entry 4 — ⚠️ Correction: misleading import-log message
| | |
|---|---|
| **Development task** | Verify that the import log accurately explains each correction |
| **AI tool and prompt** | Claude, while testing its own importer output |
| **AI contribution** | The first version of the importer logged IDs that only had extra spaces as *"ID reformatted '900526105' -> 900526105"* |
| **My evaluation** | The before and after values look identical, so the log does not explain what changed. That defeats the purpose of an audit log. The cause was comparing the raw value to the cleaned value after stripping spaces only in the message |
| **Result** | Added a separate message: *"extra whitespace trimmed from ID"*. Re-ran the import and reviewed the log |

### Entry 5 — ⚠️ Correction: grade-pattern percentages did not add up
| | |
|---|---|
| **Development task** | Build report 5 (midterm-to-final grade patterns by tutoring frequency) |
| **AI tool and prompt** | Claude: write the five required SQL reports |
| **AI contribution** | The first version of the query counted W (withdrawal) grades in `COUNT(*)`, but W has no point value, so those rows were not counted as improved, same, or declined |
| **My evaluation** | The improved + same + declined percentages would total less than 100%, which makes the report wrong. W grades need to be shown separately, not mixed into the averages |
| **Result** | Changed the denominator to `COUNT(fin_pts)`, excluded W from averages, and added a `withdrawals` column. Test T12 now checks that the percentages total 100% |

### Entry 6 — Correction: dashboard display problems found in manual testing
| | |
|---|---|
| **Development task** | Run the Streamlit app and check the dashboard |
| **AI tool and prompt** | Claude. Sent a screenshot of the running dashboard |
| **AI contribution** | Identified three problems from the screenshot and fixed them: truncated metric values, green ↑ arrows implying increases, and unreadable rotated course labels |
| **My evaluation** | The arrows were misleading: "63.8% of enrolled" is not a change, so showing it as an increase misrepresents the data. The AI could not run Streamlit in its own environment, so testing it myself in Codespaces was the only way to catch this |
| **Result** | Metrics show the number with a plain caption; horizontal bars for courses; readable axis titles. Re-tested: correct |

### Entry 7 — Troubleshooting the Codespaces setup
| | |
|---|---|
| **Development task** | Get the project running in GitHub Codespaces |
| **AI tool and prompt** | Claude. Sent a screenshot of the error: `ERROR: Could not open requirements file: [Errno 2] No such file or directory` |
| **AI contribution** | Diagnosed from the screenshot that the files had unzipped into a `student_success/` subfolder; gave commands to move them to the repository root |
| **My evaluation** | I confirmed in the Explorer panel that the folder was nested, ran the fix, and verified that the install, data build, and tests all succeeded |
| **Result** | `pip install`, `init_db.py` (687 / 149 / 158 loaded), and `pytest` (19 passed) all succeed |

---

## Reflection

*Write 3–5 sentences in your own words, for example:*
- *Where did AI save the most time?*
- *What did AI get wrong, and how did you find out?* (Entries 4–6: two problems found by checking output, one only visible by running the app.)
- *What did you have to understand yourself to explain the project?* (The schema, report 5's SQL, the card workflow.)
