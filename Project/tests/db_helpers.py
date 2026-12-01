"""Shared helpers for safely configuring and opening the test database."""

import os

import pytest

from src.database import connect


_SETTINGS = ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA")


def configure_test_database(monkeypatch):
    """Point functions using SE101_DB_* at the dedicated test database."""
    database_name = os.environ.get("SE101_TEST_DB_NAME")
    if database_name and "test" not in database_name.lower():
        pytest.fail(
            "Refusing to configure SE101_DB_* with a non-test database"
        )

    for name in _SETTINGS:
        value = os.environ.get("SE101_TEST_DB_" + name)
        if value:
            monkeypatch.setenv("SE101_DB_" + name, value)
        else:
            monkeypatch.delenv("SE101_DB_" + name, raising=False)


def open_test_connection(*, cursorclass=None):
    """Open a connection using SE101_TEST_DB_* after verifying its target."""
    missing = [
        "SE101_TEST_DB_" + name
        for name in _SETTINGS[:-1]
        if not os.environ.get("SE101_TEST_DB_" + name)
    ]
    if missing:
        pytest.skip("Not set in the environment: " + ", ".join(missing))

    database_name = os.environ["SE101_TEST_DB_NAME"]
    if "test" not in database_name.lower():
        pytest.fail(
            "Refusing to run: SE101_TEST_DB_NAME must identify a dedicated test database"
        )

    return connect(
        settings_prefix="SE101_TEST_DB_",
        cursorclass=cursorclass,
    )


def ensure_test_todo_table(connection):
    """Create the test ToDoData table and add its priority column when missing."""
    with connection.cursor() as cursor:
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS ToDoData ("
            "item VARCHAR(255) PRIMARY KEY, "
            "type VARCHAR(255), "
            "started DATETIME, "
            "due DATETIME, "
            "done DATETIME, "
            "priority VARCHAR(10) NULL)"
        )
        cursor.execute("SHOW COLUMNS FROM ToDoData LIKE 'priority'")
        if cursor.fetchone() is None:
            cursor.execute(
                "ALTER TABLE ToDoData ADD COLUMN priority VARCHAR(10) NULL"
            )
