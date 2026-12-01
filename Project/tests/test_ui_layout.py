"""Unit tests for the shared page layout and navigation (#38).

Every page should share one header and navigation, show messages in the same place, and
give a new user a clear way around. The real Flask routes and templates run; only the
database and the clock are replaced, so no database is needed.

Run from Project/: python -m pytest tests/test_ui_layout.py -v
"""

import re
from datetime import datetime

import pytest

import app as webapp


TASK = {
    "item": "Lab report",
    "type": "School",
    "started": datetime(2026, 11, 1, 9),
    "due": datetime(2099, 1, 2, 15, 30),
    "done": None,
    "priority": None,
}


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        pass

    def fetchall(self):
        return [dict(row) for row in self.rows]


class FakeConnection:
    open = True

    def __init__(self, rows):
        self.rows = rows

    def cursor(self):
        return FakeCursor(self.rows)

    def close(self):
        self.open = False


@pytest.fixture
def client(monkeypatch):
    """A test client whose home page shows TASK and whose calendar is November 2026."""
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 26, 12)

    calendar_tasks = [dict(TASK, due=datetime(2026, 11, 20, 10))]

    monkeypatch.setitem(webapp.app.config, "TESTING", True)
    monkeypatch.setattr(webapp.app, "secret_key", "layout-tests")   # flash needs a session
    monkeypatch.setattr(webapp, "today", lambda: [dict(TASK)])
    monkeypatch.setattr(webapp, "tomorrow", lambda: [])
    monkeypatch.setattr(webapp, "with_connection", lambda *args: dict(TASK))
    monkeypatch.setattr(webapp, "get_priorities", lambda: {})
    monkeypatch.setattr(webapp, "connect", lambda: FakeConnection(calendar_tasks))
    monkeypatch.setattr(webapp, "datetime", FixedDatetime)

    with webapp.app.test_client() as test_client:
        yield test_client


def page(client, url, status=200):
    response = client.get(url)
    assert response.status_code == status
    return response.get_data(as_text=True)


def nav_links(html):
    """{link text: (href, is current page)} for the main navigation."""
    nav = re.search(r'<nav class="site-nav"[^>]*>(.*?)</nav>', html, re.S)
    assert nav, "no main navigation on the page"
    links = re.findall(r'<a href="([^"]*)"([^>]*)>([^<]*)</a>', nav.group(1))
    return {text: (href, 'aria-current="page"' in rest) for href, rest, text in links}


# shared layout

@pytest.mark.parametrize("url", ["/", "/calendar"])
def test_every_page_has_the_same_header_and_navigation(client, url):
    html = page(client, url)

    assert '<a class="brand" href="/">Flow State</a>' in html
    links = nav_links(html)
    assert {text: href for text, (href, _) in links.items()} == {
        "Tasks": "/", "Calendar": "/calendar"}


@pytest.mark.parametrize("url, current", [("/", "Tasks"), ("/calendar", "Calendar")])
def test_navigation_marks_only_the_current_page(client, url, current):
    links = nav_links(page(client, url))

    assert [text for text, (_, is_current) in links.items() if is_current] == [current]


@pytest.mark.parametrize("url, title", [("/", "Tasks · Flow State"),
                                        ("/calendar", "Calendar · Flow State")])
def test_each_page_has_its_own_title(client, url, title):
    assert f"<title>{title}</title>" in page(client, url)


@pytest.mark.parametrize("url", ["/", "/calendar"])
def test_pages_have_a_skip_link_to_the_main_content(client, url):
    html = page(client, url)

    assert '<a class="skip-link" href="#content">' in html
    assert '<main id="content">' in html


def test_flash_messages_show_on_any_page(client):
    with client.session_transaction() as session:
        session["_flashes"] = [("message", "Task added.")]

    html = page(client, "/calendar")

    assert '<div class="flash">Task added.</div>' in html
    assert 'role="status"' in html


def test_no_message_box_when_there_are_no_messages(client):
    assert 'class="flashes"' not in page(client, "/")


# home page

def test_add_form_marks_the_required_fields(client):
    html = page(client, "/")
    form = html.split("<h2>Add a task</h2>", 1)[1].split("</form>", 1)[0]

    assert re.search(r"Task name <span class=\"required\">\(required\)</span>\s*"
                     r"<input name=\"item\" required", form)
    assert re.search(r"Due <span class=\"required\">\(required\)</span>\s*"
                     r"<input type=\"datetime-local\" name=\"due\" required", form)
    assert "Leave blank to use the current time." in form


def test_category_suggestions_list_the_known_categories(client):
    html = page(client, "/")
    datalist = re.search(r'<datalist id="categories">(.*?)</datalist>', html, re.S).group(1)

    assert re.findall(r'<option value="([^"]*)">', datalist) == ["School"]


def test_filter_shows_a_clear_link_only_while_filtering(client):
    assert "Clear filter" not in page(client, "/")

    html = page(client, "/?tag=School")
    assert "Showing only <strong>School</strong> tasks." in html
    assert '<a href="/">Clear filter</a>' in html


def test_task_lists_keep_their_section_headings(client):
    html = page(client, "/")

    for heading in ("Next", "Today", "Tomorrow"):
        assert f"<h2>{heading}</h2>" in html


def test_empty_lists_say_so(client):
    assert '<p class="empty">Nothing due tomorrow.</p>' in page(client, "/")


def test_row_actions_put_complete_first_and_delete_last(client):
    html = page(client, "/")
    row = html.split("<td>Lab report</td>", 1)[1].split("</tr>", 1)[0]

    complete = row.index("Mark complete")
    edit = row.index("<summary>Edit</summary>")
    delete = row.index(">Delete</button>")
    assert complete < edit < delete


def test_delete_asks_for_confirmation(client):
    html = page(client, "/")

    assert re.search(r'<form class="inline delete-form"[^>]*data-item="Lab report"', html)
    assert "confirm(" in html


def test_task_names_in_the_delete_prompt_are_escaped(client, monkeypatch):
    nasty = dict(TASK, item='"><script>alert(1)</script>')
    monkeypatch.setattr(webapp, "today", lambda: [nasty])
    monkeypatch.setattr(webapp, "with_connection", lambda *args: dict(nasty))

    html = page(client, "/")

    assert "<script>alert(1)</script>" not in html
    assert 'data-item="&#34;&gt;&lt;script&gt;' in html


# calendar

def calendar_heading(html):
    return re.search(r"<h1>(.*?)</h1>", html).group(1)


def test_calendar_heading_names_the_current_month(client):
    html = page(client, "/calendar")

    assert calendar_heading(html) == "November 2026"
    assert "11/2026" not in html


@pytest.mark.parametrize("month, name", list(enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], start=1)))
def test_calendar_heading_names_every_month(client, month, name):
    html = page(client, f"/calendar?year=2027&month={month}")

    assert calendar_heading(html) == f"{name} 2027"


@pytest.mark.parametrize("url, expected", [
    ("/calendar?year=2026&month=12", "December 2026"),
    ("/calendar?year=2027&month=1", "January 2027"),
    ("/calendar?year=1&month=1", "January 1"),
    ("/calendar?year=9999&month=12", "December 9999"),
])
def test_calendar_heading_includes_the_year(client, url, expected):
    assert calendar_heading(page(client, url)) == expected


@pytest.mark.parametrize("url", ["/calendar", "/calendar?year=2027&month=3",
                                 "/calendar?year=1&month=1", "/calendar?year=9999&month=12"])
def test_calendar_has_a_button_back_to_task_view(client, url):
    links = re.findall(r'<a class="button-link[^"]*" href="([^"]*)">([^<]*)</a>',
                       page(client, url))

    assert links == [("/", "Back to Task View")]


def test_task_view_button_opens_the_task_list(client):
    href = re.search(r'href="([^"]*)">Back to Task View</a>', page(client, "/calendar")).group(1)

    assert "<h2>Add a task</h2>" in page(client, href)


def test_task_view_button_is_only_on_the_calendar(client):
    assert "Back to Task View" not in page(client, "/")


def test_calendar_highlights_today_in_the_current_month(client):
    html = page(client, "/calendar")

    today_cells = re.findall(r'<td class="day today" aria-current="date">\s*<strong>(\d+)</strong>',
                             html)
    assert today_cells == ["26"]


def test_calendar_does_not_highlight_a_day_in_other_months(client):
    html = page(client, "/calendar?year=2026&month=12")

    assert "today" not in re.sub(r"<script.*?</script>", "", html, flags=re.S).lower()
    assert 'aria-current="date"' not in html


def test_this_month_link_only_appears_away_from_the_current_month(client):
    assert ">This month</a>" not in page(client, "/calendar")

    html = page(client, "/calendar?year=2027&month=3")
    assert '<a href="/calendar">This month</a>' in html


def test_padding_days_are_marked_as_padding(client):
    html = page(client, "/calendar?year=2026&month=11")

    # November 2026 starts on a Sunday: six blank cells before the 1st
    first_row = html.split("<th>Sun</th>", 1)[1].split("<strong>1</strong>", 1)[0]
    assert first_row.count('<td class="pad"></td>') == 6


def test_month_with_tasks_has_no_empty_message(client):
    assert "No tasks are due in" not in page(client, "/calendar")


def test_month_without_tasks_says_so(client, monkeypatch):
    monkeypatch.setattr(webapp, "connect", lambda: FakeConnection([]))

    html = page(client, "/calendar?year=2027&month=3")

    assert '<p class="empty">No tasks are due in March 2027.</p>' in html


# error pages

def test_unknown_page_keeps_the_layout_and_links_home(client):
    html = page(client, "/no-such-page", status=404)

    assert "<h1>Page not found</h1>" in html
    assert nav_links(html)["Tasks"] == ("/", False)
    assert '<a class="button-link" href="/">Back to your tasks</a>' in html


def test_invalid_calendar_month_explains_the_problem_inside_the_layout(client):
    html = page(client, "/calendar?year=2026&month=13", status=400)

    assert "Please provide a valid calendar year and month." in html
    assert nav_links(html)["Calendar"] == ("/calendar", True)   # still on the calendar


# stylesheet

def test_stylesheet_styles_the_layout_classes(client):
    css = client.get("/static/style.css").get_data(as_text=True)

    for selector in (".site-header", ".site-nav", '[aria-current="page"]', ".card",
                     ".task-table", ".calendar", ".today", ".empty", "button.danger"):
        assert selector in css, f"{selector} is not styled"
