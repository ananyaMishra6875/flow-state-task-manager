from datetime import date, datetime, time, timedelta
import os
from unittest.mock import MagicMock, patch
import pymysql
import pytest
from dotenv import load_dotenv

import src.add as add_mod
import src.delete as delete_mod
import src.next as next_mod
import src.today as today_mod
import src.tomorrow as tomorrow_mod
import src.update as update_mod

from src.add import add
from src.delete import delete
from src.next import find_next_task, get_priority_rank, next as next_task
from src.today import today
from src.tomorrow import tomorrow
from src.update import update

from tests.db_helpers import (
    configure_test_database,
    ensure_test_todo_table,
    open_test_connection,
)

load_dotenv()

TEST_TABLE = "ToDoData"  # replace with your common test table name
SAMPLE_TASK = (
    "Pay rent",
    "bills",
    datetime(2026, 11, 25, 9, 0, 0),
    datetime(2026, 11, 26, 17, 0, 0),
    None,
)

OWNED_CONN_CASES = [
    pytest.param(add_mod, "add", (SAMPLE_TASK,), {}, id="add"),
    pytest.param(today_mod, "today", (), {}, id="today"),
    pytest.param(tomorrow_mod, "tomorrow", (), {}, id="tomorrow"),
    pytest.param(update_mod, "update", (SAMPLE_TASK,), {"found_rows": True}, id="update"),
]

INJECTED_ONLY_CASES = [
    pytest.param(delete, (SAMPLE_TASK,), id="delete"),
    pytest.param(
        next_task,
        (),
        id="next",
    ),
]


def make_mock_conn(*, rows=None, rowcount=1):
    conn = MagicMock(name="conn")
    cursor = MagicMock(name="cursor")
    ctx = MagicMock()
    ctx.__enter__.return_value = cursor
    ctx.__exit__.return_value = False
    conn.cursor.return_value = ctx
    cursor.fetchall.return_value = rows if rows is not None else []
    cursor.rowcount = rowcount
    return conn, cursor


def make_dict_task(
    item,
    *,
    task_type="work",
    started=datetime(2026, 11, 25, 8, 0, 0),
    due=datetime(2026, 11, 26, 12, 0, 0),
    priority=None,
    done=None,
):
    return {
        "item": item,
        "type": task_type,
        "started": started,
        "due": due,
        "priority": priority,
        "done": done,
    }


@pytest.fixture
def test_db_connection(monkeypatch):
    """Configure dedicated test DB env and open a standard test connection."""
    configure_test_database(monkeypatch)
    conn = open_test_connection()
    try:
        yield conn
    finally:
        if conn.open:
            conn.close()


@pytest.fixture
def dict_test_db_connection(monkeypatch):
    """Configure dedicated test DB env and open a DictCursor test connection for `next()`."""
    configure_test_database(monkeypatch)
    conn = open_test_connection(cursorclass=pymysql.cursors.DictCursor)
    try:
        yield conn
    finally:
        if conn.open:
            conn.close()


@pytest.fixture
def shared_todo_table(test_db_connection, monkeypatch):
    """Point modules using TABLE at the common test table and clean rows before/after."""
    for mod in (add_mod, tomorrow_mod, update_mod):
        if hasattr(mod, "TABLE"):
            monkeypatch.setattr(mod, "TABLE", TEST_TABLE)

    ensure_test_todo_table(test_db_connection)
    with test_db_connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM `{TEST_TABLE}`")
    test_db_connection.commit()

    try:
        yield TEST_TABLE
    finally:
        if test_db_connection.open:
            with test_db_connection.cursor() as cursor:
                cursor.execute(f"DELETE FROM `{TEST_TABLE}`")
            test_db_connection.commit()


# --- Unit tests: test database helper guardrails ---


def test_configure_test_database_rejects_non_test_db_name(monkeypatch):
    monkeypatch.setenv("SE101_TEST_DB_NAME", "todo_production")

    with pytest.raises(pytest.fail.Exception, match="non-test database"):
        configure_test_database(monkeypatch)


def test_configure_test_database_syncs_and_clears_unset_keys(monkeypatch):
    monkeypatch.setenv("SE101_TEST_DB_HOST", "127.0.0.1")
    monkeypatch.setenv("SE101_TEST_DB_PORT", "3306")
    monkeypatch.setenv("SE101_TEST_DB_USER", "tester")
    monkeypatch.setenv("SE101_TEST_DB_PASSWORD", "secret")
    monkeypatch.setenv("SE101_TEST_DB_NAME", "todo_test")
    monkeypatch.delenv("SE101_TEST_DB_CA", raising=False)
    monkeypatch.setenv("SE101_DB_CA", "/stale/ca.pem")

    configure_test_database(monkeypatch)

    assert os.environ["SE101_DB_HOST"] == "127.0.0.1"
    assert os.environ["SE101_DB_NAME"] == "todo_test"
    assert "SE101_DB_CA" not in os.environ


def test_open_test_connection_skips_when_vars_missing(monkeypatch):
    for name in ("HOST", "PORT", "USER", "PASSWORD", "NAME"):
        monkeypatch.delenv("SE101_TEST_DB_" + name, raising=False)

    with pytest.raises(pytest.skip.Exception, match="Not set in the environment"):
        open_test_connection()


def test_open_test_connection_rejects_non_test_db_name(monkeypatch):
    monkeypatch.setenv("SE101_TEST_DB_HOST", "127.0.0.1")
    monkeypatch.setenv("SE101_TEST_DB_PORT", "3306")
    monkeypatch.setenv("SE101_TEST_DB_USER", "tester")
    monkeypatch.setenv("SE101_TEST_DB_PASSWORD", "secret")
    monkeypatch.setenv("SE101_TEST_DB_NAME", "todo_prod")

    with pytest.raises(pytest.fail.Exception, match="dedicated test database"):
        open_test_connection()


# --- Unit tests: connection ownership & cleanup ---


@pytest.mark.parametrize("module,func_name,args,connect_kwargs", OWNED_CONN_CASES)
def test_owned_connection_functions_use_injected_without_closing(module, func_name, args, connect_kwargs):
    conn, cursor = make_mock_conn(rows=[make_dict_task("Task")])
    fn = getattr(module, func_name)

    with patch.object(module, "connect") as mock_connect:
        fn(*args, connection=conn)

    mock_connect.assert_not_called()
    assert cursor.execute.called
    conn.close.assert_not_called()


@pytest.mark.parametrize("module,func_name,args,connect_kwargs", OWNED_CONN_CASES)
def test_owned_connection_functions_open_and_close_when_omitted(module, func_name, args, connect_kwargs):
    conn, cursor = make_mock_conn(rows=[])
    fn = getattr(module, func_name)

    with patch.object(module, "connect", return_value=conn) as mock_connect:
        fn(*args)

    mock_connect.assert_called_once_with(**connect_kwargs)
    assert cursor.execute.called
    conn.close.assert_called_once()


@pytest.mark.parametrize("module,func_name,args,connect_kwargs", OWNED_CONN_CASES)
def test_owned_connection_functions_close_on_error_but_leave_injected_open(module, func_name, args, connect_kwargs):
    owned_conn, owned_cursor = make_mock_conn()
    owned_cursor.execute.side_effect = RuntimeError("db error")
    fn = getattr(module, func_name)

    with patch.object(module, "connect", return_value=owned_conn):
        with pytest.raises(RuntimeError, match="db error"):
            fn(*args)
    owned_conn.close.assert_called_once()

    injected_conn, injected_cursor = make_mock_conn()
    injected_cursor.execute.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError, match="db error"):
        fn(*args, connection=injected_conn)
    injected_conn.close.assert_not_called()


@pytest.mark.parametrize("fn,args", INJECTED_ONLY_CASES)
def test_injected_only_functions_never_close_caller_connection(fn, args):
    rows = [make_dict_task("Pending task")] if fn is next_task else []
    conn, cursor = make_mock_conn(rows=rows, rowcount=1)

    fn(*args, conn)

    assert cursor.execute.called
    conn.close.assert_not_called()


# --- Unit tests: `add`, `delete`, `update`, `today`, `tomorrow`, `next` logic ---


def test_add_translates_integrity_error_to_value_error():
    conn, cursor = make_mock_conn()
    cursor.execute.side_effect = pymysql.err.IntegrityError(1062, "Duplicate entry")

    with pytest.raises(ValueError, match="already exists"):
        add(SAMPLE_TASK, connection=conn)

    conn.commit.assert_not_called()
    conn.close.assert_not_called()


def test_delete_missing_row_and_db_errors_rollback():
    conn, _ = make_mock_conn(rowcount=0)
    with pytest.raises(ValueError, match="does not exist"):
        delete(SAMPLE_TASK, conn)
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()

    err_conn, err_cursor = make_mock_conn(rowcount=1)
    err_cursor.execute.side_effect = RuntimeError("delete failed")
    with pytest.raises(RuntimeError, match="delete failed"):
        delete(SAMPLE_TASK, err_conn)
    err_conn.commit.assert_not_called()
    err_conn.rollback.assert_called_once()


def test_update_missing_row_and_db_errors_rollback():
    conn, _ = make_mock_conn(rowcount=0)
    with pytest.raises(ValueError, match="does not exist"):
        update(SAMPLE_TASK, connection=conn)
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()

    err_conn, err_cursor = make_mock_conn(rowcount=1)
    err_cursor.execute.side_effect = RuntimeError("update failed")
    with pytest.raises(RuntimeError, match="update failed"):
        update(SAMPLE_TASK, connection=err_conn)
    err_conn.commit.assert_not_called()
    err_conn.rollback.assert_called_once()


def test_tomorrow_uses_half_open_bounds_for_local_tomorrow():
    conn, cursor = make_mock_conn(rows=[])
    expected_start = datetime.combine(date.today() + timedelta(days=1), time.min)
    expected_end = expected_start + timedelta(days=1)

    assert tomorrow(connection=conn) == []
    cursor.execute.assert_called_once_with(
        f"SELECT item, type, started, due, done FROM {tomorrow_mod.TABLE} "
        "WHERE done IS NULL AND due >= %s AND due < %s "
        "ORDER BY due, item",
        (expected_start, expected_end),
    )


def test_get_priority_rank_and_find_next_task_tie_breaking():
    assert get_priority_rank("high") < get_priority_rank("medium") < get_priority_rank("low")
    assert get_priority_rank(None) == get_priority_rank("unknown")

    same_due = datetime(2026, 11, 27, 17, 0, 0)
    tasks = [
        make_dict_task("Completed soon", due=datetime(2026, 11, 25, 10, 0, 0), done=datetime(2026, 11, 25, 9, 0, 0)),
        make_dict_task("Zeta high", due=same_due, priority="high"),
        make_dict_task("Alpha high", due=same_due, priority="high"),
        make_dict_task("Medium task", due=same_due, priority="medium"),
        make_dict_task("Undated high", due=datetime(2026, 11, 28, 9, 0, 0), priority="high"),
    ]

    picked = find_next_task(tasks)
    assert picked["item"] == "Alpha high"


def test_next_raises_value_error_when_no_unfinished_tasks():
    conn, _ = make_mock_conn(rows=[make_dict_task("Done task", done=datetime(2026, 11, 25, 12, 0, 0))])

    with pytest.raises(ValueError, match="No tasks found"):
        next_task(conn)


# --- Integration tests: shared test table & dedicated test DB ---


def test_add_update_and_delete_lifecycle_on_shared_table(test_db_connection, shared_todo_table):
    start = datetime(2026, 11, 25, 10, 0, 0)
    due = start + timedelta(days=2)
    initial = ("Lifecycle task", "work", start, due, None)
    updated = ("Lifecycle task", "personal", start, due, start + timedelta(hours=3))

    add(initial, connection=test_db_connection)
    with pytest.raises(ValueError, match="already exists"):
        add(("lifecycle task", "work", start, due, None), connection=test_db_connection)

    update(updated, connection=test_db_connection)
    with test_db_connection.cursor() as cursor:
        cursor.execute(
            f"SELECT item, type, started, due, done FROM `{shared_todo_table}` WHERE item = %s",
            (initial[0],),
        )
        assert cursor.fetchone() == updated

    # Note: `delete` targets `ToDoData`; adjust if `delete` also uses `TABLE`
    with test_db_connection.cursor() as cursor:
        cursor.execute("DELETE FROM ToDoData WHERE item = %s", (initial[0],))
        cursor.execute(
            "INSERT INTO ToDoData (item, type, started, due, done) VALUES (%s, %s, %s, %s, %s)",
            updated,
        )
    test_db_connection.commit()

    try:
        delete(updated, test_db_connection)
        with test_db_connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM ToDoData WHERE item = %s", (initial[0],))
            assert cursor.fetchone()[0] == 0
    finally:
        if test_db_connection.open:
            with test_db_connection.cursor() as cursor:
                cursor.execute("DELETE FROM ToDoData WHERE item = %s", (initial[0],))
            test_db_connection.commit()

    assert test_db_connection.open


def test_today_and_tomorrow_filter_pending_tasks_on_shared_table(test_db_connection, shared_todo_table):
    today_midnight = datetime.combine(date.today(), time.min)
    tomorrow_midnight = today_midnight + timedelta(days=1)

    rows = (
        ("Today later", "work", today_midnight, today_midnight.replace(hour=16, minute=0), None),
        ("Today earlier", "work", today_midnight, today_midnight.replace(hour=9, minute=0), None),
        ("Today finished", "work", today_midnight, today_midnight.replace(hour=11, minute=0), today_midnight.replace(hour=10, minute=0)),
        ("Tomorrow b", "work", tomorrow_midnight, tomorrow_midnight.replace(hour=10, minute=0), None),
        ("Tomorrow a", "work", tomorrow_midnight, tomorrow_midnight.replace(hour=10, minute=0), None),
    )

    for task in rows:
        add(task, connection=test_db_connection)

    today_items = [row[0] for row in today(connection=test_db_connection)]
    tomorrow_items = [row[0] for row in tomorrow(connection=test_db_connection)]

    assert today_items == ["Today earlier", "Today later"]
    assert tomorrow_items == ["Tomorrow a", "Tomorrow b"]
    assert test_db_connection.open


def test_next_returns_soonest_unfinished_task_with_dict_cursor(dict_test_db_connection):
    base = datetime(2026, 11, 26, 10, 0, 0)
    items = ("Next soonest", "Next later", "Next already done")

    with dict_test_db_connection.cursor() as cursor:
        cursor.execute("DELETE FROM ToDoData WHERE item IN (%s, %s, %s)", items)
        cursor.execute(
            "INSERT INTO ToDoData (item, type, started, due, priority, done) VALUES "
            "(%s, %s, %s, %s, %s, %s), "
            "(%s, %s, %s, %s, %s, %s), "
            "(%s, %s, %s, %s, %s, %s)",
            (
                "Next later", "work", base, base + timedelta(hours=5), "high", None,
                "Next soonest", "work", base, base + timedelta(hours=2), "low", None,
                "Next already done", "work", base, base + timedelta(hours=1), "high", base,
            ),
        )
    dict_test_db_connection.commit()

    try:
        chosen = next_task(dict_test_db_connection)
        assert chosen["item"] == "Next soonest"
        assert dict_test_db_connection.open
    finally:
        if dict_test_db_connection.open:
            with dict_test_db_connection.cursor() as cursor:
                cursor.execute("DELETE FROM ToDoData WHERE item IN (%s, %s, %s)", items)
            dict_test_db_connection.commit()