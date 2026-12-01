"""Tests for today().

Run from the Project directory with: python3 -m pytest tests/test_today.py

The database tests use the SE101_TEST_DB_* settings, never the team's SE101_DB_* ones. They
do not touch the real ToDoData table: each test gets an empty ToDoData_test table with the
same columns, which is dropped afterwards. They are skipped when SE101_TEST_DB_* is not set
or SE101_NO_DB is.
"""

import os
from datetime import date, datetime

import pytest

from db_helpers import open_test_connection
from src import today as today_module

needs_db = pytest.mark.skipif(
    os.environ.get("SE101_NO_DB"), # type: ignore
    reason="no database available in this environment",
)

TEST_TABLE = "ToDoData_test"
FIXED_TODAY = date(2026, 10, 15)


class _FixedDate(date):
    """A date whose today() is always FIXED_TODAY."""

    @classmethod
    def today(cls):
        return FIXED_TODAY


class _TestTableCursor:
    """Wraps a cursor so queries on ToDoData go to the test table instead."""

    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, sql, args=None):
        return self._cursor.execute(sql.replace("ToDoData", TEST_TABLE), args)

    def __getattr__(self, name):
        return getattr(self._cursor, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._cursor.close()


class _TestTableConnection:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self):
        return _TestTableCursor(self._connection.cursor())

    def __getattr__(self, name):
        return getattr(self._connection, name)


def _execute(sql, args=None, many=False):
    connection = open_test_connection()
    try:
        with connection.cursor() as cursor:
            (cursor.executemany if many else cursor.execute)(sql, args) # type: ignore
            rows = cursor.fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


@pytest.fixture
def table(monkeypatch):
    """Point today() at an empty test table on a fixed date, and drop the table afterwards."""
    _execute(f"DROP TABLE IF EXISTS {TEST_TABLE}")
    _execute(
        f"CREATE TABLE {TEST_TABLE} ("
        "  item VARCHAR(255) PRIMARY KEY,"
        "  type VARCHAR(255),"
        "  started DATETIME,"
        "  due DATETIME,"
        "  done DATETIME,"
        "  priority VARCHAR(10) NULL"
        ")"
    )
    monkeypatch.setattr(today_module, "connect",
                        lambda: _TestTableConnection(open_test_connection()))
    monkeypatch.setattr(today_module, "date", _FixedDate)
    yield
    _execute(f"DROP TABLE IF EXISTS {TEST_TABLE}")


def insert(*tasks):
    _execute(
        f"INSERT INTO {TEST_TABLE} (item, type, started, due, done) "
        "VALUES (%s, %s, %s, %s, %s)", tasks, many=True)


def task(item, due, done=None, type_="Schoolwork"):
    return (item, type_, datetime(2026, 10, 1, 9, 0), due, done)


def items(tasks):
    return [t[0] for t in tasks]


@needs_db
def test_nothing_stored_returns_empty_list(table):
    assert today_module.today() == []


@needs_db
def test_nothing_due_today_returns_empty_list(table):
    insert(task("Next week", datetime(2026, 10, 22, 9, 0)))
    assert today_module.today() == []


@needs_db
def test_returns_whole_task_tuples(table):
    t = task("MATH 115 Assignment 3", datetime(2026, 10, 15, 17, 0))
    insert(t)
    assert today_module.today() == [t]


@needs_db
def test_returns_a_list(table):
    insert(task("Phone home", datetime(2026, 10, 15, 20, 0)))
    assert isinstance(today_module.today(), list)


@needs_db
def test_includes_first_and_last_second_of_today(table):
    insert(
        task("Midnight start", datetime(2026, 10, 15, 0, 0, 0)),
        task("Last second", datetime(2026, 10, 15, 23, 59, 59)),
    )
    assert items(today_module.today()) == ["Midnight start", "Last second"]


@needs_db
def test_excludes_yesterday_and_tomorrow(table):
    insert(
        task("Yesterday last second", datetime(2026, 10, 14, 23, 59, 59)),
        task("Today", datetime(2026, 10, 15, 12, 0)),
        task("Tomorrow midnight", datetime(2026, 10, 16, 0, 0, 0)),
    )
    assert items(today_module.today()) == ["Today"]


@needs_db
def test_excludes_finished_tasks(table):
    insert(
        task("Done already", datetime(2026, 10, 15, 9, 0), done=datetime(2026, 10, 14, 18, 0)),
        task("Still to do", datetime(2026, 10, 15, 10, 0)),
    )
    assert items(today_module.today()) == ["Still to do"]


@needs_db
def test_excludes_tasks_with_no_due_date(table):
    insert(
        task("No due date", None),
        task("Due today", datetime(2026, 10, 15, 10, 0)),
    )
    assert items(today_module.today()) == ["Due today"]


@needs_db
def test_earliest_due_first_then_item_alphabetically(table):
    insert(
        task("Evening", datetime(2026, 10, 15, 19, 0)),
        task("Morning b", datetime(2026, 10, 15, 8, 0)),
        task("Morning a", datetime(2026, 10, 15, 8, 0)),
        task("Noon", datetime(2026, 10, 15, 12, 0)),
    )
    assert items(today_module.today()) == ["Morning a", "Morning b", "Noon", "Evening"]


@needs_db
def test_does_not_change_stored_tasks(table):
    stored = [
        task("Today", datetime(2026, 10, 15, 12, 0)),
        task("Later", datetime(2026, 10, 20, 12, 0)),
    ]
    insert(*stored)
    today_module.today()
    rows = _execute(f"SELECT item, type, started, due, done FROM {TEST_TABLE} ORDER BY item")
    assert list(rows) == sorted(stored)


def test_missing_settings_stops_with_their_names(monkeypatch):
    for name in ("SE101_DB_HOST", "SE101_DB_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(RuntimeError, match="SE101_DB_HOST.*SE101_DB_PASSWORD"):
        today_module.today()


def test_remote_host_without_ca_stops(monkeypatch):
    for name, value in [("SE101_DB_HOST", "db.example.com"), ("SE101_DB_PORT", "3306"),
                        ("SE101_DB_USER", "u"), ("SE101_DB_PASSWORD", "p"),
                        ("SE101_DB_NAME", "d")]:
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("SE101_DB_CA", raising=False)
    with pytest.raises(RuntimeError, match="SE101_DB_CA"):
        today_module.today()
