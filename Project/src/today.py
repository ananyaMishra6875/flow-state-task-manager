"""Query unfinished ToDoData tasks due on the computer's current date."""

import logging
from datetime import date

from src.database import connect

logger = logging.getLogger(__name__)

tasks = []


def today(connection=None):
    """Return today's unfinished rows ordered by due time and item.

    If ``connection`` is supplied, leave it open; otherwise open and close one.
    """
    logger.debug("today called")
    owns_connection = connection is None
    if owns_connection:
        connection = connect()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT item, type, started, due, done "
                "FROM ToDoData "
                "WHERE done IS NULL AND DATE(due) = %s "
                "ORDER BY due ASC, item ASC",
                (date.today(),)
            )
            due_today = cursor.fetchall()
    finally:
        if owns_connection:
            connection.close()

    logger.info("Found %s tasks due today", len(due_today))
    return list(due_today)