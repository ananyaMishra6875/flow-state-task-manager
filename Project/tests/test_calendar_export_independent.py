"""Independent acceptance tests for calendar export (issue #23).

The Flask route is rendered with a fake read-only database connection. Node.js is used
to execute the template's actual client-side export script without adding test packages.
"""

import json
import os
import re
import shutil
import subprocess
from datetime import datetime

import pytest

import app as webapp


NODE = shutil.which("node")

_NODE_RUNNER = r"""
const vm = require('node:vm');
const fs = require('node:fs');
const script = fs.readFileSync(0, 'utf8');
const result = {};
const link = {
  click() {
    result.filename = this.download;
    result.href = this.href;
  }
};
const context = {
  Blob: class {
    constructor(parts, options) {
      result.content = parts.join('');
      result.type = options.type;
    }
  },
  URL: {
    createObjectURL() { return 'blob:test-calendar-export'; },
    revokeObjectURL() {}
  },
  document: {
    body: {
      appendChild() {},
      removeChild() {}
    },
    createElement() { return link; }
  },
  Date,
  Number,
  String,
  encodeURIComponent
};
vm.runInNewContext(script + '\ndownloadICS();', context);
process.stdout.write(JSON.stringify(result));
"""


class ExportCursor:
    def __init__(self, rows, connection):
        self.rows = rows
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, query, parameters):
        self.connection.queries.append((query, parameters))

    def fetchall(self):
        return self.rows


class ExportConnection:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []
        self.closed = False

    def cursor(self):
        return ExportCursor(self.rows, self)

    def close(self):
        self.closed = True


@pytest.fixture
def render_calendar(monkeypatch):
    def render(tasks):
        connection = ExportConnection(tasks)
        monkeypatch.setattr(webapp, "connect", lambda: connection)

        with webapp.app.test_client() as client:
            response = client.get("/calendar?year=2026&month=11")

        assert response.status_code == 200
        return response.get_data(as_text=True), connection

    return render


def task(item, due, category="School"):
    return {
        "item": item,
        "type": category,
        "started": datetime(2026, 11, 1, 9),
        "due": due,
        "done": None,
    }


def execute_export(page, timezone=None):
    if NODE is None:
        pytest.skip("Node.js is required to execute the calendar export script")

    match = re.search(r"<script>\s*(.*?)\s*</script>", page, re.DOTALL)
    assert match is not None, "calendar page must include its export script"
    env = dict(os.environ)
    if timezone is not None:
        env["TZ"] = timezone
    result = subprocess.run(
        [NODE, "-e", _NODE_RUNNER],
        input=match.group(1),
        env=env,
        text=True,
        capture_output=True,
        check=True,
        timeout=10,
    )
    return json.loads(result.stdout)


def parse_events(content):
    events = []
    current = None
    for line in content.split("\r\n"):
        if line == "BEGIN:VEVENT":
            assert current is None
            current = {}
        elif line == "END:VEVENT":
            assert current is not None
            events.append(current)
            current = None
        elif current is not None:
            name, separator, value = line.partition(":")
            assert separator, f"malformed event line: {line!r}"
            current[name] = value
    assert current is None
    return events


def test_export_downloads_calendar_events_for_dated_tasks(render_calendar):
    page, connection = render_calendar([
        task("Biology, midterm; review\\notes", datetime(2026, 11, 12, 14, 30)),
        task("Unscheduled", None),
    ])

    assert re.search(
        r'<button[^>]*onclick="downloadICS\(\)"[^>]*>Export Calendar</button>',
        page,
    )
    download = execute_export(page)
    events = parse_events(download["content"])

    assert download["filename"] == "flow-state-2026-11.ics"
    assert download["type"] == "text/calendar;charset=utf-8"
    assert download["content"].startswith("BEGIN:VCALENDAR\r\n")
    assert download["content"].rstrip("\r\n").endswith("END:VCALENDAR")
    assert [event["SUMMARY"] for event in events] == [
        r"Biology\, midterm\; review\\notes"
    ]
    # Deadlines are local times, so they export as floating times with no "Z" (D-2).
    assert events[0]["DTSTART"] == "20261112T143000"
    assert "DTSTAMP" in events[0]
    assert "Unscheduled" not in download["content"]
    assert connection.closed
    assert len(connection.queries) == 1
    assert connection.queries[0][0].lstrip().startswith("SELECT")


def test_export_uses_rfc_line_terminators(render_calendar):
    page, _ = render_calendar([
        task("Quiz", datetime(2026, 11, 20, 9, 0)),
    ])
    content = execute_export(page)["content"]

    assert content.endswith("\r\n")


def test_export_has_valid_event_boundaries(render_calendar):
    page, _ = render_calendar([
        task("Quiz", datetime(2026, 11, 20, 9, 0)),
    ])
    events = parse_events(execute_export(page)["content"])

    assert len(events) == 1
    assert "UID" in events[0]
    assert "SUMMARY" in events[0]
    assert "DTSTART" in events[0]
    if "DTEND" in events[0]:
        assert events[0]["DTEND"] > events[0]["DTSTART"]


def test_empty_calendar_downloads_empty_valid_calendar(render_calendar):
    page, _ = render_calendar([])
    download = execute_export(page)
    content = download["content"]

    assert content.startswith("BEGIN:VCALENDAR\r\n")
    assert content.rstrip("\r\n").endswith("END:VCALENDAR")
    assert parse_events(content) == []


@pytest.mark.parametrize("timezone", ["America/Toronto", "Asia/Tokyo"])
def test_export_keeps_the_local_due_time_in_any_browser_timezone(render_calendar, timezone):
    """D-2: a task due 23:59 must not move to 18:59 (or the next day) when exported."""
    page, _ = render_calendar([
        task("Linear algebra final", datetime(2026, 11, 15, 23, 59)),
    ])
    download = execute_export(page, timezone=timezone)
    events = parse_events(download["content"])

    assert events[0]["DTSTART"] == "20261115T235900"
    assert events[0]["DTSTAMP"].endswith("Z")
