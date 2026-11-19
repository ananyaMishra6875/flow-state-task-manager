# Requirements — Team 12

**Project:** Flow State  
**Course:** SE101 — Fall 2026

## 1. User Stories

### US-1: Add Tasks

As a student, I want to add tasks with names, categories, and due dates so that I can organize my schoolwork.

**Acceptance Criteria:**
- Users can create a task with a name.
- Users can optionally provide a category and due date.
- Tasks are saved to the database and remain available after restarting the application.
- The application prevents duplicate task names.

### US-2: Edit Tasks

As a student, I want to edit existing tasks so that I can update deadlines and other details when my plans change.

**Acceptance Criteria:**
- Users can modify an existing task's name, category, or due date.
- Changes are saved to the database.
- The application displays an error if the task does not exist.
- Renaming a task to an existing task name is rejected.

### US-3: Delete Tasks

As a student, I want to delete tasks so that I can remove activities I no longer need to complete.

**Acceptance Criteria:**
- Users can delete a selected task.
- Deleted tasks no longer appear in the task list.
- Other tasks remain unchanged.

### US-4: Mark Tasks Complete

As a student, I want to mark tasks as completed and receive an encouraging message so that I can track my progress and stay motivated.

**Acceptance Criteria:**
- Users can mark an unfinished task as complete.
- The application records the completion time.
- Completed tasks are visually distinguishable from unfinished tasks.
- An encouraging message appears when a task is completed.
- Completion status is preserved after restarting the application.

### US-5: View Upcoming Tasks

As a student, I want to see which tasks are due next so that I can prioritize my work.

**Acceptance Criteria:**
- The application identifies the unfinished task with the earliest due date.
- Completed tasks are excluded.
- Tasks without due dates do not cause errors.
- If no upcoming task exists, the application displays an appropriate message.

### US-6: View Today's and Tomorrow's Tasks

As a student, I want to see tasks due today or tomorrow so that I can focus on immediate deadlines.

**Acceptance Criteria:**
- The Today view displays tasks with deadlines on the current date.
- The Tomorrow view displays tasks with deadlines on the following date.
- Date filtering works correctly across month and year boundaries.
- The application handles dates with no matching tasks.

### US-7: Assign Categories and Colours

As a student, I want to organize tasks using coloured categories so that I can distinguish different types of schoolwork.

**Acceptance Criteria:**
- Users can assign a category to a task.
- Tasks in the same category use a consistent category colour.
- Category information is saved to the database.
- Tasks without a category can still be displayed.

### US-8: Filter Tasks by Category

As a student, I want to filter tasks by category so that I can focus on a specific type of work.

**Acceptance Criteria:**
- Users can select a category to filter their tasks.
- Only tasks belonging to the selected category are displayed.
- Users can clear the filter to see all tasks.
- An empty result is displayed appropriately when no tasks match.

### US-9: Calendar View

As a student, I want to view my tasks on a calendar so that I can plan my workload across different days.

**Acceptance Criteria:**
- The application displays a monthly calendar.
- Tasks with due dates appear on their corresponding calendar dates.
- Users can navigate between months.
- Category colours are displayed consistently in the calendar.
- Selecting a date displays the tasks due that day.
- Tasks without due dates do not appear on a specific calendar date.

### US-10: Task Countdown

As a student, I want to see how much time remains before a task is due so that I can identify approaching deadlines.

**Acceptance Criteria:**
- Tasks with due dates display the remaining time until their deadlines.
- Overdue tasks are clearly indicated.
- Tasks without due dates do not display a countdown.
- Countdown information reflects the task's current deadline.

### US-11: View and Sort Overdue Tasks

As a student, I want to see overdue tasks separately and sort tasks by deadline so that I can prioritize unfinished work.

**Acceptance Criteria:**
- An unfinished task is identified as overdue when its deadline has passed.
- Overdue tasks appear in a dedicated section.
- Users can view tasks sorted by due date.
- Completed tasks are not treated as unfinished overdue tasks.
- Tasks without due dates do not cause sorting errors.

### US-12: Export Tasks to a Calendar

As a student, I want to export my tasks to my personal calendar so that I can see my deadlines alongside other events.

**Acceptance Criteria:**
- Users can download an `.ics` calendar file containing tasks with due dates.
- Exported events contain the task name and deadline.
- The file uses a valid iCalendar format.
- Tasks without due dates are excluded from date-based calendar events.
- Exporting does not modify tasks in the database.

---

## 2. Domain Model

The application stores tasks in a MySQL database.

### Task Entity

| Attribute | Data Type | Description |
|---|---|---|
| `item` | `VARCHAR(255)` | Unique task name; primary key |
| `type` | `VARCHAR(255)` | Task category |
| `started` | `DATETIME` | Date and time the task was started |
| `due` | `DATETIME` | Task deadline |
| `done` | `DATETIME` | Date and time the task was completed; `NULL` if unfinished |

### Category

A category groups related tasks and provides a consistent visual colour.

| Attribute | Description |
|---|---|
| Category name | Label used to organize tasks |
| Category colour | Colour used to distinguish tasks visually |

Category names are stored in the task's `type` field. Category colours are not stored: each colour is worked out from the category name (ignoring case and surrounding spaces) using a fixed palette in `src/category.py`, so a category always has the same colour. Tasks without a category are shown as "Uncategorized" in grey.

### Relationships and Constraints

- Each task has one unique name.
- A task may belong to a category.
- Multiple tasks may share the same category.
- A task may have a due date.
- A task is unfinished when `done` is `NULL`.
- A task is completed when `done` contains a completion timestamp.
- An unfinished task is overdue when its due date is earlier than the current date and time.
- The database stores task information so it persists between application sessions.

The calendar, Today, Tomorrow, countdown, and overdue views use the stored task deadlines rather than requiring separate database entities.

---

## 3. Use Cases

### UC-1: Add a Task

**Actor:** Student  
**Goal:** Create and save a new task.  
**Preconditions:** The application is running and connected to the database.

**Main Flow:**
1. The student opens the task creation form.
2. The student enters a task name and optional details.
3. The student clicks Add.
4. The application validates the information.
5. The task is saved to MySQL.
6. The task appears in the task list.

**Alternative Flows:**
- The student leaves the due date blank, and the task is saved without a deadline.
- The student leaves the category blank, and the task is saved without a category.

**Exceptions:**
- The task name is empty or invalid.
- A task with the same name already exists.
- The database connection fails.

**Postconditions:** A valid new task is stored in the database and available in the application.

### UC-2: Edit a Task

**Actor:** Student  
**Goal:** Update the details of an existing task.  
**Preconditions:** The task exists in the database.

**Main Flow:**
1. The student selects a task to edit.
2. The application displays its current details.
3. The student changes the desired information.
4. The student saves the changes.
5. The application validates and updates the task in MySQL.
6. The updated task details appear in the application.

**Alternative Flow:** The student cancels editing, and the original task remains unchanged.

**Exceptions:**
- The task no longer exists.
- The new task name conflicts with an existing task.
- The database cannot save the changes.

**Postconditions:** Valid changes are saved, while unrelated tasks remain unchanged.

### UC-3: Complete a Task

**Actor:** Student  
**Goal:** Mark an existing task as finished.  
**Preconditions:** An unfinished task exists.

**Main Flow:**
1. The student locates the task.
2. The student clicks the completion control.
3. The application records the completion time.
4. The task is displayed as completed.
5. An encouraging message appears.

**Alternative Flow:** If the task is already completed, the application keeps its completed status without creating a duplicate completion.

**Exceptions:**
- The task no longer exists.
- The database cannot save the change.

**Postconditions:** The task's completion status is saved and remains available after restarting the application.

### UC-4: Delete a Task

**Actor:** Student  
**Goal:** Remove an unwanted task.  
**Preconditions:** The task exists.

**Main Flow:**
1. The student selects a task.
2. The student clicks Delete.
3. The application removes the selected task from MySQL.
4. The task disappears from the displayed list.

**Alternative Flow:** If the student cancels deletion before confirming the action, the task remains unchanged.

**Exceptions:**
- The task no longer exists.
- The database operation fails.

**Postconditions:** The selected task is deleted, while other tasks remain unchanged.

### UC-5: View and Filter Tasks

**Actor:** Student  
**Goal:** Find tasks based on deadlines or categories.  
**Preconditions:** The application is running.

**Main Flow:**
1. The student opens the task list.
2. The student selects a view or category filter.
3. The application retrieves the relevant tasks.
4. Matching tasks are displayed.

**Alternative Flows:**
- The student selects Today or Tomorrow to view tasks due on that date.
- The student selects a category to view only matching tasks.
- The student clears the filter to return to the full task list.
- If no tasks match, the application displays an empty result.

**Exceptions:**
- The database cannot be reached.
- An invalid filter value is supplied.

**Postconditions:** The student sees the requested tasks without modifying stored task data.

### UC-6: View Tasks on a Calendar

**Actor:** Student  
**Goal:** See upcoming deadlines on a calendar.  
**Preconditions:** The application is running.

**Main Flow:**
1. The student opens the calendar.
2. The application retrieves tasks with due dates.
3. Tasks are displayed on their corresponding calendar dates.
4. The student selects a date.
5. The application displays tasks due on that date.

**Alternative Flows:**
- The student navigates to the previous or next month.
- If no tasks are due on a selected date, the application displays an empty list.
- Tasks without due dates are omitted from date-specific calendar entries.

**Exceptions:**
- The database cannot be reached.
- The application receives an invalid calendar date.

**Postconditions:** The student can view tasks organized by date without changing their stored information.

### UC-7: Export Tasks to a Calendar

**Actor:** Student  
**Goal:** Download task deadlines for use in a personal calendar.  
**Preconditions:** The application is running and can retrieve stored tasks.

**Main Flow:**
1. The student selects the calendar export option.
2. The application retrieves tasks with due dates.
3. The application generates an iCalendar (`.ics`) file.
4. The student downloads the file.
5. The student can import the file into a compatible calendar application.

**Alternative Flow:** If no tasks have due dates, the application generates an empty valid calendar or informs the student that there are no events to export.

**Exceptions:**
- The database cannot be reached.
- The calendar file cannot be generated.

**Postconditions:** A calendar export is available without modifying the tasks stored in MySQL.

---

## 4. Quality Requirements

| ID | Category | Measurable Requirement |
|---|---|---|
| QR-1 | Performance | A list of 100 tasks must load in under 1 second under the team's defined testing conditions. |
| QR-2 | Dependability | Tasks saved successfully must remain available after closing and reopening the application. |
| QR-3 | Security | Database credentials must not be committed to the GitLab repository. |
| QR-4 | Security | Database queries involving user input must use parameterized SQL. |
| QR-5 | Usability | At least 6 out of 7 new users must successfully add five tasks, edit one task, complete one task, and delete one task within five minutes. |
| QR-6 | Reliability | Invalid inputs must produce an appropriate error message without crashing the application. |
| QR-7 | Compatibility | The application must run locally through Flask in a supported desktop web browser. |
| QR-8 | Data integrity | Deleting one task must not modify or delete any other task. |
| QR-9 | Privacy | Task data must not be publicly accessible without appropriate database access credentials. |
| QR-10 | Functional correctness | The six core functions (`add`, `update`, `delete`, `next`, `today`, and `tomorrow`) must work through the Flask webpage and pass the relevant automated tests. |
| QR-11 | Date accuracy | The Today and Tomorrow views must correctly identify dates across month and year boundaries. |
| QR-12 | Deadline visibility | Every task with a due date must display a countdown, and overdue tasks must be identifiable. |

---

## 5. Acceptance and Verification

Each user story will be verified through automated tests, integration tests, manual browser testing, or a combination of these methods.

### Functional Testing

The six core functions (`add`, `update`, `delete`, `next`, `today`, and `tomorrow`) must pass the relevant tests in `Project/tests/`.

Additional tests will cover task completion, categories, filtering, calendar display, countdowns, overdue tasks, and calendar export as these features are implemented.

### Integration Testing

Tests will verify that the Flask application correctly interacts with MySQL, including saving, retrieving, updating, and deleting tasks.

### Performance Testing

The team will measure the time required to load a list containing 100 tasks and verify that it is under one second under the defined test conditions.

### Usability Testing

Seven new users will be asked to add five tasks, edit one task, complete one task, and delete one task within five minutes. At least six must successfully complete the sequence.

### Review and Completion

A feature is considered complete when:
- Its acceptance criteria are satisfied.
- Relevant tests pass.
- The implementation has been reviewed and approved through a merge request.
- The changes are merged into the main branch.

---

## 6. Project Scope

### In Scope

- Creating, editing, deleting, and completing tasks
- Task deadlines and countdowns
- Today, Tomorrow, and upcoming-task views
- Task categories, colours, and filtering
- Monthly calendar display
- Overdue-task identification and sorting
- Encouraging completion messages
- One-way `.ics` calendar export
- Flask webpage and MySQL task storage

### Out of Scope

- A native Android application
- Email or Gmail notifications
- Two-way Google Calendar synchronization
- Shared multiuser task lists

The application is intended to help individual students organize their deadlines and track their work through a browser-based interface.
