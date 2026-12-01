"""Independent tests for calendar part 2: month navigation and tag colours (#20).

Written from the issue's "done when" list and the MR's acceptance criteria, not from
the code:
  1. "Previous month" shows the previous month; "Next month" shows the next one.
  2. Navigation works across years (December <-> January).
  3. Tasks appear in the month they are due, whichever month is shown.
  4. Tasks with the same tag use the same colour; tasks without a tag are grey.
  5. Invalid month or year values are rejected.

The real Flask route and template run. Only the clock and the database are replaced:
the fake database returns the tasks due in the year and month the route asks for, so
these tests also check that the route asks for the month being shown.

Run from Project/: python -m pytest tests/test_calendar_navigation_independent.py -v
"""

import calendar
import html
import re
from datetime import datetime

import pytest

import app as webapp

GREY = "#e5e7eb"


# fakes

class FakeCursor:
    def __init__(self, database):
        self.database = database

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.database.queries.append(tuple(params))
        year, month = params
        self.rows = [dict(t) for t in self.database.tasks
                     if t["due"] is not None
                     and (t["due"].year, t["due"].month) == (year, month)]

    def fetchall(self):
        return self.rows


class FakeDatabase:
    def __init__(self):
        self.tasks = []
        self.queries = []

    def connect(self):
        database = self

        class Connection:
            open = True

            def cursor(self):
                return FakeCursor(database)

            def close(self):
                self.open = False

        return Connection()


@pytest.fixture
def db(monkeypatch):
    """A fake database, with the clock fixed at 15 November 2026."""
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 15, 12, 0)

    database = FakeDatabase()
    monkeypatch.setattr(webapp, "datetime", FixedDatetime)
    monkeypatch.setattr(webapp, "connect", database.connect)
    monkeypatch.setitem(webapp.app.config, "TESTING", True)
    return database


@pytest.fixture
def client(db):
    return webapp.app.test_client()


def task(item, due, tag="School"):
    return {"item": item, "type": tag, "started": datetime(2026, 1, 1, 9, 0),
            "due": due, "done": None}


# helpers

def get(client, url):
    response = client.get(url)
    assert response.status_code == 200, f"{url} returned {response.status_code}"
    return response.get_data(as_text=True)


def heading(page):
    return re.search(r"<h1[^>]*>\s*(.*?)\s*</h1>", page, re.S).group(1)


def link(page, text):
    """The href of the link whose text is `text`, or None if there is no such link."""
    for href, label in re.findall(r'<a[^>]*href="([^"]*)"[^>]*>\s*(.*?)\s*</a>', page, re.S):
        if label == text:
            return html.unescape(href)
    return None


def follow(client, page, text):
    href = link(page, text)
    assert href is not None, f'no "{text}" link on the page'
    return get(client, href)


def task_colours(page):
    """{task name: background colour} for every task shown on the calendar."""
    found = re.findall(
        r'<div class="task" style="background-color: ([^"]*)">\s*([^<(]*?)\s*(?:<small>|</div>)',
        page)
    return {name: colour.strip() for colour, name in found}


# criterion 1: previous and next month

def test_calendar_opens_on_the_current_month_with_both_links(client):
    page = get(client, "/calendar")

    assert heading(page) == "November 2026"
    assert link(page, "Previous month") is not None
    assert link(page, "Next month") is not None


def test_next_month_shows_the_following_month(client):
    page = follow(client, get(client, "/calendar"), "Next month")

    assert heading(page) == "December 2026"


def test_previous_month_shows_the_month_before(client):
    page = follow(client, get(client, "/calendar"), "Previous month")

    assert heading(page) == "October 2026"


def test_next_then_previous_comes_back_to_the_same_month(client):
    page = follow(client, get(client, "/calendar?year=2026&month=6"), "Next month")
    page = follow(client, page, "Previous month")

    assert heading(page) == "June 2026"


def test_moving_through_a_whole_year_visits_every_month_once(client):
    page = get(client, "/calendar?year=2026&month=1")
    seen = [heading(page)]
    for _ in range(12):
        page = follow(client, page, "Next month")
        seen.append(heading(page))

    assert seen == [f"{name} 2026" for name in calendar.month_name[1:]] + ["January 2027"]


# criterion 2: across years

def test_next_month_from_december_is_january_of_the_next_year(client):
    page = follow(client, get(client, "/calendar?year=2026&month=12"), "Next month")

    assert heading(page) == "January 2027"


def test_previous_month_from_january_is_december_of_the_year_before(client):
    page = follow(client, get(client, "/calendar?year=2027&month=1"), "Previous month")

    assert heading(page) == "December 2026"


def test_earliest_supported_month_has_no_previous_link(client):
    page = get(client, "/calendar?year=1&month=1")

    assert link(page, "Previous month") is None
    assert link(page, "Next month") is not None


def test_latest_supported_month_has_no_next_link(client):
    page = get(client, "/calendar?year=9999&month=12")

    assert link(page, "Next month") is None
    assert link(page, "Previous month") is not None


# criterion 3: tasks appear in the month they are due

def test_navigating_shows_the_new_months_tasks_only(client, db):
    db.tasks = [task("November essay", datetime(2026, 11, 20, 23, 59)),
                task("December exam", datetime(2026, 12, 9, 9, 0))]

    page = follow(client, get(client, "/calendar"), "Next month")

    assert "December exam" in page
    assert "November essay" not in page


def test_route_asks_the_database_for_the_month_shown(client, db):
    get(client, "/calendar?year=2027&month=3")

    assert db.queries == [(2027, 3)]


def test_task_due_in_january_appears_after_crossing_the_year(client, db):
    db.tasks = [task("New year deadline", datetime(2027, 1, 1, 0, 0))]

    page = follow(client, get(client, "/calendar?year=2026&month=12"), "Next month")

    assert "New year deadline" in page


def test_task_in_a_leap_february_appears_on_the_29th(client, db):
    db.tasks = [task("Leap day lab", datetime(2028, 2, 29, 17, 0))]

    page = follow(client, get(client, "/calendar?year=2028&month=1"), "Next month")

    cell = page[page.index("<strong>29</strong>"):]
    cell = cell[:cell.index("</td>")]
    assert "Leap day lab" in cell


# criterion 4: tag colours

def test_tasks_with_the_same_tag_share_a_colour(client, db):
    db.tasks = [task("Essay", datetime(2026, 11, 3), "School"),
                task("Lab", datetime(2026, 11, 20), "School")]

    colours = task_colours(get(client, "/calendar"))

    assert colours["Essay"] == colours["Lab"]


def test_tag_colour_ignores_case_and_surrounding_spaces(client, db):
    db.tasks = [task("Essay", datetime(2026, 11, 3), "School"),
                task("Lab", datetime(2026, 11, 4), " school "),
                task("Quiz", datetime(2026, 11, 5), "SCHOOL")]

    colours = task_colours(get(client, "/calendar"))

    assert colours["Essay"] == colours["Lab"] == colours["Quiz"]


def test_a_tag_keeps_its_colour_in_every_month(client, db):
    db.tasks = [task("Essay", datetime(2026, 11, 3), "School"),
                task("Exam", datetime(2026, 12, 9), "School")]

    november = task_colours(get(client, "/calendar"))
    december = task_colours(get(client, "/calendar?year=2026&month=12"))

    assert november["Essay"] == december["Exam"]


def test_different_tags_are_not_all_the_same_colour(client, db):
    tags = ["School", "Work", "Gym", "Club", "Personal"]
    db.tasks = [task(f"Task {n}", datetime(2026, 11, n + 1), tag)
                for n, tag in enumerate(tags)]

    colours = task_colours(get(client, "/calendar"))

    assert len(set(colours.values())) > 1
    assert GREY not in colours.values()


@pytest.mark.parametrize("tag", [None, "", "   "])
def test_task_without_a_tag_is_grey_with_no_tag_label(client, db, tag):
    db.tasks = [task("Untagged", datetime(2026, 11, 3), tag)]

    page = get(client, "/calendar")

    assert task_colours(page) == {"Untagged": GREY}
    assert "<small>" not in page


def test_tag_is_shown_beside_the_task_name(client, db):
    db.tasks = [task("Essay", datetime(2026, 11, 3), "  ECE 105 ")]

    page = get(client, "/calendar")

    assert re.search(r"Essay\s*<small>\(ECE 105\)</small>", page)


def test_tag_and_task_names_are_escaped(client, db):
    db.tasks = [task("<b>Essay</b>", datetime(2026, 11, 3), "<script>x</script>")]

    page = get(client, "/calendar")

    assert "<script>x" not in page
    assert "<b>Essay" not in page
    assert "&lt;script&gt;" in page


def test_calendar_uses_the_same_colour_as_the_task_list(client, db):
    # US-9: "Category colours are displayed consistently in the calendar." The task
    # list's colours come from src/category.py (#17); this runs once #17 is merged.
    category = pytest.importorskip(
        "src.category", reason="needs the category colours from #17 (not merged yet)")
    db.tasks = [task("Essay", datetime(2026, 11, 3), "School"),
                task("Shift", datetime(2026, 11, 4), "Work")]

    colours = task_colours(get(client, "/calendar"))

    assert colours["Essay"] == category.category_colour("School")
    assert colours["Shift"] == category.category_colour("Work")


# criterion 5: invalid values are rejected

@pytest.mark.parametrize("query", [
    "month=0&year=2026",
    "month=13&year=2026",
    "month=-1&year=2026",
    "month=abc&year=2026",
    "month=&year=2026",
    "month=6.5&year=2026",
    "month=6&year=0",
    "month=6&year=10000",
    "month=6&year=twenty",
    "month=6",
    "year=2026",
])
def test_invalid_month_or_year_is_rejected(client, db, query):
    response = client.get(f"/calendar?{query}")

    assert response.status_code == 400
    assert db.queries == [], "an invalid request must not reach the database"


def test_rejected_request_explains_what_is_wrong(client):
    page = client.get("/calendar?year=2026&month=13").get_data(as_text=True)

    assert "valid calendar year and month" in page
