import calendar
from datetime import datetime
from unittest.mock import patch

from app import app


def test_calendar_page_loads():
    with app.test_client() as client:
        with patch("app.connect") as mock_connect:
            mock_connect.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = []

            response = client.get("/calendar")

    assert response.status_code == 200


def test_calendar_displays_current_month():
    with app.test_client() as client:
        with patch("app.connect") as mock_connect:
            mock_connect.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = []

            response = client.get("/calendar")

    current = datetime.now()
    assert f"{calendar.month_name[current.month]} {current.year}".encode() in response.data


def test_calendar_displays_task_on_due_date():
    current = datetime.now()
    task = {
        "item": "Test Calendar",
        "type": "School",
        "started": current,
        "due": current.replace(day=15),
        "done": None,
    }

    with app.test_client() as client:
        with patch("app.connect") as mock_connect:
            mock_connect.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = [task]

            response = client.get("/calendar")

    assert response.status_code == 200
    assert b"Test Calendar" in response.data
    assert b"<strong>15</strong>" in response.data


def test_calendar_grid_has_correct_weeks():
    current = datetime.now()
    weeks = calendar.monthcalendar(current.year, current.month)

    assert all(len(week) == 7 for week in weeks)
    assert sum(day != 0 for week in weeks for day in week) == calendar.monthrange(current.year, current.month)[1]