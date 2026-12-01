from datetime import datetime
from uuid import uuid4

import pytest
from dotenv import load_dotenv

from src import add
from db_helpers import open_test_connection

load_dotenv()


@pytest.fixture
def database(monkeypatch):
    table = "test_add_shared"
    monkeypatch.setattr(add, "TABLE", table)
    prefix = "testadd" + uuid4().hex + "-"

    connection = open_test_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE IF NOT EXISTS {table} ("
                "item VARCHAR(255) PRIMARY KEY, "
                "type VARCHAR(255), "
                "started DATETIME, "
                "due DATETIME, "
                "done DATETIME, "
				"priority VARCHAR(10) NULL);"
            )
            cursor.execute(f"DELETE FROM {table} WHERE item LIKE %s", (prefix + "%",))
        connection.commit()
        yield connection, prefix
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"DELETE FROM {table} WHERE item LIKE %s", (prefix + "%",))
        connection.commit()
        connection.close()


def read_tasks(connection, prefix):
    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT item, type, started, due, done "
            f"FROM {add.TABLE} WHERE item LIKE %s ORDER BY item",
            (prefix + "%",),
        )
        return cursor.fetchall()


def test_add_saves_all_fields(database):
    task = (
        "Finish assignment",
        "school",
        datetime(2026, 11, 1, 10, 0),
        datetime(2026, 11, 3, 18, 0),
        datetime(2026, 11, 2, 12, 0),
    )

    connection, prefix = database
    task = (prefix + task[0],) + task[1:]
    add.add(task, connection)

    assert read_tasks(connection, prefix) == (task,)


def test_add_accepts_quotes_and_missing_dates(database):
    task = ("Read Noor's notes", "school", None, None, None)

    connection, prefix = database
    task = (prefix + task[0],) + task[1:]
    add.add(task, connection)

    assert read_tasks(connection, prefix) == (task,)


@pytest.mark.parametrize("duplicate_name", ["Study", "study"])
def test_add_rejects_duplicate_and_preserves_records(
    database, duplicate_name
):
    connection, prefix = database
    original = (prefix + "Study", "school", None, None, None)
    other = (prefix + "Walk", "personal", None, None, None)
    add.add(original, connection)
    add.add(other, connection)

    duplicate = (
        prefix + duplicate_name,
        "changed",
        datetime(2026, 11, 1, 10, 0),
        None,
        None,
    )

    with pytest.raises(ValueError, match="already exists"):
        add.add(duplicate, connection)

    assert read_tasks(connection, prefix) == (original, other)
