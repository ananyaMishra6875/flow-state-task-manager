import os
import time
from datetime import datetime, timedelta

import pymysql
import pytest
from dotenv import load_dotenv

import app as webapp
from db_helpers import (
    configure_test_database,
    ensure_test_todo_table,
    open_test_connection,
)


load_dotenv()

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)


@pytest.fixture
def one_hundred_tasks(monkeypatch):
    # Use the dedicated test database and insert exactly 100 fixture rows.
    configure_test_database(monkeypatch)
    connection = open_test_connection(cursorclass=pymysql.cursors.DictCursor)

    try:
        ensure_test_todo_table(connection)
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
