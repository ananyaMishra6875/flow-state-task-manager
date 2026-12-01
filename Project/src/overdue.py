"""Find unfinished tasks whose deadlines have passed."""


def overdue(current, connection):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM ToDoData "
            "WHERE done IS NULL "
            "AND due IS NOT NULL "
            "AND due < %s "
            "ORDER BY due ASC, CASE LOWER(TRIM(priority)) "
"WHEN 'high' THEN 0 "
"WHEN 'medium' THEN 1 "
"WHEN 'low' THEN 2 "
"ELSE 3 END ASC",
            (current,),
        )
        return list(cursor.fetchall())
