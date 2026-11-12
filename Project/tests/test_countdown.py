from datetime import datetime, timedelta
import pytest

from app import app, format_countdown


# Tests for format_countdown()

def test_countdown_seconds():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current + timedelta(seconds=30)

    assert format_countdown(due, current) == "30s left"


def test_countdown_minutes():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current + timedelta(minutes=5, seconds=30)

    assert format_countdown(due, current) == "5m 30s left"


def test_countdown_hours():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current + timedelta(hours=2, minutes=30)

    assert format_countdown(due, current) == "2h 30m 0s left"


def test_countdown_days():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current + timedelta(days=2, hours=3, minutes=15)

    assert format_countdown(due, current) == "2d 3h 15m 0s left"


def test_countdown_overdue():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current - timedelta(minutes=5)

    assert format_countdown(due, current) == "overdue by 5m 0s"


def test_countdown_exact_deadline():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current

    assert format_countdown(due, current) == "0s left"


def test_countdown_invalid_input():
    assert format_countdown("2026-11-12") == ""


# Tests for Flask countdown filter

def test_countdown_template_filter():
    current = datetime(2026, 11, 12, 10, 0, 0)
    due = current + timedelta(minutes=10)

    with app.app_context():
        result = app.jinja_env.filters["countdown"](due)

    assert result.endswith("left")


# Tests for dt_iso()

def test_dt_iso_valid_datetime():
    due = datetime(2026, 11, 12, 14, 30, 0)

    with app.app_context():
        result = app.jinja_env.filters["dt_iso"](due)

    assert result == "2026-11-12T14:30:00"


def test_dt_iso_invalid_input():
    with app.app_context():
        result = app.jinja_env.filters["dt_iso"]("not a date")

    assert result == ""