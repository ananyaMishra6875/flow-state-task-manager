# Test Report — Team [NN]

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

## Summary
*Is this software fit to release? Answer in the first two sentences, then justify it.*

## Results by category
| Level | Cases | Passed | Failed | Notes |
|---|---|---|---|---|
| Unit | | | | |
| Integration | | | | |
| System | | | | |

## Defects outstanding
| ID | Severity | Description | Why it is still open |
|---|---|---|---|

## Coverage
*The figure, and then the interesting part: which lines are not covered, and does it
matter? High coverage means your tests execute the code, not that they check it does the
right thing.*

## Smoke test
*The smallest set of cases that tells you a build is fundamentally alive. It should run in
seconds. List them.*

## Regression suite
*What you would run before shipping a change. As much coverage as possible without
pointless duplication.*

## Recommendation
*What should happen next, given the results above. If you would release: what known risks are you
accepting, and why are they acceptable? If you would not: what must be fixed first (the issue
numbers), and what would you test again before deciding? Three to five sentences, consistent with
your Summary.*
