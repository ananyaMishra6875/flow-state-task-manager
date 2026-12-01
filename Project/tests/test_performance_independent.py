import time
from datetime import date, datetime, time as datetime_time, timedelta

import pytest

import app as webapp


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query):
        self.queries.append(query)

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.test_cursor = FakeCursor(rows)
        self.was_closed = False

    def cursor(self):
        return self.test_cursor

    def close(self):
        self.was_closed = True


@pytest.fixture
def database_with_100_tasks(monkeypatch):
    tomorrow = datetime.combine(
        date.today() + timedelta(days=1),
        datetime_time(hour=12),
    )

    rows = [
        {
            "item": f"independent performance task {number:03d}",
            "type": "School",
            "started": datetime.now(),
            "due": tomorrow,
            "done": None,
            "priority": "Medium",
        }
        for number in range(1, 101)
    ]

    connection = FakeConnection(rows)
    monkeypatch.setattr(webapp, "connect", lambda: connection)
    webapp.app.config["TESTING"] = True
    webapp.app.config["PERFORMANCE_TESTING"] = True

    return connection


def test_homepage_with_100_tasks_loads_under_one_second(
    database_with_100_tasks,
):
    with webapp.app.test_client() as client:
        started = time.perf_counter()
        response = client.get("/")
        elapsed = time.perf_counter() - started

    assert response.status_code == 200
    assert elapsed < 1.0

    page = response.get_data(as_text=True)
    assert "independent performance task 001" in page
    assert "independent performance task 100" in page


def test_homepage_loads_100_tasks_using_one_database_query(
    database_with_100_tasks,
):
    with webapp.app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert len(database_with_100_tasks.test_cursor.queries) == 1
    assert "SELECT" in database_with_100_tasks.test_cursor.queries[0]
    assert database_with_100_tasks.was_closed is True
