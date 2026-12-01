"""Task categories and their colours (US-7, #17).

A task's category is stored in the existing `type` column of ToDoData, so saving a
category needs no schema change: add() and update() already store it.

A category's colour is not stored. It is worked out from the category's name, so
the same category gets the same colour in every view, after every restart and on
every machine, and the calendar (US-9) can reuse it.
"""

import zlib

# Light enough that the dark badge text (#111) stays readable on every one.
PALETTE = (
    "#8ecae6",  # blue
    "#90be6d",  # green
    "#ffb703",  # yellow
    "#f28482",  # red
    "#cdb4db",  # purple
    "#84dcc6",  # teal
    "#f4a261",  # orange
    "#ffafcc",  # pink
)

NO_CATEGORY_COLOUR = "#e5e7eb"
NO_CATEGORY_LABEL = "Uncategorized"


def category_key(name):
    """The form used to compare categories: ' School ' and 'school' are the same one."""
    return (name or "").strip().lower()

def category_colour(name):
    """The colour for a category, from PALETTE; grey when there is no category.

    Python's built-in hash() changes every time the program starts, so it would give
    a category a different colour after each restart. crc32 always gives the same
    number for the same text.
    """
    key = category_key(name)
    if not key:
        return NO_CATEGORY_COLOUR
    return PALETTE[zlib.crc32(key.encode("utf-8")) % len(PALETTE)]

def category_label(name):
    """The text to show for a category: as the user typed it, or 'Uncategorized'."""
    return (name or "").strip() or NO_CATEGORY_LABEL

def known_categories(tasks):
    """The categories used by tasks, once each, sorted; for the form's suggestions.

    Names that differ only in case or spaces count once, shown as first seen.
    """
    seen = {}
    for task in tasks:
        key = category_key(task.get("type"))
        if key and key not in seen:
            seen[key] = category_label(task.get("type"))
    return sorted(seen.values(), key=str.lower)