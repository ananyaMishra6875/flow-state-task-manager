import os
import sys
from pathlib import Path
from datetime import datetime

import pymysql
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from next import next as get_next


@pytest.fixture
def db():
    if os.environ.get("SE101_DB_NAME") != "Lab5_test":
        pytest.skip("Aiven tests require the personal Lab5_test database")

    connection = pymysql.connect(
        host=os.environ["SE101_DB_HOST"],
        port=int(os.environ["SE101_DB_PORT"]),
        user=os.environ["SE101_DB_USER"],
        password=os.environ["SE101_DB_PASSWORD"],
        database=os.environ["SE101_DB_NAME"],
        ssl_ca=os.environ["SE101_DB_CA"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TEMPORARY TABLE ToDoData (
                    item VARCHAR(255) PRIMARY KEY,
                    type VARCHAR(255),
                    started DATETIME,
                    due DATETIME,
                    done DATETIME,
                    priority WARCHAR(10) NULL
                )
            """)
        yield connection
    finally:
        connection.rollback()
        connection.close()


def add_task(db, item, due, done=None):
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO ToDoData (item, type, started, due, done) "
            "VALUES (%s, %s, %s, %s, %s)",
            (item, "school", None, due, done),
        )


def test_aiven_earliest_due(db):
    add_task(db, "Homework", "2026-11-05 12:00:00")
    add_task(db, "Laundry", "2026-11-03 12:00:00")

    assert get_next(db)["item"] == "Laundry"


def test_aiven_ignore_completed(db):
    add_task(db, "Finished", "2026-11-02", "2026-11-01")
    add_task(db, "Pending", "2026-11-05")

    assert get_next(db)["item"] == "Pending"


def test_aiven_empty_database(db):
    with pytest.raises(ValueError, match="No tasks found"):
        get_next(db)


def test_aiven_same_due_date(db):
    add_task(db, "Zebra", "2026-11-05")
    add_task(db, "Apple", "2026-11-05")

    assert get_next(db)["item"] == "Apple"

def test_aiven_missing_due_date(db):
    add_task(db, "Homework", "2026-11-05")
    add_task(db, "Laundry", None)

    result = get_next(db)

    assert result["item"] == "Homework"