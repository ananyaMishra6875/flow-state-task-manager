
from unittest.mock import patch

from app import app, filter_tasks

app.config["TESTING"] = True
app.config["SECRET_KEY"] = "test-only-secret-key"


# Mock task used for the Next section
next_task = {
    "item": "Next task",
    "type": "Other",
    "started": None,
    "due": None,
    "done": None,
}


# Test 1: Selecting a tag shows only matching tasks
def test_filter_matching_tag():
    tasks = [
        {"item": "Math homework", "type": "School"},
        {"item": "Buy groceries", "type": "Personal"},
    ]

    result = filter_tasks(tasks, "School")

    assert result == [{"item": "Math homework", "type": "School"}]


# Test 2: Show all returns every task
def test_show_all():
    tasks = [
        {"item": "Math homework", "type": "School"},
        {"item": "Buy groceries", "type": "Personal"},
    ]

    assert filter_tasks(tasks, "") == tasks


# Test 3: Untagged tasks remain visible with Show all
def test_untagged_tasks_visible_with_show_all():
    tasks = [
        {"item": "Math homework", "type": "School"},
        {"item": "Untitled task", "type": None},
    ]

    assert filter_tasks(tasks, "") == tasks


# Test 4: No matching tasks returns an empty list
def test_no_matching_tasks():
    tasks = [
        {"item": "Math homework", "type": "School"},
    ]

    assert filter_tasks(tasks, "Personal") == []


# Test 5: Homepage displays only matching tasks
def test_homepage_filters_tasks():
    school = {"item": "Math homework", "type": "School"}
    personal = {"item": "Buy groceries", "type": "Personal"}

    with patch("app.today", return_value=[school, personal]), \
         patch("app.tomorrow", return_value=[]), \
         patch("app.with_connection", return_value=next_task), \
         app.test_client() as client:

        response = client.get("/?tag=School")

    assert response.status_code == 200
    assert b"Math homework" in response.data
    assert b"Buy groceries" not in response.data
    assert b"Next task" not in response.data


# Test 6: Homepage Show all displays every task
def test_homepage_show_all():
    school = {"item": "Math homework", "type": "School"}
    personal = {"item": "Buy groceries", "type": "Personal"}

    with patch("app.today", return_value=[school, personal]), \
         patch("app.tomorrow", return_value=[]), \
         patch("app.with_connection", return_value=next_task), \
         app.test_client() as client:

        response = client.get("/")

    assert response.status_code == 200
    assert b"Math homework" in response.data
    assert b"Buy groceries" in response.data
    assert b"Next task" in response.data


# Test 7: Selected tag remains selected
def test_selected_tag_stays_selected():
    school = {"item": "Math homework", "type": "School"}

    with patch("app.today", return_value=[school]), \
         patch("app.tomorrow", return_value=[]), \
         patch("app.with_connection", return_value=next_task), \
         app.test_client() as client:

        response = client.get("/?tag=School")

    assert response.status_code == 200
    assert b'value="School" selected' in response.data
