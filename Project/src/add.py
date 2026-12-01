"""The To-Do list, stored in the team's MySQL database.

A task is a tuple (item, type, started, due, done). The item identifies the task.

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import pymysql

from src.database import connect

TABLE = "ToDoData"   # tests point this at a throwaway table instead


def add(task, connection=None):
    """Add task, a tuple (item, type, started, due, done).

    Raises ValueError if a task with the same item already exists; the existing task is
    left unchanged. Items that differ only in case count as the same item.
    """
    owns_connection = connection is None
    if owns_connection:
        connection = connect()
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
        if owns_connection:
            connection.close()