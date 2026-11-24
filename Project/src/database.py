"""Shared MySQL connection setup for the application and its tests."""

import os

import pymysql
from pymysql.constants import CLIENT


def connect(
    *,
    settings_prefix="SE101_DB_",
    cursorclass=None,
    found_rows=False,
):
    """Open a configured MySQL connection.

    ``settings_prefix`` lets test helpers use a separate set of credentials without
    duplicating connection and SSL configuration.
    """
    names = ("HOST", "PORT", "USER", "PASSWORD", "NAME")
    missing = [settings_prefix + name for name in names
               if not os.environ.get(settings_prefix + name)]
    if missing:
        raise RuntimeError("Not set in the environment: " + ", ".join(missing))

    host = os.environ[settings_prefix + "HOST"]
    ca = os.environ.get(settings_prefix + "CA")
    if ca:
        ssl_options = {"ca": ca}
    elif host in ("localhost", "127.0.0.1", "::1"):
        ssl_options = None
    else:
        raise RuntimeError(
            f"{settings_prefix}CA is not set, and {host} is not this machine"
        )

    options = {
        "host": host,
        "port": int(os.environ[settings_prefix + "PORT"]),
        "user": os.environ[settings_prefix + "USER"],
        "password": os.environ[settings_prefix + "PASSWORD"],
        "database": os.environ[settings_prefix + "NAME"],
        "ssl": ssl_options,
    }
    if cursorclass is not None:
        options["cursorclass"] = cursorclass
    if found_rows:
        options["client_flag"] = CLIENT.FOUND_ROWS

    return pymysql.connect(**options)
