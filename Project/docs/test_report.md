# Test Report — Team 12

## Summary
We recommend holding the release until the regression suite has been run on the release candidate with a dedicated MySQL test database. The #30 run reported 223 passed, 2 failed, 55 skipped, and 1 expected failure, with 99% coverage measured without a test database.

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


## Results by category
| Level | Cases | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| Unit | — | — | — | Current totals still to be verified. |
| Integration | 9 | 9 | 0 | Latest Flask smoke run with a simulated database. |
| System | — | — | — | Current totals still to be verified. |

## Defects outstanding
| ID | Severity | Description | Why it is still open |
|---|---|---|---|

## Coverage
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

**What is still uncovered.** One line: `app.run(debug=True)`, which starts the development
server. It does not matter; starting Flask by hand checks it.

**What the figure does not show.**
- The in-memory table accepts only the queries the application sends, but it is not MySQL. SQL
  syntax, column types and collation are checked only by the database tests.
- `index()` loads tasks differently when `TESTING` is on. Most older page tests turn it on, so
  they do not check the code users run. The #30 tests leave it off.
- To check that the new tests can fail, eight faults were put into the code one at a time (for
  example, a missing `commit()`). `test_coverage_gaps.py` caught all eight, the smoke suite six.

## Smoke test
Nine cases in `tests/test_smoke.py`. No database or network; under one second. From `Project/`:

    python3 -m pytest -m smoke

Latest #31 run: 9 passed, 0 failed in 0.14 seconds (`python -m pytest -v tests/test_smoke.py`). The suite checked the Tasks and Calendar pages, task creation, editing, completion, deletion, and how the homepage handles a simulated database failure.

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

    python3 -m pytest --ignore=tests/test_next_aiven.py

| Area | Files in `tests/` |
|---|---|
| Smoke | `test_smoke.py` |
| Six core functions | `test_add.py`, `test_update.py`, `test_delete.py`, `test_next.py`, `test_today.py`, `test_tomorrow.py` |
| Web forms and home page | `test_coverage_gaps.py` |
| Mark complete | `test_complete.py` |
| Categories and filtering | `test_categories.py`, `test_filter_tags_independent.py` |
| Priorities | `test_priority.py` |
| Countdown | `test_countdown.py`, `test_countdown_web.py` |
| Calendar | `test_calendar.py`, `test_calendar_independent.py`, `test_calendar_navigation_independent.py` |
| Database connections | `test_database.py`, `test_db_refactor.py` |
| Performance (QR-1) | `test_performance.py`, `test_performance_independent.py` |

Left out: `test_next_aiven.py`. It repeats `test_next.py` on a personal database, reads the
`SE101_DB_*` settings instead of the test ones, and its table definition has a typo (`WARCHAR`).

Result of that command on the #30 branch without a test database: **223 passed, 2 failed, 55
skipped, 1 expected failure**. The skipped database tests still need a run. Known problems:

| Where | Problem |
|---|---|
| `test_calendar_uses_the_same_colour_as_the_task_list` | Fails: the calendar and the task list colour a category differently (US-9). Passes once !26 is merged. |
| `test_countdown_template_filter` | Fails: its due date is fixed at 2026-11-12, now past. A fault in the test, not the code. |
| `test_home_page_still_lists_tasks_when_one_has_an_unknown_priority` | Expected failure: one unknown priority stored in the database empties the whole home page, with no message. The forms reject such values, so it takes a hand-edited row. |
| `test_complete_works_with_the_app_as_configured` | Passes in the full run but fails alone if `FLASK_SECRET_KEY` is not set: `test_filter_tags_independent.py` sets a key for every test after it is imported. Without the key, the app's forms return a server error. |

## Recommendation
Hold the release for now. All nine smoke tests passed, but the release candidate still needs a full regression run against a dedicated MySQL test database. Recheck the calendar and countdown failures recorded in #30, then use the new results to decide whether to release.
