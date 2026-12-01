"""Tests for important code that the rest of the suite left uncovered (#30).

Found with pytest --cov: without a test database, nothing ran the add, update and delete
routes, the form parsing behind them, with_connection(), or the SQL in src/priority.py.
None of these tests needs a database.
"""

from datetime import date, datetime, time, timedelta

import pymysql
import pytest

import app as webapp
from fake_db import FakeDatabase
from src import database
from src.priority import get_priorities, set_priority
import src.priority as priority_module

DUE = datetime(2026, 11, 20, 23, 59)
DUE_INPUT = "2026-11-20T23:59"
NOW = datetime(2026, 11, 10, 8, 30)


@pytest.fixture
def db(monkeypatch):
    fake = FakeDatabase()
    fake.install(monkeypatch, webapp)
    monkeypatch.setattr(webapp, "now", lambda: NOW)
    return fake


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setitem(webapp.app.config, "SECRET_KEY", "test-only-secret")
    monkeypatch.setitem(webapp.app.config, "TESTING", False)
    monkeypatch.setitem(webapp.app.config, "PERFORMANCE_TESTING", False)
    return webapp.app.test_client()


def post(client, path, **form):
    """Send a form; return the flash messages. The app must always redirect home."""
    response = client.post(path, data=form)
    assert (response.status_code, response.location) == (302, "/")
    with client.session_transaction() as session:
        return [message for _, message in session.get("_flashes", [])]


# connections

def test_connect_asks_for_dict_rows_and_matched_row_counts(monkeypatch):
    asked = {}
    monkeypatch.setattr(webapp, "database_connect", lambda **options: asked.update(options))

    webapp.connect()

    # found_rows matters: without it, saving a task unchanged looks like "does not exist"
    assert asked == {"cursorclass": pymysql.cursors.DictCursor, "found_rows": True}


def test_database_connect_adds_no_options_by_default(monkeypatch):
    for name, value in [("HOST", "localhost"), ("PORT", "3306"), ("USER", "u"),
                        ("PASSWORD", "p"), ("NAME", "todo_test")]:
        monkeypatch.setenv("SE101_DB_" + name, value)
    monkeypatch.delenv("SE101_DB_CA", raising=False)
    asked = {}
    monkeypatch.setattr(database.pymysql, "connect", lambda **options: asked.update(options))

    database.connect()

    assert asked == {"host": "localhost", "port": 3306, "user": "u", "password": "p",
                     "database": "todo_test", "ssl": None}


def test_with_connection_passes_arguments_then_connection_and_closes(db):
    result = webapp.with_connection(lambda a, b, connection: (a, b, connection.open), 1, 2)

    assert result == (1, 2, True)
    assert db.all_closed


def test_with_connection_closes_after_an_error(db):
    def fail(connection):
        raise ValueError("no")

    with pytest.raises(ValueError, match="no"):
        webapp.with_connection(fail)
    assert db.all_closed


def test_with_connection_does_not_close_twice(db):
    webapp.with_connection(lambda connection: connection.close())   # the fake refuses a 2nd

    assert db.all_closed


# helpers

def test_as_dict_accepts_both_row_formats():
    as_tuple = ("Essay", "school", NOW, DUE, None, "High")
    as_row = {"item": "Essay", "type": "school", "started": NOW, "due": DUE, "done": None,
              "priority": "High"}

    assert webapp.as_dict(as_tuple) == as_row
    assert webapp.as_dict(as_row) is as_row


@pytest.mark.parametrize("value", [None, "", "   "])
def test_parse_dt_blank_is_none(value):
    assert webapp.parse_dt(value) is None


def test_parse_dt_reads_the_browser_format():
    assert webapp.parse_dt(" 2026-11-20T23:59 ") == DUE


def test_parse_dt_rejects_nonsense():
    with pytest.raises(ValueError):
        webapp.parse_dt("soon")


@pytest.mark.parametrize("template_filter", [webapp.dt_input, webapp.dt_show, webapp.dt_iso])
def test_date_filters_show_nothing_for_no_date(template_filter):
    assert template_filter(None) == ""


# POST /add

def test_add_saves_every_field_trimmed(client, db):
    messages = post(client, "/add", item="  Essay ", type=" school ", due=DUE_INPUT,
                    started="2026-11-01T09:00", priority="high")

    assert messages == ["Task added."]
    assert db.get("Essay") == {"item": "Essay", "type": "school", "done": None, "due": DUE,
                               "started": datetime(2026, 11, 1, 9), "priority": "High"}
    assert db.all_closed


def test_add_with_blank_started_uses_now_and_blank_priority_stays_empty(client, db):
    post(client, "/add", item="Essay", due=DUE_INPUT, started="", priority="")

    assert db.get("Essay")["started"] == NOW
    assert db.get("Essay")["priority"] is None


@pytest.mark.parametrize("form, reason", [
    ({"item": "", "due": DUE_INPUT}, "item cannot be empty"),
    ({"item": "   ", "due": DUE_INPUT}, "item cannot be empty"),
    ({"due": DUE_INPUT}, "item cannot be empty"),
    ({"item": "Essay", "due": ""}, "a due date is required"),
    ({"item": "Essay"}, "a due date is required"),
    ({"item": "Essay", "due": "soon"}, "Invalid isoformat string"),
    ({"item": "Essay", "due": DUE_INPUT, "started": "soon"}, "Invalid isoformat string"),
    ({"item": "Essay", "due": DUE_INPUT, "priority": "Urgent"}, "priority must be one of"),
])
def test_add_rejects_bad_input_and_saves_nothing(client, db, form, reason):
    [message] = post(client, "/add", **form)

    assert message.startswith("Could not add task: ")
    assert reason in message
    assert db.rows == {}


def test_add_duplicate_keeps_the_first_task(client, db):
    original = dict(db.store("Essay", type="school", due=DUE, priority="Low"))

    [message] = post(client, "/add", item="ESSAY", type="other", due=DUE_INPUT, priority="High")

    assert message.startswith("Could not add task:")
    assert "already exists" in message
    assert db.rows == {"essay": original}
    assert db.all_closed


# POST /update

def test_update_changes_only_the_named_task(client, db):
    db.store("Essay", type="school", due=DUE, priority="Low")
    other = dict(db.store("Lab", type="school", due=DUE, priority="High"))

    messages = post(client, "/update", item="Essay", type="English", due="2026-12-01T10:00",
                    started="2026-11-01T09:00", priority="Medium")

    assert messages == ["Task updated."]
    assert db.get("Essay") == {"item": "Essay", "type": "English", "done": None,
                               "due": datetime(2026, 12, 1, 10),
                               "started": datetime(2026, 11, 1, 9), "priority": "Medium"}
    assert db.get("Lab") == other


def test_update_blank_priority_clears_it(client, db):
    db.store("Essay", due=DUE, priority="High")

    post(client, "/update", item="Essay", due=DUE_INPUT, priority="")

    assert db.get("Essay")["priority"] is None


@pytest.mark.parametrize("form, expected", [
    ({"done": "on"}, NOW),                                                # newly done
    ({"done": "on", "done_at": "2026-11-05T10:00"}, datetime(2026, 11, 5, 10)),   # kept
    ({"done_at": "2026-11-05T10:00"}, None),                              # box cleared
])
def test_update_done_box(client, db, form, expected):
    db.store("Essay", due=DUE, done=datetime(2026, 11, 5, 10))

    post(client, "/update", item="Essay", due=DUE_INPUT, **form)

    assert db.get("Essay")["done"] == expected


@pytest.mark.parametrize("form, reason", [
    ({"item": "Unknown", "due": DUE_INPUT}, "does not exist"),
    ({"item": "", "due": DUE_INPUT}, "item cannot be empty"),
    ({"item": "Essay", "due": ""}, "a due date is required"),
    ({"item": "Essay", "due": DUE_INPUT, "priority": "Urgent"}, "priority must be one of"),
])
def test_update_rejects_bad_input_and_changes_nothing(client, db, form, reason):
    original = dict(db.store("Essay", type="school", due=DUE, priority="Low"))

    [message] = post(client, "/update", **form)

    assert message.startswith("Could not update task: ")
    assert reason in message
    assert db.rows == {"essay": original}
    assert db.all_closed


# POST /delete

def test_delete_removes_only_the_named_task(client, db):
    db.store("Essay", due=DUE)
    db.store("Lab", due=DUE)

    assert post(client, "/delete", item=" Essay ") == ["Task deleted."]
    assert list(db.rows) == ["lab"]
    assert db.all_closed


@pytest.mark.parametrize("form, reason", [
    ({"item": "Unknown"}, "does not exist"),
    ({"item": "  "}, "item cannot be empty"),
    ({}, "item cannot be empty"),
])
def test_delete_rejects_bad_input_and_removes_nothing(client, db, form, reason):
    db.store("Essay", due=DUE)

    [message] = post(client, "/delete", **form)

    assert message.startswith("Could not delete task: ")
    assert reason in message
    assert list(db.rows) == ["essay"]
    assert db.all_closed


# every form, when the database fails

@pytest.mark.parametrize("path, failure", [
    ("/add", "Could not add task"),
    ("/update", "Could not update task"),
    ("/delete", "Could not delete task"),
    ("/complete", "Could not complete task"),
])
def test_database_failure_is_reported_without_details(client, db, path, failure):
    db.fail_with = RuntimeError("secret host name")

    [message] = post(client, path, item="Essay", due=DUE_INPUT)

    assert message == f"{failure}: unexpected error (see the server log)"
    assert db.all_closed


@pytest.mark.parametrize("path", ["/add", "/update", "/delete", "/complete"])
def test_opening_a_form_address_directly_changes_nothing(client, db, path):
    db.store("Essay", due=DUE)

    assert client.get(path).status_code == 405
    assert list(db.rows) == ["essay"]


# load_homepage_tasks(): what users see on the home page

def at(days, hour=12):
    return datetime.combine(date.today() + timedelta(days=days), time(hour))


def names(tasks):
    return [task["item"] for task in tasks]


def test_home_page_groups_tasks(db):
    db.store("late today", due=at(0, 20))
    db.store("early today", due=at(0, 1))
    db.store("tomorrow", due=at(1))
    db.store("next week", due=at(7))
    db.store("finished", due=at(0), done=at(0))
    db.store("no due date")

    today, tomorrow, upcoming, everything = webapp.load_homepage_tasks()

    assert names(today) == ["early today", "late today"]
    assert names(tomorrow) == ["tomorrow"]
    assert names(upcoming) == ["early today"]
    assert names(everything) == ["early today", "finished", "late today", "tomorrow",
                                 "next week", "no due date"]
    assert db.all_closed


def test_home_page_next_task_tie_goes_to_priority_then_name(db):
    for item, priority in [("a none", None), ("b low", "Low"), ("d high", "High"),
                           ("c high", "High")]:
        db.store(item, due=at(1), priority=priority)

    assert names(webapp.load_homepage_tasks()[2]) == ["c high"]


@pytest.mark.xfail(strict=True, reason="known bug: _priority_sort_key() raises ValueError, "
                                       "and safe() then shows an empty page with no message")
def test_home_page_still_lists_tasks_when_one_has_an_unknown_priority(client, db):
    # priority.py: bad data in the database "is treated as no priority, so the task
    # still displays"
    db.store("Essay", due=at(1), priority="High")
    db.store("Lab", due=at(1), priority="Urgent")

    page = client.get("/").get_data(as_text=True)

    assert "Essay" in page
    assert "Lab" in page


def test_home_page_accepts_plain_dates(db):
    db.store("today", due=date.today())

    assert names(webapp.load_homepage_tasks()[0]) == ["today"]


def test_home_page_with_nothing_pending(db):
    db.store("finished", due=at(0), done=at(0))
    db.store("no due date")

    *pending, everything = webapp.load_homepage_tasks()

    assert pending == [[], [], []]
    assert names(everything) == ["finished", "no due date"]


def test_home_page_closes_its_connection_after_an_error(db):
    db.fail_with = RuntimeError("down")

    with pytest.raises(RuntimeError):
        webapp.load_homepage_tasks()
    assert db.all_closed


# src/priority.py: saving and reading priorities

@pytest.mark.parametrize("given, stored", [("high", "High"), (" LOW ", "Low"),
                                           (None, None), ("  ", None)])
def test_set_priority_saves_the_standard_spelling(db, given, stored):
    db.store("Essay", priority="Medium")
    connection = db.connect()

    set_priority("Essay", given, connection)

    assert db.get("Essay")["priority"] == stored
    assert connection.open                       # a borrowed connection stays open


def test_set_priority_unknown_task_rolls_back(db):
    db.store("Essay", priority="Medium")
    connection = db.connect()

    with pytest.raises(ValueError, match="does not exist"):
        set_priority("Lab", "High", connection)

    assert (connection.commits, connection.rollbacks) == (0, 1)
    assert connection.open


def test_set_priority_bad_level_never_opens_a_connection(db, monkeypatch):
    monkeypatch.setattr(priority_module, "connect", db.connect)

    with pytest.raises(ValueError, match="priority must be one of"):
        set_priority("Essay", "Urgent")
    assert db.connections == []


def test_set_priority_closes_a_connection_it_opened(db, monkeypatch):
    asked = {}

    def connect(**options):
        asked.update(options)
        return db.connect()

    monkeypatch.setattr(priority_module, "connect", connect)
    db.store("Essay")

    set_priority("Essay", "High")
    with pytest.raises(ValueError):
        set_priority("Unknown", "High")

    assert db.get("Essay")["priority"] == "High"
    assert asked["found_rows"] is True
    assert len(db.connections) == 2 and db.all_closed


def test_get_priorities_borrowed_and_own_connection(db, monkeypatch):
    monkeypatch.setattr(priority_module, "connect", db.connect)
    db.store("Essay", priority="High")
    db.store("Lab")
    borrowed = db.connect()

    assert get_priorities(borrowed) == {"Essay": "High", "Lab": None}
    assert borrowed.open
    assert get_priorities() == {"Essay": "High", "Lab": None}
    assert not db.connections[-1].open


def test_get_priorities_closes_its_connection_after_an_error(db, monkeypatch):
    monkeypatch.setattr(priority_module, "connect", db.connect)
    db.fail_with = RuntimeError("down")

    with pytest.raises(RuntimeError):
        get_priorities()
    assert db.all_closed
