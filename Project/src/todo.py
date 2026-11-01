"""The To-Do list, stored in the team's MySQL database.

A task is a tuple (item, type, started, due, done). The item identifies the task.

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import os

import pymysql
from pymysql.constants import CLIENT

TABLE = "ToDoData"   # tests point this at a throwaway table instead

_SETTINGS = ("SE101_DB_HOST", "SE101_DB_PORT", "SE101_DB_USER",
             "SE101_DB_PASSWORD", "SE101_DB_NAME", "SE101_DB_CA")


def _connect():
    """Open a connection using the details in the environment.

    Raises RuntimeError naming any setting that is missing, before trying to connect.
    """
    missing = [name for name in _SETTINGS if not os.environ.get(name)]
    if missing:
        raise RuntimeError("not set in the environment: " + ", ".join(missing))

    return pymysql.connect(
        host=os.environ["SE101_DB_HOST"],
        port=int(os.environ["SE101_DB_PORT"]),
        user=os.environ["SE101_DB_USER"],
        password=os.environ["SE101_DB_PASSWORD"],
        database=os.environ["SE101_DB_NAME"],
        ssl={"ca": os.environ["SE101_DB_CA"]},
        # Count the rows an UPDATE matched, not just the ones it changed, so update()
        # can tell a task that is already up to date from one that does not exist.
        client_flag=CLIENT.FOUND_ROWS,
    )


def add(task):
    """Add task, a tuple (item, type, started, due, done).

    Raises ValueError if a task with the same item already exists; the existing task is
    left unchanged. Items that differ only in case count as the same item.
    """
    connection = _connect()
    try:
        with connection.cursor() as cursor:
            # TABLE is a constant, not user input; only values can be placeholders.
            cursor.execute(
                f"INSERT INTO {TABLE} (item, type, started, due, done) "
                "VALUES (%s, %s, %s, %s, %s)",
                task,
            )
        connection.commit()
    except pymysql.err.IntegrityError:
        raise ValueError(f"a task with item {task[0]!r} already exists") from None
    finally:
        connection.close()


def update(task):
    """Update an existing task using its item as the identifier.

    task is (item, type, started, due, done).
    Raises ValueError if the task does not exist.
    """
    item, task_type, started, due, done = task

    connection = _connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"UPDATE {TABLE} "
                "SET type = %s, started = %s, due = %s, done = %s "
                "WHERE item = %s",
                (task_type, started, due, done, item),
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    f"a task with item {item!r} does not exist"
                )

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
