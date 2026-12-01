"""Unit tests for the overdue task section."""

from datetime import datetime
from unittest.mock import MagicMock

from src.overdue import overdue


def make_connection(rows):
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = rows
    return connection, cursor


def test_overdue_returns_database_results():
    rows = [
        {"item": "Old assignment", "due": datetime(2026, 11, 20, 9, 0)},
        {"item": "Old quiz", "due": datetime(2026, 11, 21, 9, 0)},
    ]
    connection, cursor = make_connection(rows)
    current = datetime(2026, 11, 24, 12, 0)

    assert overdue(current, connection) == rows

    sql, parameters = cursor.execute.call_args.args
    assert "done IS NULL" in sql
    assert "due IS NOT NULL" in sql
    assert "due < %s" in sql
    assert "ORDER BY due ASC" in sql
    assert "CASE LOWER(TRIM(priority))" in sql
    assert "WHEN 'high' THEN 0" in sql
    assert "WHEN 'medium' THEN 1" in sql
    assert "WHEN 'low' THEN 2" in sql
    assert "item ASC" not in sql
    assert parameters == (current,)


def test_overdue_returns_empty_list_when_nothing_is_overdue():
    connection, _ = make_connection([])

    result = overdue(datetime(2026, 11, 24, 12, 0), connection)

    assert result == []
