"""Independent tests for UI refactoring (#38)."""

from datetime import datetime
import re

import pytest
import app as webapp


class FakeCursor:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=()):
        pass

    def fetchall(self):
        return []


class FakeConnection:
    def cursor(self):
        return FakeCursor()

    def close(self):
        pass


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setitem(webapp.app.config, "TESTING", True)
    monkeypatch.setattr(webapp.app, "secret_key", "independent-test")
    monkeypatch.setattr(webapp, "connect", FakeConnection)
    monkeypatch.setattr(webapp, "today", lambda: [])
    monkeypatch.setattr(webapp, "tomorrow", lambda: [])
    next_task = {
        "item": "Test task",
        "type": "School",
        "started": datetime(2026, 11, 1),
        "due": datetime(2099, 1, 1),
        "done": None,
        "priority": None,
    }
    # The home page also asks for the overdue list, which must be a list (D-14).
    monkeypatch.setattr(
        webapp,
        "with_connection",
        lambda func, *args: [] if func is webapp.overdue else next_task,
    )
    monkeypatch.setattr(webapp, "get_priorities", lambda: {})

    with webapp.app.test_client() as client:
        yield client


def test_multiple_flash_messages_and_clearing(client):
    with client.session_transaction() as session:
        session["_flashes"] = [
            ("message", "First message"),
            ("message", "Second message"),
        ]

    html = client.get("/calendar").get_data(as_text=True)
    assert "First message" in html
    assert "Second message" in html

    html = client.get("/calendar").get_data(as_text=True)
    assert "First message" not in html
    assert "Second message" not in html


def test_december_to_january_navigation(client):
    html = client.get(
        "/calendar?year=2026&month=12"
    ).get_data(as_text=True)

    assert 'rel="next"' in html
    assert "year=2027&amp;month=1" in html


def test_january_to_december_navigation(client):
    html = client.get(
        "/calendar?year=2027&month=1"
    ).get_data(as_text=True)

    assert 'rel="prev"' in html
    assert "year=2026&amp;month=12" in html


@pytest.mark.parametrize("year, expected_days", [
    (2027, 28),
    (2028, 29),
])
def test_february_day_count(client, year, expected_days):
    html = client.get(
        f"/calendar?year={year}&month=2"
    ).get_data(as_text=True)

    days = re.findall(r"<strong>(\d+)</strong>", html)
    assert days == [
        str(day) for day in range(1, expected_days + 1)
    ]


@pytest.mark.parametrize("query", [
    "year=0&month=1",
    "year=10000&month=1",
    "year=2026&month=0",
    "year=abc&month=1",
    "year=2026&month=abc",
    "year=2026",
    "month=11",
])
def test_invalid_calendar_parameters(client, query):
    response = client.get("/calendar?" + query)
    assert response.status_code == 400
    assert "Back to your tasks" in response.get_data(as_text=True)


@pytest.mark.parametrize("url, status", [
    ("/missing-page", 404),
    ("/calendar?year=0&month=1", 400),
])
def test_error_pages_use_shared_stylesheet(client, url, status):
    response = client.get(url)
    assert response.status_code == status
    assert 'href="/static/style.css"' in response.get_data(as_text=True)


def test_delete_form_uses_post_and_correct_identifier(client):
    html = client.get("/").get_data(as_text=True)

    form = re.search(
        r'<form class="inline delete-form".*?</form>',
        html,
        re.S,
    )
    assert form is not None
    assert 'method="post"' in form.group()
    assert 'action="/delete"' in form.group()
    assert 'name="item" value="Test task"' in form.group()


def test_delete_cancellation_handler_present(client):
    html = client.get("/").get_data(as_text=True)

    assert 'querySelectorAll(".delete-form")' in html
    assert 'addEventListener("submit"' in html
    assert "if (!confirm(" in html
    assert "event.preventDefault()" in html
