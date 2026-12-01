"""Priority levels for tasks: their names and colours, and saving a task's priority.

A task's priority is stored in the `priority` column of the ToDoData table. The column is
NULL for a task with no priority. To add the column to an existing database, run:

    ALTER TABLE ToDoData ADD COLUMN priority VARCHAR(10) NULL;

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import pymysql

from src.database import connect

TABLE = "ToDoData"

# Most important first. Each level has its own colour.
PRIORITY_LEVELS = ("High", "Medium", "Low")
PRIORITY_COLOURS = {
    "High": "#b00200",     # red
    "Medium": "#e65100",   # orange
    "Low": "#2e7d32",      # green
}

# A task with no priority has no colour at all, and shows this text.
NO_PRIORITY_LABEL = "No priority"


def normalise_priority(value):
    """Return the standard spelling of a priority level, or None if none was given.

    ' high ' and 'HIGH' both give 'High'. None, '' and blank text give None.
    Raises ValueError for any other text, so a mistyped level is never saved.
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    for level in PRIORITY_LEVELS:
        if level.lower() == text.lower():
            return level
    raise ValueError(
        f"priority must be one of {', '.join(PRIORITY_LEVELS)} (or left blank), got {text!r}"
    )


def priority_colour(value):
    """Return the colour for a priority level, or None for a task with no priority.

    A value that is not a known level (for example, bad data already in the database)
    is treated as no priority, so the task still displays.
    """
    try:
        level = normalise_priority(value)
    except ValueError:
        return None
    return PRIORITY_COLOURS[level] if level else None


def priority_label(value):
    """Return the text to show for a priority: the level, or NO_PRIORITY_LABEL."""
    try:
        return normalise_priority(value) or NO_PRIORITY_LABEL
    except ValueError:
        return NO_PRIORITY_LABEL


def set_priority(item, priority, connection=None):
    """Save the priority of the task whose item is `item`. None or blank clears it.

    Commit on success and roll back on error. Raises ValueError for an invalid
    priority or when the update reports no affected row. With an owned connection,
    FOUND_ROWS makes an unchanged priority count as a matched row; a supplied
    connection's row-count behavior is preserved.

    If ``connection`` is omitted, open and close one.
    """
    level = normalise_priority(priority)   # check before touching the database

    owns_connection = connection is None
    if owns_connection:
        connection = connect(
            cursorclass=pymysql.cursors.DictCursor,
            found_rows=True,
        )
    try:
        with connection.cursor() as cursor:
            # TABLE is a constant, not user input; only values can be placeholders.
            cursor.execute(
                f"UPDATE {TABLE} SET priority = %s WHERE item = %s",
                (level, item),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"a task with item {item!r} does not exist")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if owns_connection:
            connection.close()


def get_priorities(connection=None):
    """Return ``{item: priority}`` for every task, using a DictCursor.

    A task without a priority maps to None. If ``connection`` is omitted, open
    and close one.
    """
    owns_connection = connection is None
    if owns_connection:
        connection = connect(cursorclass=pymysql.cursors.DictCursor)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT item, priority FROM {TABLE}")
            return {row["item"]: row["priority"] for row in cursor.fetchall()}
    finally:
        if owns_connection:
            connection.close()