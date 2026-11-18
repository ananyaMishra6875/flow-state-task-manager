import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pymysql
import pytest
from dotenv import load_dotenv

from src.add import add
from src.update import update
from src.category import (
    PALETTE,
    NO_CATEGORY_COLOUR,
    NO_CATEGORY_LABEL,
    category_key,
    category_colour,
    category_label,
    known_categories,
)

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

needs_db = pytest.mark.skipif(
    bool(os.environ.get("SE101_NO_DB")),
    reason="no database available in this environment",
)


# ----------------------------------------------------------- database set-up

def open_connection():
    """Open a NEW connection to YOUR test database using SE101_TEST_DB_* variables."""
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

    return pymysql.connect(
        host=host,
        port=int(os.environ["SE101_TEST_DB_PORT"]),
        user=os.environ["SE101_TEST_DB_USER"],
        password=os.environ["SE101_TEST_DB_PASSWORD"],
        database=name,
        ssl=ssl_opts,
        cursorclass=pymysql.cursors.DictCursor,
    )


@pytest.fixture(autouse=True)
def use_test_database(monkeypatch):
    """
    add(), update() and the Flask app read the SE101_DB_* settings and open their
    own connections. For every test in this file, point those settings at the TEST
    database (or remove them), so nothing here can ever reach the real database.
    """
    for setting in ("HOST", "PORT", "USER", "PASSWORD", "NAME", "CA"):
        test_value = os.environ.get("SE101_TEST_DB_" + setting)
        if test_value:
            monkeypatch.setenv("SE101_DB_" + setting, test_value)
        else:
            monkeypatch.delenv("SE101_DB_" + setting, raising=False)


@pytest.fixture
def connect():
    """A connection used only to set up the table and to read results back."""
    conn = open_connection()
    yield conn
    if conn.open:
        conn.rollback()
        conn.close()


@pytest.fixture
def create_table(connect):
    with connect.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS ToDoData"
                       "(item VARCHAR(255) PRIMARY KEY, "
                       "type VARCHAR(255), "
                       "started DATETIME, "
                       "due DATETIME, "
                       "done DATETIME);")


@pytest.fixture
def clear(create_table, connect):
    """Empty the table before and after each database test (add/update commit their rows)."""
    with connect.cursor() as cursor:
        cursor.execute("DELETE FROM ToDoData")
    connect.commit()
    yield
    with connect.cursor() as cursor:
        cursor.execute("DELETE FROM ToDoData")
    connect.commit()


@pytest.fixture
def client():
    from app import app          # imported here so only the form tests need the app
    app.config["TESTING"] = True
    return app.test_client()


# ------------------------------------------------------------------- helpers

def in_one_hour():
    return (datetime.now() + timedelta(hours=1)).replace(microsecond=0)


def make_task(item, category):
    """An (item, type, started, due, done) task, as add() and update() expect."""
    started = datetime.now().replace(microsecond=0)
    return (item, category, started, in_one_hour(), None)


def form_time(moment):
    """How a <input type="datetime-local"> sends a time."""
    return moment.strftime("%Y-%m-%dT%H:%M")


def saved_row(connect, item):
    """Read a task back from the database, as it is stored right now."""
    connect.commit()   # end the previous read so we see what add()/update() committed
    with connect.cursor() as cursor:
        cursor.execute("SELECT item, type FROM ToDoData WHERE item = %s", (item,))
        return cursor.fetchone()


# Acceptance Criterion 1:
# Users can assign a category to a task.

@needs_db
def test_user_can_assign_a_category_when_adding_a_task(client, clear, connect):
    client.post("/add", data={
        "item": "Study Python",
        "type": "School",
        "due": form_time(in_one_hour()),
    })

    assert saved_row(connect, "Study Python")["type"] == "School"


@needs_db
def test_user_can_change_the_category_of_an_existing_task(client, clear, connect):
    add(make_task("Study Python", "School"))

    client.post("/update", data={
        "item": "Study Python",
        "type": "Work",
        "due": form_time(in_one_hour()),
    })

    assert saved_row(connect, "Study Python")["type"] == "Work"


def test_category_name_is_normalized():
    assert category_key(" School ") == "school"
    assert category_key("school") == "school"
    assert category_key("SCHOOL") == "school"


# Acceptance Criterion 2:
# Tasks in the same category use a consistent category colour.

def test_same_category_has_same_colour():
    assert category_colour("School") == category_colour("School")


def test_all_tasks_in_a_category_share_one_colour():
    tasks = [
        {"item": "Read chapter 3", "type": "School"},
        {"item": "Lab report", "type": " school "},
        {"item": "Study for exam", "type": "SCHOOL"},
    ]

    assert len({category_colour(task["type"]) for task in tasks}) == 1


def test_category_colour_ignores_case_and_spaces():
    assert category_colour(" School ") == category_colour("school")
    assert category_colour("SCHOOL") == category_colour("school")


def test_category_colour_is_from_palette():
    assert category_colour("Work") in PALETTE


def test_different_categories_get_valid_colours():
    assert category_colour("School") in PALETTE
    assert category_colour("Work") in PALETTE
    assert category_colour("Personal") in PALETTE


def test_different_categories_can_get_different_colours():
    names = ["School", "Work", "Personal", "Health", "Travel", "Finance", "Fitness", "Hobbies"]

    assert len({category_colour(name) for name in names}) > 1


def colour_in_new_process(seed):
    code = "from src.category import category_colour; print(category_colour('School'))"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        env={**os.environ, "PYTHONHASHSEED": str(seed)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_colour_is_the_same_every_time_the_program_runs():
    # Python's built-in hash() changes between runs; a colour based on it would too.
    assert len({colour_in_new_process(seed) for seed in (1, 2, 3)}) == 1


# Acceptance Criterion 3:
# Category information is saved to the database.

@needs_db
def test_category_is_saved_to_database(clear, connect):
    add(make_task("Study Python", "School"))

    assert saved_row(connect, "Study Python")["type"] == "School"


@needs_db
def test_category_is_updated_in_database(clear, connect):
    add(make_task("Study Python", "School"))

    update(make_task("Study Python", "Work"))

    assert saved_row(connect, "Study Python")["type"] == "Work"


@needs_db
def test_category_persists_in_a_brand_new_connection(clear):
    add(make_task("Complete assignment", "School"))

    fresh = open_connection()
    try:
        assert saved_row(fresh, "Complete assignment")["type"] == "School"
    finally:
        fresh.close()


@needs_db
def test_colour_is_the_same_after_a_round_trip_through_the_database(clear, connect):
    add(make_task("Study Python", "School"))

    stored_category = saved_row(connect, "Study Python")["type"]

    assert category_colour(stored_category) == category_colour("School")


# Acceptance Criterion 4:
# Tasks without a category can still be displayed.

def test_empty_category_returns_default_colour():
    assert category_colour("") == NO_CATEGORY_COLOUR


def test_none_category_returns_default_colour():
    assert category_colour(None) == NO_CATEGORY_COLOUR


def test_blank_category_returns_default_colour_and_label():
    assert category_colour("   ") == NO_CATEGORY_COLOUR
    assert category_label("   ") == NO_CATEGORY_LABEL


def test_empty_category_returns_default_label():
    assert category_label("") == NO_CATEGORY_LABEL


def test_none_category_returns_default_label():
    assert category_label(None) == NO_CATEGORY_LABEL


def test_task_without_category_can_be_displayed():
    task = {"title": "Buy groceries", "type": None}

    assert category_label(task["type"]) == NO_CATEGORY_LABEL
    assert category_colour(task["type"]) == NO_CATEGORY_COLOUR


@needs_db
def test_task_without_category_can_be_saved_and_read_back(clear, connect):
    add(make_task("Buy groceries", None))

    row = saved_row(connect, "Buy groceries")

    assert row is not None
    assert category_label(row["type"]) == NO_CATEGORY_LABEL
    assert category_colour(row["type"]) == NO_CATEGORY_COLOUR


@needs_db
def test_task_without_category_appears_on_the_page(client, clear):
    client.post("/add", data={
        "item": "Buy groceries",
        "type": "",
        "due": form_time(in_one_hour()),
    })

    response = client.get("/")

    assert response.status_code == 200
    assert "Buy groceries" in response.get_data(as_text=True)


# Additional tests for category suggestions.

def test_known_categories_returns_unique_categories():
    tasks = [
        {"type": "School"},
        {"type": "Work"},
        {"type": "School"},
        {"type": "Personal"},
    ]

    assert known_categories(tasks) == ["Personal", "School", "Work"]


def test_known_categories_ignores_case_and_spaces():
    tasks = [
        {"type": "School"},
        {"type": " school "},
        {"type": "SCHOOL"},
    ]

    assert known_categories(tasks) == ["School"]


def test_known_categories_ignores_empty_categories():
    tasks = [
        {"type": "School"},
        {"type": ""},
        {"type": None},
        {"type": "Work"},
    ]

    assert known_categories(tasks) == ["School", "Work"]


def test_known_categories_handles_empty_task_list():
    assert known_categories([]) == []