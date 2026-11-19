import os
from datetime import datetime
from uuid import uuid4

import pytest
from dotenv import load_dotenv

from src import add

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

    database_name = os.environ["SE101_TEST_DB_NAME"]
    if "test" not in database_name.lower():
        pytest.fail("Use a dedicated test database.")

    for name in settings:
        monkeypatch.setenv(
            "SE101_DB_" + name,
            os.environ["SE101_TEST_DB_" + name],
        )

    # Give each test its own table, preserving existing tables and records.
    table = "test_add_" + uuid4().hex
    monkeypatch.setattr(add, "TABLE", table)

    connection = add._connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE {table} ("
                "item VARCHAR(255) PRIMARY KEY, "
                "type VARCHAR(255), "
                "started DATETIME, "
                "due DATETIME, "
                "done DATETIME, "
				"priority VARCHAR(10) NULL);"
            )
        connection.commit()
    finally:
        connection.close()

    try:
        yield
    finally:
        connection = add._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
            connection.commit()
        finally:
            connection.close()


def read_tasks():
    # A fresh connection checks that add() committed its changes.
    connection = add._connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT item, type, started, due, done "
                f"FROM {add.TABLE} ORDER BY item"
            )
            return cursor.fetchall()
    finally:
        connection.close()


def test_add_saves_all_fields(database):
    task = (
        "Finish assignment",
        "school",
        datetime(2026, 11, 1, 10, 0),
        datetime(2026, 11, 3, 18, 0),
        datetime(2026, 11, 2, 12, 0),
    )

    add.add(task)

    assert read_tasks() == (task,)


def test_add_accepts_quotes_and_missing_dates(database):
    task = ("Read Noor's notes", "school", None, None, None)

    add.add(task)

    assert read_tasks() == (task,)


@pytest.mark.parametrize("duplicate_name", ["Study", "study"])
def test_add_rejects_duplicate_and_preserves_records(
    database, duplicate_name
):
    original = ("Study", "school", None, None, None)
    other = ("Walk", "personal", None, None, None)
    add.add(original)
    add.add(other)

    duplicate = (
        duplicate_name,
        "changed",
        datetime(2026, 11, 1, 10, 0),
        None,
        None,
    )

    with pytest.raises(ValueError, match="already exists"):
        add.add(duplicate)

    assert read_tasks() == (original, other)
