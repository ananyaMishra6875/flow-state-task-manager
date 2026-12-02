import os
import calendar
from datetime import date, datetime, timedelta

import pymysql
from typing import Any
from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, url_for
from werkzeug.exceptions import BadRequest, NotFound

load_dotenv()

from src.add import add
from src.delete import delete
from src.update import update
from src.today import today
from src.tomorrow import tomorrow
from src.next import next as next_task
from src.overdue import overdue   # renamed so it doesn't hide Python's next()
from src.category import category_colour, category_key, category_label, known_categories
from src.database import connect as database_connect
from src.priority import (PRIORITY_LEVELS, normalise_priority, priority_colour,
                          priority_label, set_priority, get_priorities)


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")

app.jinja_env.globals["PRIORITY_LEVELS"] = PRIORITY_LEVELS
app.add_template_filter(priority_colour, "priority_colour")
app.add_template_filter(priority_label, "priority_label")

FIELDS = ("item", "type", "started", "due", "done", "priority")

PRIORITY_RANK = {level: idx for idx, level in enumerate(PRIORITY_LEVELS)}
NO_PRIORITY_RANK = len(PRIORITY_LEVELS)

# connections

def connect():
    """Open a configured application connection with dictionary rows."""
    return database_connect(
        cursorclass=pymysql.cursors.DictCursor,
        found_rows=True,
    )


def with_connection(func, *args):
    """Call ``func(*args, connection)`` and close the connection opened here."""
    conn = connect()
    try:
        return func(*args, conn)
    finally:
        if conn.open:
            conn.close()


# helpers

def as_dict(row: Any) -> dict[str, Any]:
    """Return a dict row as-is or map a task tuple to its matching field names."""
    return row if isinstance(row, dict) else dict(zip(FIELDS, row))


def parse_dt(value):
    """'2026-11-02T14:30' from a datetime-local input -> datetime, or None if blank."""
    value = (value or "").strip()
    return datetime.fromisoformat(value) if value else None


def now():
    return datetime.now().replace(microsecond=0)


def task_from_form(for_update=False):
    """Build an (item, type, started, due, done) tuple from the submitted form."""
    item = request.form.get("item", "").strip()
    if not item:
        raise ValueError("item cannot be empty")
    due = parse_dt(request.form.get("due"))
    if due is None:
        raise ValueError("a due date is required")
    started = parse_dt(request.form.get("started")) or now()

    done = None
    if for_update and request.form.get("done"):
        # keep the original finish time if it was already done
        done = parse_dt(request.form.get("done_at")) or now()
    return (item, request.form.get("type", "").strip(), started, due, done)


def run_action(success, failure, action):
    """Run action(), flash its outcome, and redirect to the index."""
    try:
        action()
        flash(success)
    except ValueError as error:           # expected: duplicate, unknown item, or invalid input
        flash(f"{failure}: {error}")
    except Exception:                     # unexpected: log it and flash a generic failure
        app.logger.exception(failure)
        flash(f"{failure}: unexpected error (see the server log)")
    return redirect(url_for("index"))


def safe(label, call, empty):
    """Return call()'s result or ``empty`` after a logged unexpected failure."""
    try:
        return call()
    except ValueError:                    # next() raises when no unfinished task exists
        return empty
    except Exception:
        app.logger.exception("could not load %s", label)
        flash(f"Could not load {label}.")
        return empty


def filter_tasks(tasks, tag):
    """Return tasks whose category exactly equals tag, or all tasks when tag is empty."""
    if not tag:
        return tasks
    return [task for task in tasks if task.get("type") == tag]


def load_homepage_tasks():
    """Load all task data once and derive the homepage views in memory."""
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT item, type, started, due, done, priority "
                "FROM ToDoData"
            )
            tasks = [as_dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()

    today_date = date.today()
    tomorrow_date = today_date + timedelta(days=1)
    tasks_today = []
    tasks_tomorrow = []
    pending = []

    for task in tasks:
        if task["done"] is not None:
            continue

        due = task["due"]
        due_date = due.date() if isinstance(due, datetime) else due

        if due_date == today_date:
            tasks_today.append(task)
        if due_date == tomorrow_date:
            tasks_tomorrow.append(task)
        if due is not None:
            pending.append(task)

    next_task = min(
        pending,
        key=lambda task: (
            task["due"],
            PRIORITY_RANK.get(task.get("priority"), NO_PRIORITY_RANK),
            str(task["item"]),
        ),
    ) if pending else None

    return (
        sort_tasks_by_due_and_priority(tasks_today),
        sort_tasks_by_due_and_priority(tasks_tomorrow),
        [next_task] if next_task is not None else [],
        sort_tasks_by_due_and_priority(tasks),
    )


@app.template_filter("dt_input")
def dt_input(value):
    """Format for <input type="datetime-local">."""
    return value.strftime("%Y-%m-%dT%H:%M") if isinstance(value, datetime) else (value or "")


@app.template_filter("dt_show")
def dt_show(value):
    return value.strftime("%Y-%m-%d %H:%M") if isinstance(value, datetime) else (value or "")

def format_countdown(due, current=None):
    """Format time remaining or overdue; return an empty string for non-datetimes."""
    if not isinstance(due, datetime):
        return ""
    seconds = int((due - (current or datetime.now())).total_seconds())
    overdue = seconds < 0
    seconds = abs(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)

    parts = []
    if days:
        parts.append(f"{days}d")
    if days or hours:
        parts.append(f"{hours}h")
    if days or hours or minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    text = " ".join(parts)
    return f"overdue by {text}" if overdue else f"{text} left"

@app.template_filter("countdown")
def countdown(value):
    return format_countdown(value)

# Category badge filters used by index.html.
app.add_template_filter(category_colour, "category_colour")
app.add_template_filter(category_label, "category_label")
app.add_template_filter(category_key, "category_key")

@app.template_filter("dt_iso")
def dt_iso(value):
    """ISO text the browser's JavaScript can read, e.g. 2026-11-02T14:30:00."""
    return value.strftime("%Y-%m-%dT%H:%M:%S") if isinstance(value, datetime) else ""


def _priority_sort_key(task: dict[str, Any]) -> tuple[int, str]:
    level = normalise_priority(task.get("priority")) if task.get("priority") is not None else None
    rank = PRIORITY_RANK.get(level, NO_PRIORITY_RANK) if level else NO_PRIORITY_RANK
    return (rank, str(task.get("item", "")))


def _due_sort_key(task: dict[str, Any]) -> tuple[int, float]:
    due = task.get("due")
    if isinstance(due, datetime):
        # Timestamps order dated tasks; priority and item break exact-time ties.
        return (0, due.timestamp())
    # Tasks without a due datetime sort after dated ones and order by priority.
    return (1, 0.0)


def sort_tasks_by_due_and_priority(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order dated tasks by due time, then priority and item; undated tasks come last."""
    return sorted(
        tasks,
        key=lambda t: (
            _due_sort_key(t)[0],
            _due_sort_key(t)[1],
            *_priority_sort_key(t),
        ),
    )


# routes

TAG_COLOURS = ("#dbeafe", "#dcfce7", "#fef3c7", "#fce7f3", "#ede9fe", "#cffafe")


@app.template_filter("tag_colour")
def tag_colour(tag):
    """Pick a repeatable background colour for a task category."""
    name = (tag or "").strip().casefold()
    if not name:
        return "#e5e7eb"
    total = sum(ord(letter) for letter in name)
    return TAG_COLOURS[total % len(TAG_COLOURS)]


@app.route("/calendar")
def calendar_view():
    current = datetime.now()
    if "year" in request.args or "month" in request.args:
        year = request.args.get("year", type=int)
        month = request.args.get("month", type=int)
        if year is None or month is None or not (1 <= year <= 9999 and 1 <= month <= 12):
            abort(400, "Please provide a valid calendar year and month.")
    else:
        year, month = current.year, current.month

    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    previous = first_day - timedelta(days=1) if first_day > date.min else None
    following = last_day + timedelta(days=1) if last_day < date.max else None

    weeks = calendar.monthcalendar(year, month)
    # only highlight a day when the month on screen is the current one
    today_day = current.day if (year, month) == (current.year, current.month) else None

    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT item, type, started, due, done FROM ToDoData "
                "WHERE YEAR(due) = %s AND MONTH(due) = %s",
                (year, month),
            )
            tasks = cursor.fetchall()
    finally:
        connection.close()

    # Deadlines are stored as local wall-clock times, so they are exported the same way
    # (an iCalendar "floating" time, with no Z). Sending the datetime itself through
    # tojson would label it GMT and shift it by the viewer's UTC offset.
    export_tasks = [
        {"item": task["item"], "type": task["type"], "due": task["due"].strftime("%Y%m%dT%H%M%S")}
        for task in tasks
        if task["due"] is not None
    ]

    return render_template(
        "calendar.html",
        year=year,
        month=month,
        month_name=calendar.month_name[month],
        today_day=today_day,
        previous=previous,
        following=following,
        weeks=weeks,
        tasks=tasks,
        export_tasks=export_tasks,
    )


@app.route("/")
def index():
    tasks_overdue = safe("overdue tasks", lambda: [as_dict(t) for t in with_connection(overdue, now())], [])
    tag = request.args.get("tag", "").strip()
    if app.config.get("PERFORMANCE_TESTING") or not app.config.get("TESTING"):
        tasks_today, tasks_tomorrow, tasks_next, tasks_all = safe(
            "homepage tasks",
            load_homepage_tasks,
            ([], [], [], []),
        )
    else:
        tasks_today = safe("today's tasks", lambda: [as_dict(t) for t in today()], [])
        tasks_tomorrow = safe("tomorrow's tasks", lambda: [as_dict(t) for t in tomorrow()], [])
        tasks_next = safe("the next task",
                          lambda: [as_dict(with_connection(next_task))], [])
        priorities = safe("priorities", get_priorities, {})
        for tasks in (tasks_today, tasks_tomorrow, tasks_next):
            for task in tasks:
                task["priority"] = priorities.get(task["item"])
        tasks_today = sort_tasks_by_due_and_priority(tasks_today)
        tasks_tomorrow = sort_tasks_by_due_and_priority(tasks_tomorrow)
        tasks_next = sort_tasks_by_due_and_priority(tasks_next)
        tasks_by_item = {}
        for task in tasks_today + tasks_tomorrow + tasks_next:
            tasks_by_item.setdefault(task["item"], task)
        tasks_all = sort_tasks_by_due_and_priority(list(tasks_by_item.values()))

    categories = known_categories(tasks_all)
    tags = sorted({task["type"] for task in tasks_all if task.get("type")})
    tasks_today = filter_tasks(tasks_today, tag)
    tasks_tomorrow = filter_tasks(tasks_tomorrow, tag)
    tasks_next = filter_tasks(tasks_next, tag)
    tasks_all = filter_tasks(tasks_all, tag)

    return render_template("index.html", tasks_overdue=tasks_overdue, tasks_today=tasks_today,
                           tasks_tomorrow=tasks_tomorrow, tasks_next=tasks_next,
                           tasks_all=tasks_all,
                           tags=tags, selected_tag=tag, categories=categories)


# error pages: keep the site header and a way back, instead of Flask's bare page

@app.errorhandler(BadRequest)
def bad_request(error):
    return render_template("error.html", title="Something was wrong with that request",
                           message=error.description), 400


@app.errorhandler(NotFound)
def not_found(error):
    return render_template("error.html", title="Page not found",
                           message="There is no page at this address."), 404


@app.route("/add", methods=["POST"])
def add_task():
    def action():   # in add_task
        priority = normalise_priority(request.form.get("priority"))   # a bad value saves nothing
        task = task_from_form()

        def save(connection):
            add(task, connection)
            if priority:
                set_priority(task[0], priority, connection)

        with_connection(save)
    return run_action("Task added.", "Could not add task", action)


@app.route("/update", methods=["POST"])
def update_task():
    def action():   # in update_task
        priority = normalise_priority(request.form.get("priority"))
        task = task_from_form(for_update=True)

        def save(connection):
            update(task, connection)
            set_priority(task[0], priority, connection)  # blank clears the priority

        with_connection(save)
    return run_action("Task updated.", "Could not update task", action)


@app.route("/delete", methods=["POST"])
def delete_task():
    def action():
        item = request.form.get("item", "").strip()
        if not item:
            raise ValueError("item cannot be empty")
        with_connection(delete, (item, None, None, None, None))
    return run_action("Task deleted.", "Could not delete task", action)

@app.route("/complete", methods=["POST"])
def complete_task():
    def action():
        item = request.form.get("item", "").strip()
        if not item:
            raise ValueError("item cannot be empty")

        def complete(connection):
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT item, type, started, due, done "
                    "FROM ToDoData WHERE item = %s",
                    (item,),
                )
                task = cursor.fetchone()

            if task is None:
                raise ValueError("a task with that item does not exist")

            update(
                (
                    task["item"],
                    task["type"],
                    task["started"],
                    task["due"],
                    datetime.now().replace(microsecond=0),
                ),
                connection,
            )

        with_connection(complete)

    return run_action(
        "Great job! You did it! Task completed.",
        "Could not complete task",
        action,
    )

if __name__ == "__main__":
    app.run(debug=True)