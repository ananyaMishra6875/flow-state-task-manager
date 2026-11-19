import os
from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest
from dotenv import load_dotenv

from src import tomorrow as todo

load_dotenv()


@pytest.fixture
def database(monkeypatch):
    settings = ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA")
    missing = [
        name for name in settings
        if not os.environ.get("SE101_TEST_DB_" + name)
    ]
    if missing:
        pytest.fail("Missing test database settings: " + ", ".join(missing))

    if "test" not in os.environ["SE101_TEST_DB_NAME"].lower():
        pytest.fail("Use a dedicated test database.")

    for name in settings:
        monkeypatch.setenv(
            "SE101_DB_" + name,
            os.environ["SE101_TEST_DB_" + name],
        )

    table = "test_tomorrow_" + uuid4().hex
    monkeypatch.setattr(todo, "TABLE", table)

    connection = todo._connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE {table} ("
                "item VARCHAR(255) PRIMARY KEY, "
                "type VARCHAR(255), "
                "started DATETIME, due DATETIME, done DATETIME, priority VARCHAR(10) NULL)"
            )
        connection.commit()
    finally:
        connection.close()

    def insert(tasks):
        connection = todo._connect()
        try:
            with connection.cursor() as cursor:
                cursor.executemany(
                    f"INSERT INTO {table} "
                    "(item, type, started, due, done) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    tasks,
                )
            connection.commit()
        finally:
            connection.close()

    try:
        yield insert
    finally:
        connection = todo._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
            connection.commit()
        finally:
            connection.close()


def freeze_today(monkeypatch, value):
    class FixedDate(date):
        @classmethod
        def today(cls):
            return value

    monkeypatch.setattr(todo, "date", FixedDate)


def task(item, due, done=None):
    return (item, "school", None, due, done)


def test_tomorrow_filters_boundaries_and_sorts(database, monkeypatch):
    freeze_today(monkeypatch, date(2026, 11, 1))

    midnight = task("Midnight", datetime(2026, 11, 2))
    alpha = task("Alpha", datetime(2026, 11, 2, 9))
    beta = task("Beta", datetime(2026, 11, 2, 9))
    late = task("Late", datetime(2026, 11, 2, 23, 59, 59))

    database([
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

    assert todo.tomorrow() == [midnight, alpha, beta, late]


def test_tomorrow_returns_empty_when_nothing_matches(database, monkeypatch):
    freeze_today(monkeypatch, date(2026, 11, 1))

    database([
        task("Today", datetime(2026, 11, 1, 12)),
        task("No due date", None),
        task(
            "Completed",
            datetime(2026, 11, 2, 12),
            datetime(2026, 11, 1, 15),
        ),
    ])

    assert todo.tomorrow() == []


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
    database([expected])

    assert todo.tomorrow() == [expected]
