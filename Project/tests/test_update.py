import os
from datetime import datetime, timedelta

import pymysql
import pytest
from dotenv import load_dotenv

from src import update as todo


load_dotenv()

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)


@pytest.fixture
def connection():
    names = ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA")
    missing = [
        "SE101_TEST_DB_" + name
        for name in names
        if not os.environ.get("SE101_TEST_DB_" + name)
    ]
    if missing:
        pytest.skip("Not set in the environment: " + ", ".join(missing))

    connection = pymysql.connect(
        host=os.environ["SE101_TEST_DB_HOST"],
        port=int(os.environ["SE101_TEST_DB_PORT"]),
        user=os.environ["SE101_TEST_DB_USER"],
        password=os.environ["SE101_TEST_DB_PASSWORD"],
        database=os.environ["SE101_TEST_DB_NAME"],
        ssl={"ca": os.environ["SE101_TEST_DB_CA"]},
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

    monkeypatch.setenv("SE101_DB_HOST", os.environ["SE101_TEST_DB_HOST"])
    monkeypatch.setenv("SE101_DB_PORT", os.environ["SE101_TEST_DB_PORT"])
    monkeypatch.setenv("SE101_DB_USER", os.environ["SE101_TEST_DB_USER"])
    monkeypatch.setenv(
        "SE101_DB_PASSWORD", os.environ["SE101_TEST_DB_PASSWORD"]
    )
    monkeypatch.setenv("SE101_DB_NAME", os.environ["SE101_TEST_DB_NAME"])
    monkeypatch.setenv("SE101_DB_CA", os.environ["SE101_TEST_DB_CA"])
    todo.update(replacement)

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

    monkeypatch.setenv("SE101_DB_HOST", os.environ["SE101_TEST_DB_HOST"])
    monkeypatch.setenv("SE101_DB_PORT", os.environ["SE101_TEST_DB_PORT"])
    monkeypatch.setenv("SE101_DB_USER", os.environ["SE101_TEST_DB_USER"])
    monkeypatch.setenv(
        "SE101_DB_PASSWORD", os.environ["SE101_TEST_DB_PASSWORD"]
    )
    monkeypatch.setenv("SE101_DB_NAME", os.environ["SE101_TEST_DB_NAME"])
    monkeypatch.setenv("SE101_DB_CA", os.environ["SE101_TEST_DB_CA"])

    with pytest.raises(ValueError, match="does not exist"):
        todo.update(task)
