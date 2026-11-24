import os
import time
from datetime import datetime, timedelta

import pymysql
import pytest
from dotenv import load_dotenv

import app as webapp


load_dotenv()

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)


def open_test_connection():
    names = ("HOST", "PORT", "USER", "PASSWORD", "NAME")
    missing = [
        "SE101_TEST_DB_" + name
        for name in names
        if not os.environ.get("SE101_TEST_DB_" + name)
    ]
    if missing:
        pytest.skip("Not set in the environment: " + ", ".join(missing))

    host = os.environ["SE101_TEST_DB_HOST"]
    name = os.environ["SE101_TEST_DB_NAME"]
    if "test" not in name.lower():
        pytest.fail("SE101_TEST_DB_NAME must contain 'test'")

    ca = os.environ.get("SE101_TEST_DB_CA")
    ssl_options = {"ca": ca} if ca else None
    if host not in ("localhost", "127.0.0.1", "::1") and ssl_options is None:
        pytest.fail("SE101_TEST_DB_CA is required for a network test database")

    return pymysql.connect(
        host=host,
        port=int(os.environ["SE101_TEST_DB_PORT"]),
        user=os.environ["SE101_TEST_DB_USER"],
        password=os.environ["SE101_TEST_DB_PASSWORD"],
        database=name,
        ssl=ssl_options,
        cursorclass=pymysql.cursors.DictCursor,
    )


@pytest.fixture
def one_hundred_tasks(monkeypatch):
    # Use the dedicated test database and insert exactly 100 fixture rows.
    connection = open_test_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM ToDoData "
                "WHERE item LIKE 'performance task ___'"
            )
            started = datetime.now().replace(microsecond=0)
            due = started + timedelta(days=1)
            rows = [
                (
                    f"performance task {number:03d}",
                    "School",
                    started,
                    due,
                    None,
                    None,
                )
                for number in range(1, 101)
            ]
            cursor.executemany(
                "INSERT INTO ToDoData "
                "(item, type, started, due, done, priority) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                rows,
            )
        connection.commit()

        for name in ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA"):
            test_value = os.environ.get("SE101_TEST_DB_" + name)
            if test_value:
                monkeypatch.setenv("SE101_DB_" + name, test_value)
            else:
                monkeypatch.delenv("SE101_DB_" + name, raising=False)

        webapp.app.config["TESTING"] = True
        webapp.app.config["PERFORMANCE_TESTING"] = True

        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM ToDoData "
                "WHERE item LIKE 'performance task ___'"
            )
        connection.commit()
        connection.close()
        webapp.app.config.pop("PERFORMANCE_TESTING", None)


@needs_db
def test_homepage_loads_100_tasks_in_under_one_second(one_hundred_tasks):
    # Measure the complete Flask request and rendered response, not setup time.
    with webapp.app.test_client() as client:
        started = time.perf_counter()
        response = client.get("/")
        elapsed = time.perf_counter() - started

    assert response.status_code == 200
    assert elapsed < 1.0, f"homepage took {elapsed:.3f} seconds"
    print(f"Homepage load with 100 tasks: {elapsed:.3f} seconds")

    page = response.get_data(as_text=True)
    assert "performance task 001" in page
    assert "performance task 100" in page
