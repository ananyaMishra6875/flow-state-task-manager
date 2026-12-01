"""Homepage tests for displaying every saved task (#41)."""

from datetime import date, datetime, timedelta

import app as webapp


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, query):
        self.queries.append(query)

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.test_cursor = FakeCursor(rows)
        self.closed = False

    def cursor(self):
        return self.test_cursor

    def close(self):
        self.closed = True


def task(item, category, due, done=None):
    return {
        "item": item,
        "type": category,
        "started": datetime.now(),
        "due": due,
        "done": done,
        "priority": None,
    }


def setup_homepage(monkeypatch):
    today = date.today()
    rows = [
        task("Due today", "School", datetime.combine(today, datetime.min.time())),
        task(
            "Due tomorrow",
            "School",
            datetime.combine(today + timedelta(days=1), datetime.min.time()),
        ),
        task(
            "Due next week",
            "Work",
            datetime.combine(today + timedelta(days=7), datetime.min.time()),
        ),
        task(
            "Completed task",
            "Personal",
            datetime.combine(today - timedelta(days=1), datetime.min.time()),
            datetime.now(),
        ),
        task("Undated task", "Personal", None),
    ]
    connection = FakeConnection(rows)
    monkeypatch.setattr(webapp, "connect", lambda: connection)
    monkeypatch.setitem(webapp.app.config, "TESTING", True)
    monkeypatch.setitem(webapp.app.config, "PERFORMANCE_TESTING", True)
    return connection


def all_tasks_section(page):
    return page.split("<h2>All Tasks</h2>", 1)[1].split("</section>", 1)[0]


def test_homepage_shows_future_completed_and_undated_tasks(monkeypatch):
    connection = setup_homepage(monkeypatch)

    with webapp.app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    section = all_tasks_section(response.get_data(as_text=True))
    for item in ("Due today", "Due tomorrow", "Due next week", "Completed task", "Undated task"):
        assert f"<td>{item}</td>" in section
    assert len(connection.test_cursor.queries) == 1
    assert connection.closed


def test_homepage_category_filter_includes_categories_from_all_tasks(monkeypatch):
    setup_homepage(monkeypatch)

    with webapp.app.test_client() as client:
        response = client.get("/?tag=Work")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    section = all_tasks_section(page)
    assert "<td>Due next week</td>" in section
    assert "<td>Completed task</td>" not in section
    assert "<td>Undated task</td>" not in section
    assert '<option value="Work" selected>' in page
