# Flow State

Flow State is a browser-based task manager built by Team 12 for SE 101 at the University of
Waterloo. It helps students organize tasks, deadlines, categories, and priorities.

## Features

- Create, edit, complete, and delete tasks
- View upcoming and all tasks
- Filter by category and see deadlines on a calendar
- View Next, Today, Tomorrow, Overdue, and All Tasks
- Navigate tasks by calendar month and export dated tasks to an `.ics` calendar file
- Assign High, Medium, Low, or no priority

## Setup and running

See [Project/HOW-TO-RUN.md](Project/HOW-TO-RUN.md) for installation, database configuration,
and commands for running the application.

## Testing

The automated tests are in [Project/tests](Project/tests). Database-backed tests use an isolated
test database and are skipped when test database credentials are not configured.

## Team

- Daniel (@d527wang1) — Built the Today view and the calendar view, including task placement on due dates and category colours.
- Ali (@aabzakh1) — Implemented task creation and categories, including duplicate-name validation, and built the Tomorrow view. Also added the calendar month-name heading and link back to the task view.
- Noor (@nalmubar1) — Built the Overdue section and task sorting, with the update functionality used to change due dates. Also implemented calendar month navigation and tested boundary behavior across dates and years.
- Joshua (@jmbyju1) — Built the Next-task selection, priority levels, live countdowns, and iCalendar export. Added independent export coverage for valid dates, formatting, and empty calendars.
- Ananya Mishra (@a83mishr1) — Built task completion, category filtering, and deletion, including confirmation before deletion. Refactored database connection handling and test helpers, optimized the 100-task homepage load, and added the All Tasks view.

## Licensing

Built as a team course project for SE 101 at the University of Waterloo.

Team 12 has agreed to publish this project's original team-authored software and original
documentation under the [MIT License](LICENSE).

This MIT grant does not cover course-provided materials or third-party software and assets.
Those materials remain subject to their original course or dependency licences.
