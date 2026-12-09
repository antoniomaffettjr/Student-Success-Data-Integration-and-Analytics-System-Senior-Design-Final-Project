# AI Development Journal

**Student:** Antonio Maffett Jr. · CCIS 493 Senior Design Capstone · Fall 2026
**AI tool used:** Claude (Anthropic), through the claude.ai chat, which can read files and run code.
**How I used it:** I used Claude to understand the project requirements, plan my schedule, design the database, generate fictional data, write and test the SQL and Python, and troubleshoot problems in GitHub Codespaces. I ran every part of the project myself in Codespaces, checked the results against the project brief, and asked for changes when something was wrong or unclear.

---

### Entry 1: Planning and timeline
| | |
|---|---|
| **Development task** | Understand the project brief and guidelines, and plan the work around the milestone dates |
| **AI tool and prompt** | Claude. I uploaded both PDFs and asked: *"I also have a senior design project. The two files are the guidelines for the project. Can you help me with this and come up with a timeline?"* |
| **AI contribution** | Summarized the required features, made a day-by-day timeline through Dec 9, pointed out that my cybersecurity final was due Dec 8, and suggested Banner conventions (6-digit term codes like 202608, and CRNs for sections) |
| **My evaluation** | I compared the summary to the brief's "Minimum required features" and the grading rubric to make sure nothing was left out. I started later than the original plan, so I used the same priorities on a shorter schedule: database first, then reports, the card scan, testing, documentation, and the presentation |
| **Result** | A prioritized plan that I followed to finish the project |

### Entry 2: Database design
| | |
|---|---|
| **Development task** | Design the relational database schema |
| **AI tool and prompt** | Claude: *"Ok I am ready to get started what is the first step?"* |
| **AI contribution** | Proposed 10 tables plus an import log, with primary keys, foreign keys, CHECK constraints, and UNIQUE constraints. Explained why tutoring links to a course and term while grades link to a section |
| **My evaluation** | I checked the tables against the entities listed in the brief: students, course offerings, enrollments, tutoring, coaching, workshops, attendance, and outcomes. The course/section split made sense to me because tutors only know which course a student needs help with, not the section, while grades belong to a specific section. I checked integrity with `PRAGMA foreign_key_check` (0 violations) and confirmed that re-running the import does not create duplicate records |
| **Result** | `db/schema.sql` and `docs/ERD.md` |

### Entry 3: Fictional data and standardization rules
| | |
|---|---|
| **Development task** | Create three realistic but messy source datasets and the rules to clean them |
| **AI tool and prompt** | Claude (same session): generate fictional exports for WCOnline, EAB Navigate, and Microsoft Forms, and an import script that standardizes them |
| **AI contribution** | A data generator with a fixed random seed that plants specific problems (mixed ID formats, different spellings of course names, duplicate submissions, a date during summer break, a course that doesn't exist), plus `standardize.py` and `init_db.py` |
| **My evaluation** | I ran the import and confirmed every planted problem was caught: 14 rows rejected, each with a reason. I agreed with the decision **not** to fill in partial student IDs automatically. Attaching a tutoring session to the wrong student would be worse than rejecting the row, so the importer matches by email or rejects it. All 5 unit tests for the cleanup rules passed |
| **Result** | 994 records loaded from 3 sources; 269 corrected automatically; 14 rejected and logged |

### Entry 4: ⚠️ Correction: misleading import-log message
| | |
|---|---|
| **Development task** | Make sure the import log clearly explains each correction |
| **AI tool and prompt** | Claude, while testing the output of the importer it wrote |
| **AI contribution** | The first version logged IDs that only had extra spaces as *"ID reformatted '900526105' -> 900526105"*. Claude caught this in its own test run and changed the message |
| **My evaluation** | The before and after values look identical, so the message doesn't tell anyone what changed, and that defeats the purpose of an audit log. The cause: the code compared the raw value (with spaces) to the cleaned ID, but the message printed the raw value with its spaces already trimmed, so both sides looked the same. This showed me that code can run without errors and still give misleading output |
| **Result** | Spaces-only fixes now get their own message: *"extra whitespace trimmed from ID"*. The import was re-run and the log reviewed |

### Entry 5: ⚠️ Correction: grade-pattern percentages did not add up
| | |
|---|---|
| **Development task** | Build report 5 (midterm-to-final grade patterns by tutoring frequency) |
| **AI tool and prompt** | Claude: write the five required SQL reports |
| **AI contribution** | The first version of the query counted W (withdrawal) grades in `COUNT(*)`, but a W has no grade-point value, so those rows were never counted as improved, same, or declined. Claude caught this while reviewing the query before testing |
| **My evaluation** | That would make improved + same + declined add up to less than 100%, so the report would be wrong even though it showed no error. A withdrawal is a different outcome from a grade change, so it should be reported separately instead of mixed into the averages |
| **Result** | The denominator was changed to `COUNT(fin_pts)`, W was excluded from the averages, and a `withdrawals` column was added. Test T12 now checks that the percentages add up to 100%, and it passes |

### Entry 6: ⚠️ Correction: dashboard display problems found by running the app
| | |
|---|---|
| **Development task** | Run the Streamlit app in Codespaces and check the dashboard |
| **AI tool and prompt** | Claude. I sent screenshots of the running dashboard and reports page |
| **AI contribution** | Identified three problems from my screenshots and fixed them: summary numbers cut off ("51 stu…"), green ↑ arrows next to percentages, and course labels on the chart turned sideways and unreadable |
| **My evaluation** | The arrows were the most important problem. "63.8% of enrolled students" isn't an increase, so showing it with an up arrow misrepresents the data. Claude couldn't run Streamlit in its own environment, so these problems only showed up when I ran the app myself. After the fix, I refreshed the app and confirmed the numbers read 80 / 51 / 50 / 33 and every course name was readable |
| **Result** | Metrics show the number with a plain caption underneath; course charts use horizontal bars; table headers and axis titles are readable |

### Entry 7: Troubleshooting the Codespaces setup
| | |
|---|---|
| **Development task** | Get the project running in GitHub Codespaces |
| **AI tool and prompt** | Claude. I sent screenshots of two errors: first `ERROR: Could not open requirements file: [Errno 2] No such file or directory`, and later, in a new Codespace, `bash: streamlit: command not found` |
| **AI contribution** | For the first error, Claude saw in my screenshot that the files had unzipped into a `student_success/` subfolder and gave me commands to move them to the top of the repository. For the second, it explained that pip had installed Streamlit in my user folder, which isn't on the terminal's path, and gave me `python -m streamlit run streamlit_app.py` |
| **My evaluation** | For the first problem, I confirmed in the Explorer panel that the folder was nested, ran the fix, and checked that everything was in the right place. For the second, I checked the pip output: it said "Requirement already satisfied", so the packages were installed and the problem was finding the command, not a missing package. Both fixes worked on the first try |
| **Result** | `pip install`, `init_db.py` (687 / 149 / 158 loaded), `pytest` (19 passed), and the Streamlit app all run correctly |

---

## Reflection

AI saved me the most time on the parts that would have taken the longest to write by hand: the database schema, the fictional data generator, and the five SQL reports. That let me spend my time testing and understanding the system instead of typing boilerplate. It wasn't always right, though. Two of its outputs ran without errors but gave misleading or incorrect results (the import-log message and the report 5 percentages), and the dashboard problems only showed up when I ran the app myself, because the AI couldn't see the interface. The biggest lesson was that working code is not the same as correct code. Checking reports against independent counts, writing tests, and actually looking at the output is what made the project reliable. To explain the project, I still had to understand the key pieces myself: why the schema links tutoring to courses and grades to sections, how report 1's joins and report 5's grade-point math work, and how the card scan uses a transaction and a UNIQUE constraint to prevent duplicate check-ins.
