import os
from datetime import datetime, timedelta

import pymysql
import pytest
from dotenv import load_dotenv

from src.add import add
from src.priority import (
    PRIORITY_LEVELS,
    PRIORITY_COLOURS,
    NO_PRIORITY_LABEL,
    normalise_priority,
    priority_colour,
    priority_label,
    set_priority,
    get_priorities,
)

load_dotenv()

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
    add(), set_priority() and the Flask app read the SE101_DB_* settings and open their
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
    """Create the table if needed, and add the priority column if the table lacks it."""
    with connect.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS ToDoData"
                       "(item VARCHAR(255) PRIMARY KEY, "
                       "type VARCHAR(255), "
                       "started DATETIME, "
                       "due DATETIME, "
                       "done DATETIME, "
                       "priority VARCHAR(10) NULL);")
        cursor.execute("SELECT COUNT(*) AS n FROM information_schema.columns "
                       "WHERE table_schema = DATABASE() AND table_name = 'ToDoData' "
                       "AND column_name = 'priority'")
        if cursor.fetchone()["n"] == 0:
            cursor.execute("ALTER TABLE ToDoData ADD COLUMN priority VARCHAR(10) NULL")


@pytest.fixture
def clear(create_table, connect):
    """Empty the table before and after each database test (the functions commit their rows)."""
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


def make_task(item, category="Work"):
    started = datetime.now().replace(microsecond=0)
    return (item, category, started, in_one_hour(), None)


def form_time(moment):
    """How a <input type="datetime-local"> sends a time."""
    return moment.strftime("%Y-%m-%dT%H:%M")


def saved_priority(connect, item):
    """Read a task's priority back from the database, as it is stored right now."""
    connect.commit()   # end the previous read so we see what was committed since
    with connect.cursor() as cursor:
        cursor.execute("SELECT priority FROM ToDoData WHERE item = %s", (item,))
        row = cursor.fetchone()
    assert row is not None, f"no task with item {item!r} was saved"
    return row["priority"]


def rows_for(page, item):
    """Every table row on the page that shows this task (it can appear in several lists)."""
    rows = [chunk for chunk in page.split("<tr>") if f"<td>{item}</td>" in chunk]
    assert rows, f"{item!r} is not on the page"
    return rows


def section(page, heading):
    """The part of the page under one <h2> heading (Next, Today, Tomorrow, All Tasks)."""
    marker = f"<h2>{heading}</h2>"
    assert marker in page, f"missing section {heading!r}"
    return page.split(marker, 1)[1].split("<h2>", 1)[0]


# ------------------------------------------------- the levels and their colours

def test_normalise_priority_accepts_each_level_in_any_case_and_spacing():
    for level in PRIORITY_LEVELS:
        assert normalise_priority(level) == level
        assert normalise_priority(level.upper()) == level
        assert normalise_priority(f"  {level.lower()} ") == level


def test_normalise_priority_returns_none_when_no_priority_given():
    assert normalise_priority(None) is None
    assert normalise_priority("") is None
    assert normalise_priority("   ") is None


@pytest.mark.parametrize("bad", ["urgent", "5", "high priority", 5])
def test_normalise_priority_rejects_an_unknown_level(bad):
    with pytest.raises(ValueError, match="priority must be one of"):
        normalise_priority(bad)


def test_each_priority_level_has_its_own_colour():
    assert set(PRIORITY_COLOURS) == set(PRIORITY_LEVELS)
    assert len(set(PRIORITY_COLOURS.values())) == len(PRIORITY_LEVELS)


def test_priority_colour_is_the_colour_of_that_level():
    for level in PRIORITY_LEVELS:
        assert priority_colour(level) == PRIORITY_COLOURS[level]
        assert priority_colour(f" {level.lower()} ") == PRIORITY_COLOURS[level]


def test_no_priority_has_no_colour():
    assert priority_colour(None) is None
    assert priority_colour("") is None
    assert priority_colour("   ") is None


def test_priority_label_is_the_level_or_the_no_priority_text():
    assert priority_label("High") == "High"
    assert priority_label(" low ") == "Low"
    assert priority_label(None) == NO_PRIORITY_LABEL
    assert priority_label("") == NO_PRIORITY_LABEL


def test_unrecognised_stored_value_is_shown_as_no_priority():
    assert priority_colour("urgent") is None
    assert priority_label("urgent") == NO_PRIORITY_LABEL


# ------------------------------------------------- saving the priority (database)

@needs_db
def test_set_priority_saves_the_level(clear, connect):
    add(make_task("Study Python"))

    set_priority("Study Python", "High")

    assert saved_priority(connect, "Study Python") == "High"


@needs_db
def test_set_priority_can_change_the_level(clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "High")

    set_priority("Study Python", "low")

    assert saved_priority(connect, "Study Python") == "Low"


@needs_db
def test_set_priority_none_clears_the_priority(clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "High")

    set_priority("Study Python", None)

    assert saved_priority(connect, "Study Python") is None


@needs_db
def test_set_priority_rejects_a_bad_level_and_keeps_the_old_one(clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "High")

    with pytest.raises(ValueError, match="priority must be one of"):
        set_priority("Study Python", "urgent")

    assert saved_priority(connect, "Study Python") == "High"


@needs_db
def test_set_priority_for_an_unknown_task_raises(clear):
    with pytest.raises(ValueError, match="does not exist"):
        set_priority("No such task", "High")


@needs_db
def test_saving_the_priority_a_task_already_has_is_not_an_error(clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "High")

    set_priority("Study Python", "High")

    assert saved_priority(connect, "Study Python") == "High"


@needs_db
def test_a_task_added_without_a_priority_has_none(clear, connect):
    add(make_task("Buy groceries"))

    assert saved_priority(connect, "Buy groceries") is None


@needs_db
def test_get_priorities_returns_every_task_with_or_without_a_priority(clear):
    add(make_task("Study Python"))
    add(make_task("Buy groceries"))
    set_priority("Study Python", "High")

    assert get_priorities() == {"Study Python": "High", "Buy groceries": None}


# ----------------------------------------- the add and edit forms, and the page

@needs_db
def test_add_form_saves_the_chosen_priority(client, clear, connect):
    client.post("/add", data={
        "item": "Study Python", "type": "School",
        "due": form_time(in_one_hour()), "priority": "High",
    })

    assert saved_priority(connect, "Study Python") == "High"


@needs_db
def test_add_form_without_a_priority_still_adds_the_task(client, clear, connect):
    client.post("/add", data={
        "item": "Buy groceries", "type": "",
        "due": form_time(in_one_hour()), "priority": "",
    })

    assert saved_priority(connect, "Buy groceries") is None


@needs_db
def test_add_form_with_an_invalid_priority_saves_nothing(client, clear, connect):
    response = client.post("/add", data={
        "item": "Study Python", "type": "School",
        "due": form_time(in_one_hour()), "priority": "urgent",
    }, follow_redirects=True)

    assert "Could not add task" in response.get_data(as_text=True)
    with connect.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS n FROM ToDoData")
        assert cursor.fetchone()["n"] == 0


@needs_db
def test_edit_form_changes_the_priority(client, clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "Low")

    client.post("/update", data={
        "item": "Study Python", "type": "School",
        "due": form_time(in_one_hour()), "priority": "High",
    })

    assert saved_priority(connect, "Study Python") == "High"


@needs_db
def test_edit_form_with_a_blank_priority_clears_it(client, clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "High")

    client.post("/update", data={
        "item": "Study Python", "type": "School",
        "due": form_time(in_one_hour()), "priority": "",
    })

    assert saved_priority(connect, "Study Python") is None


@needs_db
def test_edit_form_with_an_invalid_priority_keeps_existing(client, clear, connect):
    add(make_task("Study Python"))
    set_priority("Study Python", "Medium")

    response = client.post("/update", data={
        "item": "Study Python", "type": "School",
        "due": form_time(in_one_hour()), "priority": "urgent",
    }, follow_redirects=True)

    assert "Could not update task" in response.get_data(as_text=True)
    assert saved_priority(connect, "Study Python") == "Medium"


@needs_db
def test_add_and_edit_forms_offer_every_priority_level(client, clear):
    add(make_task("Study Python"))

    page = client.get("/").get_data(as_text=True)

    assert page.count('<select name="priority">') >= 2   # the add form and the task's edit form
    for level in PRIORITY_LEVELS:
        assert f'<option value="{level}"' in page


@needs_db
def test_edit_form_has_the_current_priority_selected(client, clear):
    add(make_task("Study Python"))
    set_priority("Study Python", "Medium")

    page = client.get("/").get_data(as_text=True)

    assert '<option value="Medium" selected>' in page


@needs_db
def test_page_shows_each_levels_own_colour_next_to_its_task(client, clear):
    for level in PRIORITY_LEVELS:
        add(make_task(f"{level} task"))
        set_priority(f"{level} task", level)

    page = client.get("/").get_data(as_text=True)

    for level in PRIORITY_LEVELS:
        for row in rows_for(page, f"{level} task"):
            assert f"background: {PRIORITY_COLOURS[level]}" in row
            assert f">{level}</span>" in row.replace("\n", "").replace("  ", "")


@needs_db
def test_priority_colour_shows_in_every_list_the_task_appears_in(client, clear):
    # Due at 23:59 today and tomorrow, so which list each task is in does not depend on the time of day.
    today_due = datetime.now().replace(hour=23, minute=59, second=0, microsecond=0)
    add(("Today task", "Work", datetime.now().replace(microsecond=0), today_due, None))
    add(("Tomorrow task", "Work", datetime.now().replace(microsecond=0), today_due + timedelta(days=1), None))
    set_priority("Today task", "High")
    set_priority("Tomorrow task", "Low")

    page = client.get("/").get_data(as_text=True)

    expected = {
        "Next": ["Today task"],
        "Today": ["Today task"],
        "Tomorrow": ["Tomorrow task"],
    }
    if "<h2>All Tasks</h2>" in page:
        expected["All Tasks"] = ["Today task", "Tomorrow task"]

    colours = {"Today task": PRIORITY_COLOURS["High"], "Tomorrow task": PRIORITY_COLOURS["Low"]}
    for heading, items in expected.items():
        for item in items:
            for row in rows_for(section(page, heading), item):
                assert f"background: {colours[item]}" in row, f"{item!r} in {heading}"


@needs_db
def test_task_without_a_priority_displays_with_no_colour(client, clear):
    add(make_task("Buy groceries"))

    page = client.get("/").get_data(as_text=True)

    for row in rows_for(page, "Buy groceries"):
        assert NO_PRIORITY_LABEL in row
        assert 'class="priority"' not in row
        assert "background:" not in row