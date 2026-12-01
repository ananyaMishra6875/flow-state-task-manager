import pytest
import pymysql
from pymysql.constants import CLIENT

from src import database


def set_database_settings(monkeypatch, prefix, host="localhost"):
    values = {
        "HOST": host,
        "PORT": "3306",
        "USER": "test-user",
        "PASSWORD": "test-password",
        "NAME": "team_test",
    }
    for name, value in values.items():
        monkeypatch.setenv(prefix + name, value)


def test_connect_uses_requested_settings_and_connection_options(monkeypatch):
    prefix = "CUSTOM_DB_"
    set_database_settings(monkeypatch, prefix)
    monkeypatch.setenv(prefix + "CA", "test-ca.pem")

    connection = object()
    monkeypatch.setattr(pymysql, "connect", lambda **kwargs: (connection, kwargs))

    result, options = database.connect(
        settings_prefix=prefix,
        cursorclass=pymysql.cursors.DictCursor,
        found_rows=True,
    )

    assert result is connection
    assert options == {
        "host": "localhost",
        "port": 3306,
        "user": "test-user",
        "password": "test-password",
        "database": "team_test",
        "ssl": {"ca": "test-ca.pem"},
        "cursorclass": pymysql.cursors.DictCursor,
        "client_flag": CLIENT.FOUND_ROWS,
    }


def test_connect_requires_a_ca_for_remote_database(monkeypatch):
    prefix = "CUSTOM_DB_"
    set_database_settings(monkeypatch, prefix, host="db.example")

    with pytest.raises(RuntimeError, match="CUSTOM_DB_CA"):
        database.connect(settings_prefix=prefix)
