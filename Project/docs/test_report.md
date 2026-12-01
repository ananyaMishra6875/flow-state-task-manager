# Test Report — Team 12

## Summary
**Not yet: hold the release.** Two high-severity defects are open, and the test plan allows none:
priority labels cannot be read (D-1) and exported deadlines land on the wrong time (D-2).

Tested: `main` at `0a40498`, on 2026-12-01, with Python 3.12.14 and a local MySQL 26.10 test
database, so no database test was skipped.

- **Regression suite:** 376 cases: **371 passed, 4 failed, 1 expected failure, 0 skipped**. Three
  more runs gave the same result. Two failures are D-1; the other two are faults in the tests (D-14).
- **Smoke suite:** 9 of 9 passed.
- **Six core functions:** all 39 cases in their seven test files passed (QR-10).
- **System:** 11 of 15 workflows passed on a running server; 7 of 11 checks passed in a browser.
- **Performance (QR-1):** 100 tasks load in 0.034 s at worst; the limit is 1 s.
- **Usability (QR-5):** 6 of 7 new users finished within five minutes (#27), exactly the target.

The pass rate (98.7%) is above the plan's 90%, but that does not outweigh an open high-severity
defect. No task data was lost or changed wrongly in any test except D-9.

## Issue 24 — 100-task homepage performance

### Test setup
- Create exactly 100 tasks in the dedicated test database, not the shared team
  database.
- Run the Flask homepage through `app.test_client()`.
- Measure the complete request and template-rendering time with
  `time.perf_counter()`.
- Pass when the measured time is under 1.000 seconds.

### Result
- Automated test: `Project/tests/test_performance.py`
- Command:
  `py -3.12 -m pytest -q tests/test_performance.py`
- Pass criteria: `elapsed < 1.0`
- Result: `PASSED` — homepage loaded with 100 tasks in `0.748 seconds`
  under the 1.000-second requirement.
- Rerun for #31 on `0a40498`: `PASSED`. Loading the page 20 times from a running server, with 100
  tasks in local MySQL, took 0.021 to 0.034 seconds (median 0.022). The remote team database will
  be slower; it was not measured.

## Results by category
| Level | Cases | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| Unit | 126 | 126 | 0 | Automated tests that neither request a page nor connect to MySQL. |
| Integration | 250 | 245 | 4 | Automated tests that request a page, connect to MySQL, or both; 60 use MySQL. Includes the 9 smoke cases. The remaining case is the expected failure (D-5). |
| System | 26 | 18 | 8 | The 15 workflows and 11 browser checks below, on a running server with a fresh database made from `schema.sql`. Three browser failures confirm D-1 to D-3 again. |

The automated tests were sorted by what each one did when it ran, not by file name.

**System cases.** Run as scripted HTTP requests, checking the pages and the stored rows.

| # | Workflow | Result |
|---|---|---|
| 1 | Add, edit and delete; deleting leaves every other task unchanged (QR-8) | Pass |
| 2 | Mark complete: records the time, shows the message | Pass (see D-9) |
| 3 | Next shows the earliest unfinished task | Pass |
| 4 | Today and Tomorrow show the right tasks | Pass |
| 5 | Countdown text, including "overdue by" | Pass |
| 6 | Assign categories and filter by one | **Fail** (D-3) |
| 7 | Assign priorities and see their colours | **Fail** (D-1) |
| 8 | Month calendar shows dated tasks and leaves out undated ones | Pass (see D-8) |
| 9 | Month navigation; invalid months give an error page | Pass |
| 10 | Overdue section; tasks sorted by due date | Pass |
| 11 | Export to `.ics` | **Fail** (D-2) |
| 12 | Tasks are still there in a newly started server (QR-2) | Pass |
| 13 | Invalid input: duplicate, blank, bad date, bad priority, missing task, SQL and HTML in a name (QR-6) | Pass (see D-11) |
| 14 | Database unreachable | **Fail** on the calendar (D-4); the home page passes |
| 15 | 100 tasks in under one second (QR-1) | Pass |

**Browser checks.** In a Chromium browser at 1024 px wide, with parts repeated at 1440 px and 375 px.
A script filled in the forms and clicked the controls; the pages were then looked at.

| # | Check | Result |
|---|---|---|
| 1 | Add, edit, complete and delete through the page, with the right message each time | Pass |
| 2 | Delete asks first; cancelling keeps the task | Pass |
| 3 | The countdown ticks every second | Pass |
| 4 | Priority labels can be read and have their colours | **Fail** (D-1): High and Low look empty |
| 5 | Overdue tasks stand out (red, bold countdown) | Pass |
| 6 | Category colours match between the task list and the calendar | Pass (see D-17) |
| 7 | Calendar layout, today's highlight, month navigation | Pass |
| 8 | Category filter | **Fail** (D-3): filtering by Home still shows an overdue School task |
| 9 | Export times, with the browser set to Toronto time | **Fail** (D-2) |
| 10 | Task table layout | **Fail** (D-16) |
| 11 | "Page not found" page; no sideways scrolling of the home page at 375 px | Pass |

**Not tested in this run:** other browsers (QR-7), importing the `.ics` file into a calendar
application, and the team's hosted database. A search of the git history found no `.env` or
certificate file (QR-3); it was not a full secret scan.

## Defects outstanding
Severities follow the test plan and are proposed until the team agrees them. Issue numbers show
the work the defect belongs to.

| ID | Severity | Description | Why it is still open |
|---|---|---|---|
| D-1 | High | Priority labels have no background (#37). High and Low are white text on a white row, so they cannot be read; Medium has lost its colour. `index.html` uses `p_colour`, which is never set. | Came in when `main` was merged into the #29 branch (`3f292b7`): the line that sets `p_colour` was lost. #29 itself was correct up to `085fcd5`. Caught by two tests in `test_priority.py`, but they are skipped without a database. Using `t.priority \| priority_colour` instead made all 30 tests in that file pass in a trial; not committed. |
| D-2 | High | Exported deadlines are wrong (US-12, #23). Local times are written as UTC: a task due 23:59 on 15 December exports as `20261215T235900Z`, which is 18:59 in Waterloo (5 hours early; 4 in summer). | Found in this run. `test_calendar_export_independent.py` expects the wrong value (14:30 as `143000Z`), so it passes. |
| D-3 | Medium | Filtering by category does not filter the Overdue section (US-8, #18 and #25). Filtering by Work still listed an overdue School task. | Found in this run. The section was added after the filter; no test covers both. |
| D-4 | Medium | The calendar returns a bare "Internal Server Error" if the database cannot be reached (UC-6, #19). The home page shows a message. | Found in this run. The smoke suite checks only the home page. |
| D-5 | Medium | One unknown priority in the database empties every home page list except Overdue, with no message (#37). | Known from #30 and kept as an expected failure. The forms reject such values, so it takes a hand-edited row. |
| D-6 | Medium | A due date is required, but US-1 and UC-1 say it is optional. | The code and the requirements disagree; the team must choose one. |
| D-7 | Medium | A task cannot be renamed, which US-2 requires. | Found in #27; moved to the backlog because `update()` finds tasks by name. |
| D-8 | Low | Selecting a date on the calendar does nothing (US-9). | Each day's tasks are already listed in its cell. |
| D-9 | Low | Completing a finished task again replaces its completion time (UC-3, #13). | The button is hidden on finished tasks, so it takes an out-of-date page or a repeated request. |
| D-10 | Low | The filter treats `School` and `school` as two categories, though they share a colour (US-8). | Found in this run. |
| D-11 | Low | A name over 255 characters is refused with "unexpected error", not the reason (QR-6). | Found in this run. Nothing is saved. |
| D-12 | Low | The export covers only the month on screen; US-12 does not mention a limit. | Found in this run. The other months can be exported one at a time. |
| D-13 | Low | Without `FLASK_SECRET_KEY`, the forms return a server error. | Known from #30. The README says to set it. |
| D-14 | Low | Two tests fail on correct code: `test_completed_task_renders_done_without_countdown` and `test_delete_form_uses_post_and_correct_identifier`. Their stand-in for `with_connection` returns one task, which the new Overdue section reads as a list. | Began when #25 was merged. A fault in the tests, not the application. |
| D-15 | Medium | Typing a due date is slow and AM/PM is easy to get wrong (3 of 7 users, #27); Edit is still a small text link (2 of 7). | Still the browser's own date box; only Started was made clearer. |
| D-16 | Low | The task table is cramped. At 1024 px "Medium" splits in two, a finished task's time runs over six lines and "Uncategorized" spills into the next column; at 1440 px the time still wraps. | Found in this run. |
| D-17 | Low | Home and Work get the same blue, so colour alone does not tell them apart (US-7). | Found in this run. The palette is fixed and its colours can repeat. |
| D-18 | Low | A finished task is styled like an unfinished one (US-4); only its Done time and the missing button show it. | Found in this run. |

## Coverage
**Latest (#31):** 98% with branches, on `main` at `0a40498` with MySQL. `app.py` is 97% and every
file in `src/` is 100%. Six lines are not covered: `app.run(debug=True)`, and the body of
`tag_colour()`, which no page uses any more and can be deleted. Neither matters. D-1 to D-4 are all
in code that is covered, or in templates and JavaScript that the figure leaves out: the tests ran
that code without checking it did the right thing.

The rest of this section is the #30 measurement.

Measured on `main` at `089979b` (before) and on the #30 branch (after), with no test database
configured, so database tests were skipped. Branch coverage is on. From `Project/`:

    python3 -m pip install pytest pytest-cov
    python3 -m pytest --cov=app --cov=src --cov-branch --cov-report=term-missing

| File | Before | After |
|---|---|---|
| `app.py` | 79% | 99% |
| `src/priority.py` | 59% | 100% |
| every other file in `src/` | 97-100% | 100% |
| **Total** | **84%** | **99%** |

**What was uncovered, and why it mattered.** The gaps were the add, update and delete routes,
the form parsing behind them, `with_connection()`, and the SQL that saves and reads
priorities. These are the paths that write users' data, and only tests that need a database
ran them, so on a laptop without one nothing checked them. `tests/test_coverage_gaps.py` now
does, using an in-memory table (`tests/fake_db.py`).

**What was still uncovered after #30.** One line: `app.run(debug=True)`, which starts the development
server. It does not matter; starting Flask by hand checks it.

**What the figure does not show.**
- The in-memory table accepts only the queries the application sends, but it is not MySQL. SQL
  syntax, column types and collation are checked only by the database tests.
- `index()` loads tasks differently when `TESTING` is on. Most older page tests turn it on, so
  they do not check the code users run. The #30 tests leave it off.
- To check that the new tests can fail, eight faults were put into the code one at a time (for
  example, a missing `commit()`). `test_coverage_gaps.py` caught all eight, the smoke suite six.
- `overdue()` has no automated test of its results on MySQL: `test_overdue_independent.py` uses
  SQLite. System case 10 ran it on MySQL.
- `test_homepage_loads_100_tasks_using_one_database_query` passes, but the home page now makes two
  queries. The stand-in connection makes the overdue query fail, and the page hides the error.

## Smoke test
Nine cases in `tests/test_smoke.py`. No database or network; under one second. From `Project/`:

    python3 -m pytest -m smoke

Latest #31 run: 9 passed, 0 failed in 0.14 seconds (`python -m pytest -v tests/test_smoke.py`). The suite checked the Tasks and Calendar pages, task creation, editing, completion, deletion, and how the homepage handles a simulated database failure. Run again on `0a40498`: 9 passed in 0.26 seconds.

1. The home page loads with no tasks.
2. The home page lists a stored task with its category and priority.
3. The calendar page loads and shows a task.
4. Adding a task saves it, with its priority.
5. Updating a task saves the change.
6. Mark complete sets the done time and shows the message.
7. Deleting a task removes it and no other.
8. One task can be added, seen, completed and deleted.
9. If the database fails, the home page says so and still loads.

Run it before every push. If it fails, do not run anything else until it is fixed.

## Regression suite
Run before merging to `main` and before tagging a release, with the `SE101_TEST_DB_*` settings
pointing at your own test database. Without them the database tests are skipped, and the run
does not count as a full regression run. From `Project/`:

    python3 -m pytest

| Area | Files in `tests/` |
|---|---|
| Smoke | `test_smoke.py` |
| Six core functions | `test_add.py`, `test_update.py`, `test_delete.py`, `test_next.py`, `test_next_aiven.py`, `test_today.py`, `test_tomorrow.py` |
| Web forms and home page | `test_coverage_gaps.py` |
| Mark complete | `test_complete.py` |
| Categories and filtering | `test_categories.py`, `test_filter_tags_independent.py` |
| Priorities | `test_priority.py` |
| Countdown | `test_countdown.py`, `test_countdown_web.py` |
| Calendar | `test_calendar.py`, `test_calendar_independent.py`, `test_calendar_navigation_independent.py` |
| Calendar export | `test_calendar_export_independent.py` (needs Node.js) |
| Overdue and All Tasks | `test_overdue.py`, `test_overdue_independent.py`, `test_homepage_all_tasks.py` |
| Page layout | `test_ui.py`, `test_ui_layout.py`, `test_ui_layout_independent.py` |
| Database connections | `test_database.py`, `test_db_refactor.py` |
| Performance (QR-1) | `test_performance.py`, `test_performance_independent.py` |

#30 left out `test_next_aiven.py`. Since #29 it uses the test database, so it is now included.

Result on `main` at `0a40498`:

| Run | Passed | Failed | Skipped | Expected failure |
|---|---:|---:|---:|---:|
| With a MySQL test database | 371 | 4 | 0 | 1 |
| Without one | 313 | 2 | 60 | 1 |

The run without a database does not show D-1, because the two tests that catch it are skipped.

| Failing test | Cause |
|---|---|
| `test_page_shows_each_levels_own_colour_next_to_its_task` | D-1 |
| `test_priority_colour_shows_in_every_list_the_task_appears_in` | D-1 |
| `test_completed_task_renders_done_without_countdown` | Test fault (D-14) |
| `test_delete_form_uses_post_and_correct_identifier` | Test fault (D-14) |
| `test_home_page_still_lists_tasks_when_one_has_an_unknown_priority` | Expected failure (D-5) |

The calendar colour and countdown failures recorded in #30 now pass. Set `FLASK_SECRET_KEY` when
running one file at a time: without it, tests in six files fail alone, although most pass in the full
run, where `test_filter_tags_independent.py` sets a key. `test_countdown_web.py` fails alone even
with a key, because it also relies on that file turning on `TESTING`.

## Recommendation
Do not release v1.0 yet. Fix D-1 (from the merge in #29) and D-2 (from #23) first, correct the export test that
expects the wrong time, and repair the two stale tests in D-14 (from #25); all are small changes.
Then rerun the full regression suite with a MySQL test database, repeat system cases 7 and 11 and
browser checks 4 and 9, and import an exported file into a real calendar. If D-1 and D-2
are gone and nothing new fails, we would release. That means the team approving the open medium
defects (D-3 to D-7 and D-15) as known limits, which is reasonable because none of them loses saved
tasks and each has a workaround or an unusual trigger, except D-6, where the requirement or the
form must change.
