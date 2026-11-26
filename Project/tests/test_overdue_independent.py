import sqlite3
from contextlib import contextmanager
from datetime import datetime

import pytest

from src.overdue import overdue

NOW = datetime(2026, 11, 25, 12, 0)


class SQLiteConnection:
    def __init__(self, db):
        self.db = db

    @contextmanager
    def cursor(self):
        cursor = self.db.cursor()

        class Cursor:
            def execute(self, sql, params):
                cursor.execute(sql.replace("%s", "?"), tuple(p.isoformat(" ") if isinstance(p, datetime) else p for p in params))

            def fetchall(self):
                return cursor.fetchall()

        try:
            yield Cursor()
        finally:
            cursor.close()


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.execute("""
        CREATE TABLE ToDoData (
            item TEXT PRIMARY KEY,
            due TIMESTAMP,
            done TIMESTAMP,
            priority TEXT
        )
    """)
    yield connection
    connection.close()


def add_task(db, item, due, done=None, priority=None):
    db.execute(
        "INSERT INTO ToDoData VALUES (?, ?, ?, ?)",
        (item, due, done, priority),
    )


def names(db):
    return [
        row[0] for row in overdue(NOW, SQLiteConnection(db))
    ]


def test_past_unfinished_task(db):
    add_task(db, "Homework", "2026-11-24 12:00:00")
    assert names(db) == ["Homework"]


def test_completed_task_excluded(db):
    add_task(db, "Completed", "2026-11-24 12:00:00",
             "2026-11-24 13:00:00")
    assert names(db) == []


def test_future_task_excluded(db):
    add_task(db, "Future", "2026-11-26 12:00:00")
    assert names(db) == []


def test_missing_due_date_excluded(db):
    add_task(db, "No deadline", None)
    assert names(db) == []


def test_sorted_by_due_date(db):
    add_task(db, "Later", "2026-11-24 12:00:00")
    add_task(db, "Earlier", "2026-11-20 12:00:00")
    assert names(db) == ["Earlier", "Later"]


def test_matching_dates_sorted_by_priority(db):
    due = "2026-11-24 12:00:00"
    add_task(db, "Apple", due, priority="low")
    add_task(db, "Banana", due, priority="medium")
    add_task(db, "Zebra", due, priority="high")
    add_task(db, "No priority", due)

    assert names(db) == [
        "Zebra", "Banana", "Apple", "No priority"
    ]


def test_due_date_takes_precedence_over_priority(db):
    add_task(db, "Later", "2026-11-24 12:00:00", priority="high")
    add_task(db, "Earlier", "2026-11-20 12:00:00", priority="low")

    assert names(db) == ["Earlier", "Later"]


def test_empty_overdue_list(db):
    assert names(db) == []


def test_exact_deadline_not_overdue(db):
    add_task(db, "Due now", "2026-11-25 12:00:00")
    assert names(db) == []


def test_homepage_empty_overdue_section():
    from app import app
    from flask import render_template

    with app.test_request_context():
        html = render_template("index.html", tasks_overdue=[])

    assert 'id="overdue"' in html
    assert "No overdue tasks." in html


def test_homepage_displays_overdue_task():
    from app import app
    from flask import render_template

    task = {
        "item": "Overdue homework",
        "type": "School",
        "started": None,
        "due": datetime(2026, 11, 24, 12, 0),
        "done": None,
        "priority": None,
    }

    with app.test_request_context():
        html = render_template("index.html", tasks_overdue=[task])

    section = html.split('id="overdue"')[1].split("</section>")[0]

    assert "Overdue homework" in section
    assert "No overdue tasks." not in section
