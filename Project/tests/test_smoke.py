"""Smoke suite (#30): is this build fundamentally alive?

Run from the Project directory with: python3 -m pytest -m smoke

No database or network is used, so it runs anywhere in seconds. TESTING is off on
purpose: index() loads tasks differently when it is on, and these tests check the code
that users run.
"""

from datetime import date, datetime, time, timedelta

import pytest

import app as webapp
from fake_db import FakeDatabase

pytestmark = pytest.mark.smoke

# tomorrow at noon, in the form the browser sends
DUE = datetime.combine(date.today() + timedelta(days=1), time(12))
DUE_INPUT = DUE.strftime("%Y-%m-%dT%H:%M")


@pytest.fixture
def db(monkeypatch):
    database = FakeDatabase()
    database.install(monkeypatch, webapp)
    return database


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setitem(webapp.app.config, "SECRET_KEY", "test-only-secret")
    monkeypatch.setitem(webapp.app.config, "TESTING", False)
    monkeypatch.setitem(webapp.app.config, "PERFORMANCE_TESTING", False)
    return webapp.app.test_client()


def post(client, path, **form):
    response = client.post(path, data=form, follow_redirects=True)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def home(client):
    response = client.get("/")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_home_page_loads_with_no_tasks(client):
    page = home(client)

    for heading in ("Next", "Today", "Tomorrow"):
        assert heading in page
    assert "Could not load" not in page


def test_home_page_lists_a_stored_task(client, db):
    db.store("Essay", due=DUE, type="school", priority="High")

    page = home(client)

    assert "Essay" in page
    assert "school" in page
    assert "High" in page


def test_calendar_page_loads_and_shows_a_task(client, db):
    db.store("Essay", due=datetime(2026, 11, 20, 12), type="school")

    response = client.get("/calendar?year=2026&month=11")

    assert response.status_code == 200
    assert "Essay" in response.get_data(as_text=True)


def test_add(client, db):
    page = post(client, "/add", item="Essay", type="school", due=DUE_INPUT, priority="High")

    assert "Task added." in page
    assert db.get("Essay")["due"] == DUE
    assert db.get("Essay")["priority"] == "High"


def test_update(client, db):
    db.store("Essay", due=DUE, type="school")

    page = post(client, "/update", item="Essay", type="English", due=DUE_INPUT, priority="")

    assert "Task updated." in page
    assert db.get("Essay")["type"] == "English"


def test_complete(client, db):
    db.store("Essay", due=DUE, type="school")

    page = post(client, "/complete", item="Essay")

    assert "Great job!" in page
    assert db.get("Essay")["done"] is not None


def test_delete(client, db):
    db.store("Essay", due=DUE)
    db.store("Lab", due=DUE)

    page = post(client, "/delete", item="Essay")

    assert "Task deleted." in page
    assert db.get("Essay") is None
    assert db.get("Lab") is not None


def test_task_through_its_whole_life(client, db):
    post(client, "/add", item="Essay", type="school", due=DUE_INPUT)
    assert "Essay" in home(client)

    post(client, "/complete", item="Essay")
    before_all, all_tasks = home(client).split("<h2>All Tasks</h2>")
    assert "<td>Essay</td>" not in before_all    # finished tasks leave the pending lists
    assert "<td>Essay</td>" in all_tasks
    assert "Mark complete" not in all_tasks

    post(client, "/delete", item="Essay")
    assert db.rows == {}
    assert "<td>Essay</td>" not in home(client)
    assert db.all_closed


def test_database_failure_does_not_crash_the_home_page(client, db):
    db.fail_with = RuntimeError("database is down")

    page = home(client)

    assert "Could not load homepage tasks." in page
    assert "database is down" not in page
