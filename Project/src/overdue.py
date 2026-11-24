"""Find unfinished tasks whose deadlines have passed."""


def overdue(current, connection):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM ToDoData "
            "WHERE done IS NULL "
            "AND due IS NOT NULL "
            "AND due < %s "
            "ORDER BY due ASC, item ASC",
            (current,),
        )
        return list(cursor.fetchall())
