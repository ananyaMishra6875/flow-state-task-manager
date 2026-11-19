"""Priority levels for tasks: their names and colours, and saving a task's priority.

A task's priority is stored in the `priority` column of the ToDoData table. The column is
NULL for a task with no priority. To add the column to an existing database, run:

    ALTER TABLE ToDoData ADD COLUMN priority VARCHAR(10) NULL;

Connection details come from the environment, never from the source:
SE101_DB_HOST, SE101_DB_PORT, SE101_DB_USER, SE101_DB_PASSWORD, SE101_DB_NAME and
SE101_DB_CA (the full path to the service's ca.pem).
"""

import os

import pymysql
from pymysql.constants import CLIENT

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


def _connect():
    """Open a connection using the details in the environment.

    Raises RuntimeError naming any setting that is missing, before trying to connect.
    A server on this machine may be used without SE101_DB_CA; any other server may not.
    """
    names = ("HOST", "PORT", "USER", "PASSWORD", "NAME")
    missing = ["SE101_DB_" + name for name in names if not os.environ.get("SE101_DB_" + name)]
    if missing:
        raise RuntimeError("not set in the environment: " + ", ".join(missing))

    host = os.environ["SE101_DB_HOST"]
    ca = os.environ.get("SE101_DB_CA")
    if ca:
        ssl_options = {"ca": ca}
    elif host in ("localhost", "127.0.0.1", "::1"):
        ssl_options = None
    else:
        raise RuntimeError(f"SE101_DB_CA is not set, and {host} is not this machine")

    return pymysql.connect(
        host=host,
        port=int(os.environ["SE101_DB_PORT"]),
        user=os.environ["SE101_DB_USER"],
        password=os.environ["SE101_DB_PASSWORD"],
        database=os.environ["SE101_DB_NAME"],
        ssl=ssl_options,
        # Count the rows an UPDATE matched, not just the ones it changed, so saving the
        # priority a task already has is not mistaken for a task that does not exist.
        client_flag=CLIENT.FOUND_ROWS,
        cursorclass=pymysql.cursors.DictCursor,
    )


def set_priority(item, priority):
    """Save the priority of the task whose item is `item`. None or blank clears it.

    Raises ValueError if the priority is not a known level (nothing is saved) or if
    no task has that item.
    """
    level = normalise_priority(priority)   # check before touching the database

    connection = _connect()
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
        connection.close()


def get_priorities():
    """Return {item: priority} for every task; the priority is None if it has none."""
    connection = _connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT item, priority FROM {TABLE}")
            return {row["item"]: row["priority"] for row in cursor.fetchall()}
    finally:
        connection.close()