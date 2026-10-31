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
def clear(connect: pymysql.Connection):
    cursor = connect.cursor()
    cursor.execute("DELETE FROM lab5_test")

env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(env_path)

@pytest.fixture
def connect():
    """Open a connection using credentials from the environment."""
    missing = [name for name in
               ("SE101_TEST_DB_HOST", "SE101_TEST_DB_PORT", "SE101_TEST_DB_USER",
                "SE101_TEST_DB_PASSWORD", "SE101_TEST_DB_NAME")
               if not os.environ.get(name)]
    if missing:
        os.environ["SE101_NO_DB"] = "1"
        pytest.skip("Not set in the environment: " + ", ".join(missing))

    # A connection over the network must be encrypted, and TLS needs the CA
    # certificate that proves the server is the one you think it is. A connection
    # to a server on this machine travels over the loopback interface, which no
    # other machine can see, so it does not.
    ca = os.environ.get("SE101__TEST_DB_CA")
    if ca:
        ssl_opts = {"ca": ca}
    elif os.environ["SE101_TEST_DB_HOST"] in ("localhost", "127.0.0.1", "::1"):
        ssl_opts = None
    else:
        sys.exit("SE101_TEST_DB_CA is not set, and " + os.environ["SE101_TEST_DB_HOST"] +
                 " is not this machine. A connection over the network must be "
                 "encrypted: download ca.pem from the Aiven service page and set "
                 "SE101_TEST_DB_CA to its full path.")

    conn = pymysql.connect(
        host=os.environ["SE101_TEST_DB_HOST"],
        port=int(os.environ["SE101_TEST_DB_PORT"]),
        user=os.environ["SE101_TEST_DB_USER"],
        password=os.environ["SE101_TEST_DB_PASSWORD"],
        database=os.environ["SE101_TEST_DB_NAME"],
        ssl=ssl_opts,
        cursorclass=pymysql.cursors.DictCursor,
    )
    conn.begin()
    yield conn
    conn.rollback()
    conn.close()

@pytest.fixture
def create_table(connect: pymysql.Connection):
    with connect.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS"
        "(item VARCHAR(255) PRIMARY KEY, " \
        "type VARCHAR(255), " \
        "started DATETIME, " \
        "due DATETIME, " \
        "done DATETIME);")

@needs_db
def test_delete_existing_task(connect, clear):
    today = datetime.today()
    task1 = ("task1", "work", today, today + timedelta(days=3), None)
    task2 = ("task2", "work", today, today + timedelta(days=4), None)
    task3 = ("task3", "work", today, today + timedelta(days=5), None)

    with connect.cursor() as cursor:
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task3)
        
    delete(task1, connect)

    with connect.cursor() as cursor:
        cursor.execute("SELECT * FROM lab5_test")
        rows = cursor.fetchall()

    assert task1 not in rows

@needs_db
def test_delete_nonexistent_task(connect, clear):
    today = datetime.today()
    task1 = ("task1", "work", today, today + timedelta(days=3), None)
    task2 = ("task2", "work", today, today + timedelta(days=4), None)
    task3 = ("task3", "work", today, today + timedelta(days=5), None)
    task4 = ("task4", "work", today, today + timedelta(days=5), None)

    with connect.cursor() as cursor:
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task3)

        cursor.execute("SELECT * FROM lab5_test")
        rows = cursor.fetchall()
        assert task1 in rows and task2 in rows and task3 in rows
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
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task1)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task2)
        cursor.execute("INSERT INTO lab5_test values (%s, %s, %s, %s, %s)", task3)

        cursor.execute("SELECT * FROM lab5_test")
        rows = cursor.fetchall()
        assert task1 in rows and task2 in rows and task3 in rows
    with pytest.raises(Exception):
        delete(task4, connect)