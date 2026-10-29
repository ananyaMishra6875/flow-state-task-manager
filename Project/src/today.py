"""To-Do application."""

from datetime import date, timedelta

import logging
import os
import sys

import pymysql

logger = logging.getLogger(__name__)

tasks = []

def connect():
    """Open a connection using credentials from the environment."""
    logger.debug("connect called")
    missing = [name for name in
               ("SE101_DB_HOST", "SE101_DB_PORT", "SE101_DB_USER",
                "SE101_DB_PASSWORD", "SE101_DB_NAME")
               if not os.environ.get(name)]
    if missing:
        logger.error("Missing database environment variables: %s", missing)
        sys.exit("Not set in the environment: " + ", ".join(missing))

    ca = os.environ.get("SE101_DB_CA")
    if ca:
        ssl_opts = {"ca": ca}
    elif os.environ["SE101_DB_HOST"] in ("localhost", "127.0.0.1", "::1"):
        ssl_opts = None
    else:
        logger.error("Database CA certificate is missing")
        sys.exit("SE101_DB_CA is not set")

    logger.debug("Opening database connection")
    return pymysql.connect(
        host=os.environ["SE101_DB_HOST"],
        port=int(os.environ["SE101_DB_PORT"]),
        user=os.environ["SE101_DB_USER"],
        password=os.environ["SE101_DB_PASSWORD"],
        database=os.environ["SE101_DB_NAME"],
        ssl=ssl_opts,
    )

def today():
    logger.debug("today called")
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
        connection.close()

    logger.info("Found %s tasks due today", len(due_today))
    return list(due_today)