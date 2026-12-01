"""Independent tests for the "Mark complete" button and encouraging message (#13).

Written from the issue's acceptance criteria, not from the code:
  1. Clicking "Mark complete" sets the task's done time without opening the edit form.
  2. An encouraging message is shown after completing a task.
  3. Completed tasks are shown as done in every view.

Most tests use Flask's test client with the database replaced by fakes, so they run on
any laptop. The last test runs the whole flow against the test database and is skipped
unless the SE101_TEST_DB_* settings are in the environment.
"""

import os
from datetime import date, datetime, time, timedelta
from uuid import uuid4

import pytest
from dotenv import load_dotenv

import app as webapp

load_dotenv()

ESSAY = {
    "item": "essay",
    "type": "school",
    "started": datetime(2026, 11, 1, 9, 0),
    "due": datetime(2026, 11, 20, 23, 59),
    "done": None,
}


# fakes

class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.looked_up = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.looked_up.append(params[0] if params else None)
        self.result = next((dict(r) for r in self.rows if r["item"] == params[0]), None)

    def fetchone(self):
        return self.result


class FakeConnection:
    def __init__(self, rows):
        self.cursor_obj = FakeCursor(rows)
        self.open = True

    def cursor(self):
        return self.cursor_obj

    def close(self):
        self.open = False


@pytest.fixture
def fake_db(monkeypatch):
    """Replace every database call in app.py with in-memory fakes.

    Returns a namespace with:
      rows     - tasks the /complete lookup can find
      updated  - every task tuple passed to update()
      views    - what today(), tomorrow() and next() return to the home page
      lookups  - items /complete looked up
    """
    class State:
        rows = [dict(ESSAY)]
        updated = []
        views = {"today": [], "tomorrow": [], "next": None}
        connections = []

        @property
        def lookups(self):
            return [i for c in self.connections for i in c.cursor_obj.looked_up]

    state = State()

    def fake_connect():
        connection = FakeConnection(state.rows)
        state.connections.append(connection)
        return connection

    def fake_with_connection(func, *args):
        if func is webapp.next_task:
            if state.views["next"] is None:
                raise ValueError("nothing pending")
            return state.views["next"]
        connection = webapp.connect()
        try:
            return func(*args, connection)
        finally:
            if connection.open:
                connection.close()

    def fake_update(task, connection=None):
        state.updated.append(task)

    monkeypatch.setattr(webapp, "connect", fake_connect)
    monkeypatch.setattr(webapp, "update", fake_update)
    monkeypatch.setattr(webapp, "today", lambda: state.views["today"])
    monkeypatch.setattr(webapp, "tomorrow", lambda: state.views["tomorrow"])
    monkeypatch.setattr(webapp, "with_connection", fake_with_connection)
    return state


@pytest.fixture
def client(fake_db, monkeypatch):
    """A test client with a secret key set, so that flash messages can be stored.

    The secret key is set only here, for the tests that check other criteria;
    test_complete_works_with_the_app_as_configured checks the app as it ships.
    """
    monkeypatch.setitem(webapp.app.config, "SECRET_KEY", "test-only-secret")
    monkeypatch.setitem(webapp.app.config, "TESTING", True)
    return webapp.app.test_client()


def flashes(client):
    with client.session_transaction() as session:
        return [message for _, message in session.get("_flashes", [])]


# criterion 1: one click sets the done time, without the edit form

def test_mark_complete_sets_done_time_to_now(client, fake_db):
    before = datetime.now().replace(microsecond=0)
    response = client.post("/complete", data={"item": "essay"})
    after = datetime.now()

    assert response.status_code == 302
    assert len(fake_db.updated) == 1
    item, task_type, started, due, done = fake_db.updated[0]
    assert item == "essay"
    assert done is not None
    assert before <= done <= after


def test_mark_complete_keeps_the_other_fields(client, fake_db):
    client.post("/complete", data={"item": "essay"})

    item, task_type, started, due, done = fake_db.updated[0]
    assert (item, task_type, started, due) == (
        ESSAY["item"], ESSAY["type"], ESSAY["started"], ESSAY["due"])


def test_mark_complete_needs_only_the_item_not_the_edit_form(client, fake_db):
    # The edit form sends type, started, due, done and done_at. The button sends only
    # the item, and that must be enough.
    client.post("/complete", data={"item": "essay"})

    assert len(fake_db.updated) == 1


def test_mark_complete_done_time_has_no_microseconds(client, fake_db):
    # The rest of the app stores whole seconds; a stray microsecond value would show up
    # in the edit form's hidden done_at field and break the round trip.
    client.post("/complete", data={"item": "essay"})

    assert fake_db.updated[0][4].microsecond == 0


def test_mark_complete_trims_spaces_around_the_item(client, fake_db):
    client.post("/complete", data={"item": "  essay  "})

    assert fake_db.lookups == ["essay"]
    assert len(fake_db.updated) == 1


# criterion 2: an encouraging message after completing

def test_encouraging_message_is_shown_after_completing(client, fake_db):
    page = client.post("/complete", data={"item": "essay"}, follow_redirects=True)

    assert page.status_code == 200
    text = page.get_data(as_text=True)
    assert 'class="flash"' in text
    assert "Great job" in text


def test_no_encouraging_message_when_completing_fails(client, fake_db):
    client.post("/complete", data={"item": "no such task"})

    messages = flashes(client)
    assert messages, "the user should be told why nothing happened"
    assert not any("Great job" in m for m in messages)
    assert any("does not exist" in m for m in messages)


# error cases

def test_unknown_item_is_reported_and_nothing_is_updated(client, fake_db):
    response = client.post("/complete", data={"item": "no such task"})

    assert response.status_code == 302
    assert fake_db.updated == []


@pytest.mark.parametrize("item", ["", "   "])
def test_blank_item_is_rejected_without_touching_the_database(client, fake_db, item):
    client.post("/complete", data={"item": item})

    assert fake_db.updated == []
    assert fake_db.connections == []
    assert any("item cannot be empty" in m for m in flashes(client))


def test_missing_item_field_is_rejected(client, fake_db):
    client.post("/complete", data={})

    assert fake_db.updated == []


def test_database_failure_shows_an_error_and_keeps_the_page_working(client, fake_db, monkeypatch):
    def broken_connect():
        raise ConnectionError("database is down")
    monkeypatch.setattr(webapp, "connect", broken_connect)

    response = client.post("/complete", data={"item": "essay"})

    assert response.status_code == 302
    assert any("Could not complete task" in m for m in flashes(client))
    assert not any("Great job" in m for m in flashes(client))


def test_completing_only_accepts_post(client, fake_db):
    # A GET (a link, a prefetch, a crawler) must not mark tasks complete.
    response = client.get("/complete?item=essay")

    assert response.status_code == 405
    assert fake_db.updated == []


def test_completing_twice_keeps_it_complete(client, fake_db):
    # A double click must not crash or undo the first click.
    client.post("/complete", data={"item": "essay"})
    fake_db.rows[0]["done"] = fake_db.updated[0][4]
    response = client.post("/complete", data={"item": "essay"})

    assert response.status_code == 302
    assert all(task[4] is not None for task in fake_db.updated)


# criterion 3: completed tasks are shown as done in every view

def test_pending_task_has_a_mark_complete_button_in_every_view(client, fake_db):
    fake_db.views = {"today": [dict(ESSAY)], "tomorrow": [dict(ESSAY)], "next": dict(ESSAY)}

    text = client.get("/").get_data(as_text=True)

    assert text.count("Mark complete") == 4          # Next, Today, Tomorrow and All Tasks
    assert text.count('action="/complete"') == 4


def test_done_task_shows_as_done_with_no_button_in_every_view(client, fake_db):
    finished = dict(ESSAY, done=datetime(2026, 11, 10, 14, 30))
    fake_db.views = {"today": [finished], "tomorrow": [finished], "next": finished}

    text = client.get("/").get_data(as_text=True)

    assert "Mark complete" not in text
    assert text.count("2026-11-10 14:30") == 4       # Next, Today, Tomorrow and All Tasks
    assert "<td>no</td>" not in text


def test_button_is_only_on_the_rows_that_are_not_done(client, fake_db):
    finished = dict(ESSAY, item="lab report", done=datetime(2026, 11, 10, 14, 30))
    fake_db.views = {"today": [dict(ESSAY), finished], "tomorrow": [], "next": None}

    text = client.get("/").get_data(as_text=True)

    assert text.count("Mark complete") == 2          # essay, in Today and in All Tasks
    lab_rows = [part[:part.index("</tr>")] for part in text.split("<td>lab report</td>")[1:]]
    assert len(lab_rows) == 2
    assert not any("Mark complete" in row for row in lab_rows)


# the app as it ships

def test_complete_works_with_the_app_as_configured(fake_db):
    # No secret key is set here on purpose: this is the app exactly as app.py
    # configures it. Clicking the button must not give the user a server error.
    response = webapp.app.test_client().post("/complete", data={"item": "essay"})

    assert response.status_code == 302, (
        "POST /complete returned %s: flash() needs app.secret_key, which app.py "
        "does not set" % response.status_code)


# with the rest of the system, on the test database

TEST_SETTINGS = ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA")


@pytest.fixture
def test_database(monkeypatch):
    missing = [n for n in TEST_SETTINGS if not os.environ.get("SE101_TEST_DB_" + n)]
    if missing:
        pytest.skip("test database not configured: SE101_TEST_DB_" + ", SE101_TEST_DB_".join(missing))
    if "test" not in os.environ["SE101_TEST_DB_NAME"].lower():
        pytest.skip("SE101_TEST_DB_NAME must name a dedicated test database")

    # Point every part of the app (app.connect, update(), today()) at the test database.
    for n in TEST_SETTINGS:
        monkeypatch.setenv("SE101_DB_" + n, os.environ["SE101_TEST_DB_" + n])

    item = "test-complete-" + uuid4().hex[:12]
    connection = webapp.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS ToDoData ("
                "item VARCHAR(255) PRIMARY KEY, type VARCHAR(255), "
                "started DATETIME, due DATETIME, done DATETIME, priority VARCHAR(10) NULL);")
            cursor.execute(
                "INSERT INTO ToDoData (item, type, started, due, done) "
                "VALUES (%s, %s, %s, %s, NULL)",
                (item, "school", datetime.now().replace(microsecond=0),
                 datetime.combine(date.today(), time(23, 0))))
        connection.commit()
    finally:
        connection.close()

    yield item

    connection = webapp.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM ToDoData WHERE item = %s", (item,))
        connection.commit()
    finally:
        connection.close()


def test_completed_task_is_saved_and_leaves_the_pending_lists(test_database, monkeypatch):
    item = test_database
    monkeypatch.setitem(webapp.app.config, "SECRET_KEY", "test-only-secret")
    client = webapp.app.test_client()

    assert item in [t["item"] if isinstance(t, dict) else t[0] for t in webapp.today()]

    page = client.post("/complete", data={"item": item}, follow_redirects=True)

    connection = webapp.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT done FROM ToDoData WHERE item = %s", (item,))
            done = cursor.fetchone()["done"]
    finally:
        connection.close()

    assert done is not None
    assert abs(datetime.now() - done) < timedelta(minutes=5)
    try:
        still_pending = [t["item"] if isinstance(t, dict) else t[0] for t in webapp.today()]
    except ValueError:            # today() raises when nothing is due
        still_pending = []
    assert item not in still_pending
    assert "Great job" in page.get_data(as_text=True)
