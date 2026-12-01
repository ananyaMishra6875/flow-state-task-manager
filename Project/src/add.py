"""Insert tasks into the configured MySQL ToDoData table.

A task is a tuple (item, type, started, due, done). The item identifies the task.

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import pymysql

from src.database import connect

TABLE = "ToDoData"


def add(task, connection=None):
    """Insert a five-field task tuple into ToDoData.

    If ``connection`` is omitted, open and close a connection here. Commit on success.
    MySQL integrity errors are raised as ValueError with duplicate-item wording; whether
    differently cased item values conflict depends on the column's database collation.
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