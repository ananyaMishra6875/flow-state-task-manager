from datetime import datetime
import re

from app import app


def test_task_with_deadline_renders_countdown(monkeypatch):
    task = {
        "item": "essay",
        "type": "school",
        "started": datetime(2026, 11, 1, 9),
        "due": datetime(2099, 1, 2, 15, 30),
        "done": None,
    }

    monkeypatch.setattr("app.today", lambda: [task])
    monkeypatch.setattr("app.tomorrow", lambda: [])
    monkeypatch.setattr("app.with_connection", lambda *args: task)

    with app.test_client() as client:
        response = client.get("/")

    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'class="countdown"' in page
    assert 'data-due="2099-01-02T15:30:00"' in page
    assert "left" in page


def test_completed_task_renders_done_without_countdown(monkeypatch):
    task = {
        "item": "finished essay",
        "type": "school",
        "started": datetime(2026, 11, 1, 9),
        "due": datetime(2099, 1, 2, 15, 30),
        "done": datetime(2026, 11, 1, 12),
    }

    monkeypatch.setattr("app.today", lambda: [task])
    monkeypatch.setattr("app.tomorrow", lambda: [])
    monkeypatch.setattr("app.with_connection", lambda *args: task)

    with app.test_client() as client:
        response = client.get("/")

    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "finished essay" in page
    assert re.search(r">\s*done\s*</td>", page)
    assert 'class="countdown"' not in page
