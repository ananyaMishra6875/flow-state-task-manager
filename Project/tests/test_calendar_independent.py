"""Independent tests for calendar part 1 (issue 19).

Checks the month grid and placement of tasks from US-9. Navigation and tag
colours belong to part 2 and are deliberately outside this file's scope.

The real Flask route, SQL query and template run. Only the clock and database
connection are replaced. SQLite runs in memory; the adapter below supplies
MySQL's YEAR/MONTH functions and %s placeholders for this SELECT query.
This does not verify Aiven connectivity or full MySQL compatibility.

Run from Project/: python -m pytest tests/test_calendar_independent.py -v
"""

import re
import sqlite3
from datetime import datetime
from html.parser import HTMLParser

import pytest

import app as webapp


class CalendarTable(HTMLParser):
    """Read the displayed day cells, including the tasks inside each cell."""

    def __init__(self, page):
        super().__init__()
        self.rows = []
        self.row = []
        self.cell = None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row:
            self.rows.append(self.row)

    def days(self):
        """Return displayed date numbers; padding cells have no number."""
        return [int(cell.split()[0]) for row in self.rows for cell in row if cell]

    def cell_for(self, day):
        for row in self.rows:
            for cell in row:
                if cell and cell.split()[0] == str(day):
                    return cell
        pytest.fail(f"The calendar has no cell for day {day}")


class TestCursor:
    """Adapt the calendar's read-only MySQL query to the temporary database."""

    __test__ = False

    def __init__(self, database):
        self.cursor = database.cursor()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cursor.close()

    def execute(self, sql, params=()):
        self.cursor.execute(sql.replace("%s", "?"), params)

    def fetchall(self):
        tasks = []
        for row in self.cursor.fetchall():
            task = dict(row)
            for field in ("started", "due", "done"):
                if task[field] is not None:
                    task[field] = datetime.fromisoformat(task[field])
            tasks.append(task)
        return tasks


class TestConnection:
    __test__ = False

    def __init__(self, tasks):
        self.database = sqlite3.connect(":memory:")
        self.database.row_factory = sqlite3.Row
        self.database.create_function(
            "YEAR", 1, lambda value: datetime.fromisoformat(value).year if value else None
        )
        self.database.create_function(
            "MONTH", 1, lambda value: datetime.fromisoformat(value).month if value else None
        )
        self.database.execute(
            "CREATE TABLE ToDoData "
            "(item TEXT, type TEXT, started TEXT, due TEXT, done TEXT)"
        )
        self.database.executemany(
            "INSERT INTO ToDoData VALUES (?, ?, ?, ?, ?)", tasks
        )

    def cursor(self):
        return TestCursor(self.database)

    def close(self):
        self.database.close()


@pytest.fixture
def calendar_page(monkeypatch):
    """Request a real calendar page using chosen dates and temporary tasks."""

    def get_page(year=2026, month=11, tasks=()):
        class FixedDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(year, month, 15, 12)

        monkeypatch.setattr(webapp, "datetime", FixedDatetime)
        monkeypatch.setattr(webapp, "connect", lambda: TestConnection(tasks))
        monkeypatch.setitem(webapp.app.config, "TESTING", True)

        with webapp.app.test_client() as client:
            response = client.get("/calendar")

        assert response.status_code == 200
        return response.get_data(as_text=True)

    return get_page


def task(item, due):
    """An unfinished task, in the same five-field order used by the app."""
    return (item, "School", "2026-01-01 09:00:00", due, None)


def test_empty_month_still_displays_heading_and_weekdays(calendar_page):
    page = calendar_page()
    heading = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)

    assert heading is not None
    assert "November 2026" in heading.group(1)
    assert re.findall(r"<th[^>]*>\s*(.*?)\s*</th>", page) == [
        "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"
    ]
    assert CalendarTable(page).days() == list(range(1, 31))


@pytest.mark.parametrize(
    "year, month, last_day, first_column, week_count",
    [
        (2026, 11, 30, 6, 6),  # Sunday start; six calendar rows.
        (2027, 2, 28, 0, 4),   # Monday start; exactly four weeks.
        (2028, 2, 29, 1, 5),   # Leap-year February includes the 29th.
        (2027, 1, 31, 4, 5),   # A 31-day month at the start of a year.
        (2026, 4, 30, 2, 5),   # A 30-day month starting on Wednesday.
    ],
)
def test_rendered_grid_has_correct_days_and_alignment(
    calendar_page, year, month, last_day, first_column, week_count
):
    grid = CalendarTable(calendar_page(year, month))

    assert len(grid.rows) == week_count
    assert all(len(row) == 7 for row in grid.rows)
    assert grid.days() == list(range(1, last_day + 1))
    assert grid.rows[0][:first_column] == [""] * first_column
    assert grid.rows[0][first_column] == "1"
    final_position = first_column + last_day
    cells = [cell for row in grid.rows for cell in row]
    assert all(cell == "" for cell in cells[final_position:])


def test_task_appears_in_its_due_date_cell_only(calendar_page):
    grid = CalendarTable(calendar_page(tasks=[
        task("Chemistry assignment", "2026-11-12 14:30:00")
    ]))

    assert "Chemistry assignment" in grid.cell_for(12)
    assert sum("Chemistry assignment" in cell for row in grid.rows for cell in row) == 1


def test_multiple_tasks_share_the_same_date_cell(calendar_page):
    grid = CalendarTable(calendar_page(tasks=[
        task("Morning lecture", "2026-11-12 08:00:00"),
        task("Evening quiz", "2026-11-12 23:59:59"),
    ]))

    assert "Morning lecture" in grid.cell_for(12)
    assert "Evening quiz" in grid.cell_for(12)


def test_tasks_on_first_and_last_days_are_displayed(calendar_page):
    grid = CalendarTable(calendar_page(tasks=[
        task("Start of month", "2026-11-01 00:00:00"),
        task("End of month", "2026-11-30 23:59:59"),
    ]))

    assert "Start of month" in grid.cell_for(1)
    assert "End of month" in grid.cell_for(30)


def test_tasks_from_other_months_or_years_are_excluded(calendar_page):
    page = calendar_page(tasks=[
        task("Current month task", "2026-11-12 09:00:00"),
        task("Previous month task", "2026-10-12 09:00:00"),
        task("Next month task", "2026-12-12 09:00:00"),
        task("Other year task", "2025-11-12 09:00:00"),
    ])

    assert "Current month task" in CalendarTable(page).cell_for(12)
    assert "Previous month task" not in page
    assert "Next month task" not in page
    assert "Other year task" not in page


def test_task_without_due_date_is_not_placed_on_calendar(calendar_page):
    page = calendar_page(tasks=[
        task("Undated task", None),
        task("Dated task", "2026-11-12 09:00:00"),
    ])

    assert "Undated task" not in page
    assert "Dated task" in CalendarTable(page).cell_for(12)


def test_leap_day_task_appears_on_february_29(calendar_page):
    grid = CalendarTable(calendar_page(2028, 2, tasks=[
        task("Leap day deadline", "2028-02-29 23:59:59")
    ]))

    assert "Leap day deadline" in grid.cell_for(29)
