"""The To-Do list, stored in the team's MySQL database.

A task is a tuple (item, type, started, due, done). The item identifies the task.

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import pymysql

from src.database import connect

TABLE = "ToDoData"   # tests point this at a throwaway table instead


def update(task, connection=None):
    """Update an existing task using its item as the identifier.

    task is (item, type, started, due, done).
    Raises ValueError if the task does not exist.
    """
    item, task_type, started, due, done = task

    owns_connection = connection is None
    if owns_connection:
        connection = connect(found_rows=True)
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
        if owns_connection:
            connection.close()
