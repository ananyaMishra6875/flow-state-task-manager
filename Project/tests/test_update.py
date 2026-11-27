import os
from datetime import datetime, timedelta

import pymysql
import pytest
from dotenv import load_dotenv

from src import update as todo
from db_helpers import open_test_connection


load_dotenv()

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)


@pytest.fixture
def connection():
    connection = open_test_connection(
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS ToDoData ("
                "item VARCHAR(255) PRIMARY KEY, "
                "type VARCHAR(255), "
                "started DATETIME, "
                "due DATETIME, "
                "done DATETIME," 
				"priority VARCHAR(10));"
            )
            cursor.execute("DELETE FROM ToDoData")
        connection.commit()
        yield connection
    finally:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM ToDoData")
        connection.commit()
        connection.close()


@needs_db
def test_update_replaces_existing_task(connection, monkeypatch):
    monkeypatch.setattr(todo, "TABLE", "ToDoData")
    original = (
        "update me",
        "work",
        datetime(2026, 1, 1, 9, 0, 0),
        datetime(2026, 1, 2, 9, 0, 0),
        None,
    )
    replacement = (
        "update me",
        "school",
        original[2],
        datetime(2026, 1, 3, 9, 0, 0),
        datetime(2026, 1, 4, 9, 0, 0),
    )

    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO ToDoData "
            "(item, type, started, due, done) VALUES (%s, %s, %s, %s, %s)",
            original,
        )
    connection.commit()

    todo.update(replacement, connection)

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT item, type, started, due, done "
            "FROM ToDoData WHERE item = %s",
            (replacement[0],),
        )
        row = cursor.fetchone()

    assert tuple(row.values()) == replacement


@needs_db
def test_update_rejects_nonexistent_task(connection, monkeypatch):
    monkeypatch.setattr(todo, "TABLE", "ToDoData")
    task = (
        "missing",
        "work",
        datetime.now(),
        datetime.now() + timedelta(days=1),
        None,
    )

    with pytest.raises(ValueError, match="does not exist"):
        todo.update(task, connection)
