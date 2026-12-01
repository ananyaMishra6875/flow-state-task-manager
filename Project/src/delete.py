import logging

import pymysql

logger = logging.getLogger(__name__)

def delete(task, connection):
    """Delete the task identified by ``task[0]`` using the supplied connection.

    Commit on success. If no row matches, raise ValueError; on any exception,
    roll back and re-raise it.
    """
    logger.debug("delete called for item %s", task[0])

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM ToDoData WHERE item = %s",
                (task[0],),
            )
            if cursor.rowcount == 0:
                logger.warning("delete rejected for unknown item %s", task[0])
                raise ValueError("a task with that item does not exist")

        connection.commit()
        logger.info("deleted task %s", task[0])
    except Exception:
        connection.rollback()
        logger.exception("failed to delete task %s", task[0])
        raise
    finally:
        logger.debug("delete finished for item %s", task[0])