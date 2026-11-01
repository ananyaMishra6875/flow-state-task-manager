
import sys
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from next import find_next_task, next as get_next


def make_task(item, due, done=None):
    return {
        "item": item,
        "type": "school",
        "started": None,
        "due": datetime.fromisoformat(due),
        "done": done,
    }


# Test 1: Select the earliest due task
def test_earliest_due():
    tasks = [
        make_task("Homework", "2026-11-05"),
        make_task("Laundry", "2026-11-03"),
    ]
    assert find_next_task(tasks)["item"] == "Laundry"


# Test 2: Ignore completed tasks
def test_ignore_completed():
    tasks = [
        make_task("Homework", "2026-11-02", datetime(2026, 11, 1)),
        make_task("Laundry", "2026-11-05"),
    ]
    assert find_next_task(tasks)["item"] == "Laundry"


# Test 3: All tasks are completed
def test_all_completed():
    tasks = [
        make_task("Homework", "2026-11-02", datetime(2026, 11, 1)),
    ]
    assert find_next_task(tasks) is None


# Test 4: No tasks exist
def test_empty_list():
    assert find_next_task([]) is None


# Test 5: Same due date - alphabetical order
def test_same_due_date():
    tasks = [
        make_task("Zebra", "2026-11-05"),
        make_task("Apple", "2026-11-05"),
    ]
    assert find_next_task(tasks)["item"] == "Apple"


# Test 6: Earlier time on the same day
def test_earlier_time():
    tasks = [
        make_task("Evening", "2026-11-05 20:00:00"),
        make_task("Morning", "2026-11-05 09:00:00"),
    ]
    assert find_next_task(tasks)["item"] == "Morning"


# Test 7: next() returns the correct database task
def test_next_database_result():
    tasks = [
        make_task("Homework", "2026-11-05"),
        make_task("Laundry", "2026-11-03"),
    ]

    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = tasks

    result = get_next(connection)

    assert result["item"] == "Laundry"
    cursor.execute.assert_called_once()


# Test 8: next() raises an error if database has no tasks
def test_next_empty_database():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = []

    with pytest.raises(ValueError, match="No tasks found"):
        get_next(connection)


# Test 9: next() raises an error if all tasks are completed
def test_next_all_completed():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = [
        make_task("Homework", "2026-11-02", datetime(2026, 11, 1))
    ]

    with pytest.raises(ValueError, match="No tasks found"):
        get_next(connection)
