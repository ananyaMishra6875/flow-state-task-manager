"""Query tomorrow's unfinished tasks from the configured MySQL table.

A task is a tuple (item, type, started, due, done). The item identifies the task.

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

from datetime import date, datetime, time, timedelta

from src.database import connect

TABLE = "ToDoData"  # Tests may override this to use an isolated table.


def tomorrow(connection=None):
    """Return the unfinished tasks due on tomorrow's date, at any time of day, earliest first.

    "Tomorrow" is the day after today on this computer's clock. Ties follow the
    database's item order. Returns an empty list when nothing is due tomorrow.
    If ``connection`` is supplied, leave it open; otherwise open and close one.
    """
    start = datetime.combine(date.today() + timedelta(days=1), time.min)
    end = start + timedelta(days=1)
    owns_connection = connection is None
    if owns_connection:
        connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT item, type, started, due, done FROM {TABLE} "
                "WHERE done IS NULL AND due >= %s AND due < %s "
                "ORDER BY due, item",
                (start, end),
            )
            return list(cursor.fetchall())
    finally:
        if owns_connection:
            connection.close()
