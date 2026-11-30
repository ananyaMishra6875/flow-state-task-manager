"""An in-memory stand-in for the ToDoData table, for tests that need no MySQL server.

It understands only the statements the application sends. Anything else fails the test,
so a changed query is noticed here instead of silently returning nothing. Writes are
kept only after commit(), as in MySQL, so a forgotten commit is noticed too.

It does not check SQL syntax, column types or collation in general: the database tests
(SE101_TEST_DB_*) are still needed for that.
"""

import pymysql

COLUMNS = ("item", "type", "started", "due", "done", "priority")


def _refuse(**options):
    raise AssertionError("this test tried to open a real database connection")


class FakeDatabase:
    def __init__(self):
        self.rows = {}           # committed rows, by lower-case item
        self.connections = []
        self.fail_with = None    # set to an exception to make every query raise it

    def install(self, monkeypatch, module):
        """Make module.connect() use this database, and refuse real connections."""
        monkeypatch.setattr(module, "connect", self.connect)
        monkeypatch.setattr(pymysql, "connect", _refuse)

    def connect(self, **options):
        connection = FakeConnection(self)
        self.connections.append(connection)
        return connection

    def store(self, item, **values):
        """Put a committed row straight into the table."""
        row = {**dict.fromkeys(COLUMNS), "item": item, **values}
        self.rows[item.lower()] = row
        return row

    def get(self, item):
        return self.rows.get(item.lower())

    @property
    def all_closed(self):
        return all(not connection.open for connection in self.connections)


class FakeConnection:
    def __init__(self, database):
        self.database = database
        self.open = True
        self.commits = 0
        self.rollbacks = 0
        self._reset()

    def _reset(self):
        self.working = {key: dict(row) for key, row in self.database.rows.items()}

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1
        self.database.rows = {key: dict(row) for key, row in self.working.items()}

    def rollback(self):
        self.rollbacks += 1
        self._reset()

    def close(self):
        assert self.open, "connection closed twice"
        self.open = False


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.rowcount = 0
        self.result = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def fetchall(self):
        return list(self.result)

    def fetchone(self):
        return self.result[0] if self.result else None

    def execute(self, sql, params=()):
        if self.connection.database.fail_with is not None:
            raise self.connection.database.fail_with
        rows = self.connection.working
        sql = " ".join(sql.split())

        if sql.startswith("INSERT INTO ToDoData (item, type, started, due, done)"):
            key = params[0].lower()
            if key in rows:
                raise pymysql.err.IntegrityError(1062, "Duplicate entry")
            rows[key] = {**dict.fromkeys(COLUMNS), **dict(zip(COLUMNS, params))}
            self.rowcount = 1
        elif sql.startswith("UPDATE ToDoData SET type = %s, started = %s, due = %s, done = %s"):
            *values, item = params
            self._change(item, dict(zip(("type", "started", "due", "done"), values)))
        elif sql.startswith("UPDATE ToDoData SET priority = %s WHERE item"):
            self._change(params[1], {"priority": params[0]})
        elif sql.startswith("DELETE FROM ToDoData WHERE item"):
            self.rowcount = 1 if rows.pop(params[0].lower(), None) else 0
        elif sql.startswith("SELECT") and "WHERE YEAR(due) = %s AND MONTH(due) = %s" in sql:
            self._found(sql, [r for r in rows.values()
                              if r["due"] and (r["due"].year, r["due"].month) == tuple(params)])
        elif sql.startswith("SELECT") and "AND due < %s" in sql:     # the overdue list (#25)
            late = [r for r in rows.values()
                    if r["done"] is None and r["due"] and r["due"] < params[0]]
            self._found(sql, sorted(late, key=lambda r: r["due"]))
        elif sql.startswith("SELECT") and sql.endswith("WHERE item = %s"):
            self._found(sql, [rows[params[0].lower()]] if params[0].lower() in rows else [])
        elif sql.startswith("SELECT") and sql.endswith("FROM ToDoData"):
            self._found(sql, rows.values())
        else:
            raise AssertionError(f"the fake database does not know this query: {sql}")

    def _change(self, item, values):
        row = self.connection.working.get(item.lower())
        self.rowcount = 1 if row else 0       # like CLIENT.FOUND_ROWS: rows matched
        if row:
            row.update(values)

    def _found(self, sql, rows):
        names = sql[len("SELECT "):sql.index(" FROM")].split(", ")
        names = COLUMNS if names == ["*"] else names
        self.result = [{name: row[name] for name in names} for row in rows]
