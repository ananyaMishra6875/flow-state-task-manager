import os

import sys

import pymysql
import pytest

from datetime import datetime, timedelta

from dotenv import load_dotenv

from src.delete import delete

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)

@pytest.fixture
def clear(create_table, connect: pymysql.Connection):
    with connect.cursor() as cursor:
        cursor.execute("DELETE FROM ToDoData")
    connect.commit()

# env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv()

@pytest.fixture
def connect():
    """Open a connection to YOUR test database using SE101_TEST_DB_* variables."""
    names = ("HOST", "PORT", "USER", "PASSWORD", "NAME")
    missing = ["SE101_TEST_DB_" + n for n in names
               if not os.environ.get("SE101_TEST_DB_" + n)]
    if missing:
        pytest.skip("Not set in the environment: " + ", ".join(missing))

    host = os.environ["SE101_TEST_DB_HOST"]
    name = os.environ["SE101_TEST_DB_NAME"]
    if "test" not in name.lower():
        pytest.fail(f"Refusing to run: SE101_TEST_DB_NAME ('{name}') must contain 'test'")

    ca = os.environ.get("SE101_TEST_DB_CA")
    if ca:
        ssl_opts = {"ca": ca}
    elif host in ("localhost", "127.0.0.1", "::1"):
        ssl_opts = None   # loopback traffic can't be seen by other machines
    else:
        pytest.fail(f"SE101_TEST_DB_CA is not set, and {host} is not this machine. "
                    "Download ca.pem and set SE101_TEST_DB_CA to its full path.")

    conn = pymysql.connect(
        host=host,
        port=int(os.environ["SE101_TEST_DB_PORT"]),
        user=os.environ["SE101_TEST_DB_USER"],
        password=os.environ["SE101_TEST_DB_PASSWORD"],
        database=name,
        ssl=ssl_opts,
        cursorclass=pymysql.cursors.DictCursor,
    )
    yield conn
    if conn.open:          # delete() closes the connection, so it may already be closed
        conn.rollback()
        conn.close()


@pytest.fixture
def create_table(connect: pymysql.Connection):
    with connect.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS ToDoData"
        "(item VARCHAR(255) PRIMARY KEY, " \
        "type VARCHAR(255), " \
        "started DATETIME, " \
        "due DATETIME, " \
        "done DATETIME, " \
		"priority VARCHAR(10) NULL);")

@needs_db
def test_delete_existing_task(connect, clear):
    today = datetime.today()
    task1 = ("task1", "work", today, today + timedelta(days=3), None)
    task2 = ("task2", "work", today, today + timedelta(days=4), None)
    task3 = ("task3", "work", today, today + timedelta(days=5), None)

    with connect.cursor() as cursor:
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task3)
        
    delete(task1, connect)

    with connect.cursor() as cursor:
        cursor.execute("SELECT * FROM ToDoData")
        rows = cursor.fetchall()

    items = [row["item"] for row in rows]

    assert "task1" not in items
    assert "task2" in items
    assert "task3" in items

@needs_db
def test_delete_nonexistent_task(connect, clear):
    today = datetime.today()
    task1 = ("task1", "work", today, today + timedelta(days=3), None)
    task2 = ("task2", "work", today, today + timedelta(days=4), None)
    task3 = ("task3", "work", today, today + timedelta(days=5), None)
    task4 = ("task4", "work", today, today + timedelta(days=5), None)

    with connect.cursor() as cursor:
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task3)

        cursor.execute("SELECT * FROM ToDoData")
        rows = cursor.fetchall()
        items = [row["item"] for row in rows]

        assert "task1" in items
        assert "task2" in items
        assert "task3" in items
    with pytest.raises(ValueError, match="a task with that item does not exist"):
        delete(task4, connect)


@needs_db
def test_delete_invalid_task(connect, clear):
    today = datetime.today()
    task1 = ("task1", "work", today, today + timedelta(days=3), None)
    task2 = ("task2", "work", today, today + timedelta(days=4), None)
    task3 = ("task3", "work", today, today + timedelta(days=5), None)
    task4 = (None, "work", today, today + timedelta(days=5), None)

    with connect.cursor() as cursor:
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO ToDoData values (%s, %s, %s, %s, %s)", task3)

        cursor.execute("SELECT * FROM ToDoData")
        rows = cursor.fetchall()

        items = [row["item"] for row in rows]

        assert "task1" in items
        assert "task2" in items
        assert "task3" in items
    with pytest.raises(Exception):
        delete(task4, connect)