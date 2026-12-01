import logging

import pymysql

logger = logging.getLogger(__name__)

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

def get_priority_rank(value):
    """Return a sort rank, placing unknown or blank priorities after known levels."""
    if not value:
        return len(PRIORITY_ORDER)
    return PRIORITY_ORDER.get(str(value).strip().lower(), len(PRIORITY_ORDER))

def find_next_task(tasks):
    """
    Return the unfinished task that is due soonest.

    Args:
        tasks: An iterable of task dicts, each with the keys
            'item', 'type', 'started', 'due', 'priority' and 'done'
            (the row format returned by a DictCursor).

    Returns:
        The pending task (one whose 'done' is None) with the earliest due
        value. Tasks without a due date sort last. Ties are broken by priority
        (high, medium, low, then unknown/blank) and then item, case-insensitively.
        Returns None if there are no pending tasks.
    """
    logger.debug("find_next_task called")

    # A task is pending if it has no completion time yet.
    pending = [t for t in tasks if t['done'] is None]

    # Compare due dates first, then priority, then item.
    return min(
        pending,
        key=lambda t: (
            t['due'] is None,
            t['due'],
            get_priority_rank(t.get('priority')),
            str(t.get('item', '')).lower(),
        )
    ) if pending else None


def next(connection: pymysql.Connection):
    """
    Fetch all tasks from the database and return the next one to do.

    Args:
        connection: An open pymysql connection that uses a DictCursor,
            so that rows come back as dicts keyed by column name.

    Returns:
        The unfinished task with the earliest due date, as a dict. Tasks without
        a due date sort last; ties follow priority and then case-insensitive
        item order (see find_next_task).

    Raises:
        ValueError: If there are no unfinished tasks, including when
            the table is empty or every task is already done.
    """
    logger.debug("next called")

    # Load every row; the earliest pending one is chosen in Python
    # by find_next_task rather than in SQL.
    with connection.cursor() as cursor:
        cursor.execute("SELECT item, type, started, due, priority, done FROM ToDoData")
        rows = cursor.fetchall()
        logger.debug("fetching rows from table")

    nextTask = find_next_task(rows)

    # find_next_task returns None when nothing is pending; this function
    # treats that case as an error instead of returning None.
    if nextTask is not None:
        return nextTask
    else:
        raise ValueError("No tasks found")