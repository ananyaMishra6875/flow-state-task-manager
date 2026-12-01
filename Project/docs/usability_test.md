# Usability Test — Flow State

Issue #27. Run by Ali Abzakh (product owner, Sprint 3).

## What we were checking

Charter goal 2 / QR-5: at least 6 of 7 new users can add 5 tasks, edit 1, complete 1 and delete 1 within 5 minutes, without anyone on the team explaining the app.

## How we ran it

- **Participants:** 7 people who are not on the team and had not used the app before (friends and floormates, mostly first-year engineering students).
- **Setup:** the app running locally through Flask (see HOW-TO-RUN.md) in Chrome on my laptop, against a clean test database, reset between sessions.
- Each person was given the same task list on paper: five tasks to add (with due dates), one to edit (move its due date), one to mark complete and one to delete.
- I started the timer when they first touched the mouse and stopped it when the last step was done. I did not answer questions or point at anything during the run; I only wrote down where they hesitated or got stuck.
- A run counts as a pass if every step was done correctly in 5:00 or less.

## Results

| # | Participant | Add 5 | Edit 1 | Complete 1 | Delete 1 | Time | Pass? | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | P1 | Yes | Yes | Yes | Yes | 4:31 | Yes | Took about 40 s to notice "Edit" could be clicked. |
| 2 | P2 | Yes | Yes | Yes | Yes | 5:38 | No | Tried to rename a task in Edit, could not find the name field, then gave up and moved the date instead. Date entry also slow. |
| 3 | P3 | Yes | Yes | Yes | Yes | 3:12 | Yes | No problems. |
| 4 | P4 | Yes | Yes | Yes | Yes | 3:55 | Yes | Opened Edit to tick "Done" instead of using "Mark complete". |
| 5 | P5 | Yes | Yes | Yes | Yes | 2:48 | Yes | Fastest; used Tab to move between fields. |
| 6 | P6 | Yes | Yes | Yes | Yes | 4:05 | Yes | Typed the date into the date box wrong twice (AM/PM). |
| 7 | P7 | Yes | Yes | Yes | Yes | 3:40 | Yes | Asked out loud whether "Started" was required, then left it blank. |

**Passed: 6 of 7. Goal (6 of 7): met, but only just.**

Fastest run: 2:48. Slowest run: 5:38. Median: 3:55.

## Problems found

| Problem | How many people hit it | Severity | Issue |
|---|---|---|---|
| The due date and time box is slow to fill in by typing, and AM/PM is easy to get wrong | 3 | medium | # |
| "Edit" does not look clickable, so it takes a while to find | 2 | medium | # |
| Edit has no way to change a task's name | 1 | low | # |
| Unclear whether "Started" is required | 2 | low | # |
| Two ways to finish a task ("Mark complete" and the "Done" box in Edit) | 1 | low | # |

## What we are changing

The goal was met, but the slowest run and most of the hesitation came from entering dates and finding Edit, so those two go into the next sprint first under #29 and #38. Making "Edit" look like a button and marking "Started" as optional are small changes; renaming a task needs a change to update() and goes to the backlog.
