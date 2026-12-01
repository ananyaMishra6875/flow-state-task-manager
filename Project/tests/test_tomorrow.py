from datetime import date, datetime, timedelta

import pytest
from dotenv import load_dotenv

from src import tomorrow as todo
from db_helpers import open_test_connection

load_dotenv()


@pytest.fixture
def database(monkeypatch):
    table = "test_tomorrow_shared"
    monkeypatch.setattr(todo, "TABLE", table)

    connection = open_test_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE IF NOT EXISTS {table} ("
                "item VARCHAR(255) PRIMARY KEY, "
                "type VARCHAR(255), "
                "started DATETIME, due DATETIME, done DATETIME, priority VARCHAR(10) NULL)"
            )
            cursor.execute(f"DELETE FROM {table}")
        connection.commit()
        yield connection
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"DELETE FROM {table}")
        connection.commit()
        connection.close()


def freeze_today(monkeypatch, value):
    class FixedDate(date):
        @classmethod
        def today(cls):
            return value

    monkeypatch.setattr(todo, "date", FixedDate)


def task(item, due, done=None):
    return (item, "school", None, due, done)


def insert(connection, tasks):
    with connection.cursor() as cursor:
        cursor.executemany(
            f"INSERT INTO {todo.TABLE} "
            "(item, type, started, due, done) "
            "VALUES (%s, %s, %s, %s, %s)",
            tasks,
        )
    connection.commit()


def test_tomorrow_filters_boundaries_and_sorts(database, monkeypatch):
    freeze_today(monkeypatch, date(2026, 11, 1))

    midnight = task("Midnight", datetime(2026, 11, 2))
    alpha = task("Alpha", datetime(2026, 11, 2, 9))
    beta = task("Beta", datetime(2026, 11, 2, 9))
    late = task("Late", datetime(2026, 11, 2, 23, 59, 59))

    insert(database, [
        late,
        beta,
        task("Today", datetime(2026, 11, 1, 23, 59, 59)),
        task("Day after tomorrow", datetime(2026, 11, 3)),
        task("No due date", None),
        task(
            "Completed",
            datetime(2026, 11, 2, 12),
            datetime(2026, 11, 1, 15),
        ),
        alpha,
        midnight,
    ])

    assert todo.tomorrow(database) == [midnight, alpha, beta, late]


def test_tomorrow_returns_empty_when_nothing_matches(database, monkeypatch):
    freeze_today(monkeypatch, date(2026, 11, 1))

    insert(database, [
        task("Today", datetime(2026, 11, 1, 12)),
        task("No due date", None),
        task(
            "Completed",
            datetime(2026, 11, 2, 12),
            datetime(2026, 11, 1, 15),
        ),
    ])

    assert todo.tomorrow(database) == []


@pytest.mark.parametrize(
    "today",
    [date(2026, 11, 30), date(2026, 12, 31)],
)
def test_tomorrow_handles_month_and_year_changes(
    database, monkeypatch, today
):
    freeze_today(monkeypatch, today)
    next_day = today + timedelta(days=1)
    due = datetime(next_day.year, next_day.month, next_day.day, 12)
    expected = task("Next day", due)
    insert(database, [expected])

    assert todo.tomorrow(database) == [expected]
