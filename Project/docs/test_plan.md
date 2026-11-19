# Test Plan — Team 12
## Flow State — SE101, Fall 2026

### Title, Authors, Date
- **Project:** Flow State
- **Team:** 12
- **Course:** SE101 — Fall 2026
- **Authors:** Team 12
- **Date:** November 2026
- **Version:** 1.0

## Introduction
Flow State is a browser-based task management application designed to help students organize their schoolwork, manage deadlines, and track their progress. The application uses Flask for its web interface and MySQL for storing task information.

This test plan outlines the testing strategy for the Flow State application. Its purpose is to verify that the application meets the functional and non-functional requirements described in `requirements.md`.

Testing will take place throughout Sprints 1–4 and will involve automated unit tests, integration tests, manual browser testing, performance testing, and usability testing.

The main objectives are to:
- Verify that all implemented features work according to their acceptance criteria.
- Ensure task information is saved and retrieved correctly from MySQL.
- Identify defects before the final release.
- Confirm that existing functionality continues working after new features are introduced.
- Verify that the application meets its performance, security, reliability, and usability requirements.
- Ensure the application is ready for its v1.0 release.

## Scope: What Is Covered
Testing will be conducted at three main levels: unit, integration, and system testing.

### 1. Unit Testing
Unit testing will verify individual functions and components independently, without relying on the complete application.

The following functionality will be tested:

**Task management**
- Creating tasks with valid and invalid names.
- Editing existing task information.
- Deleting selected tasks.
- Preventing duplicate task names.
- Marking tasks as completed.
- Recording task completion timestamps.
- Displaying encouraging messages after task completion.

**Date and deadline functionality**
- Identifying the next upcoming task.
- Filtering tasks due today or tomorrow.
- Handling month and year boundaries.
- Calculating task countdowns.
- Identifying overdue tasks.
- Sorting tasks by due date.
- Handling tasks without due dates.

**Categories and priorities**
- Assigning categories to tasks.
- Updating existing categories.
- Retrieving category information.
- Assigning consistent colours to categories.
- Filtering tasks by category.
- Assigning priority levels when adding or editing tasks.
- Displaying High, Medium, and Low priority levels using distinct colours.
- Displaying tasks without a priority without assigning them a colour.

**Calendar functionality**
- Generating monthly calendar data.
- Displaying tasks on their corresponding dates.
- Navigating between months.
- Associating category colours with calendar entries.
- Selecting dates and displaying tasks due on those dates.

**Calendar export**
- Generating valid iCalendar (`.ics`) data.
- Including task names and deadlines.
- Excluding tasks without due dates.
- Ensuring exporting does not modify stored tasks.

Existing automated tests in `Project/tests/` will also be maintained and updated.

### 2. Integration Testing
Integration testing will verify that individual components communicate and function correctly together.

The following interactions will be tested:
- Flask communicating with the MySQL database.
- Creating tasks through the webpage and saving them to MySQL.
- Retrieving saved tasks and displaying them on the webpage.
- Editing and deleting tasks through the interface.
- Saving task completion status and timestamps.
- Retrieving category information and displaying consistent colours.
- Applying category filters to retrieved tasks.
- Saving and retrieving task priority information.
- Displaying priority levels consistently across task views.
- Displaying database tasks correctly in the calendar.
- Updating calendar information when tasks are edited.
- Generating `.ics` files using tasks retrieved from MySQL.
- Ensuring task information persists after restarting the application.
- Ensuring changes to one task do not affect unrelated tasks.

Database integration tests will verify that operations affect only the intended records.

### 3. System Testing
System testing will evaluate the complete application through the Flask webpage using a supported desktop web browser.

The following user workflows will be tested:
- Adding, editing, and deleting tasks.
- Completing tasks and receiving encouraging messages.
- Viewing upcoming tasks.
- Viewing today's and tomorrow's tasks.
- Viewing task countdowns.
- Assigning categories and filtering tasks.
- Assigning priority levels and viewing their colours.
- Viewing tasks in the monthly calendar.
- Navigating between calendar months.
- Viewing overdue tasks and sorting tasks by deadline.
- Exporting tasks to a personal calendar.
- Confirming that tasks remain available after restarting the application.

System testing will also include manual testing of the interface, error messages, and visual elements.

### 4. Non-Functional Testing
The following quality requirements will also be tested:

| Requirement | Testing Method | Expected Result |
| :--- | :--- | :--- |
| Performance (QR-1) | Load 100 tasks and measure loading time. | Tasks load in under 1 second. |
| Dependability (QR-2) | Restart application after saving tasks. | Saved tasks remain available. |
| Security (QR-3) | Inspect GitLab repository. | Database credentials are not committed. |
| Security (QR-4) | Inspect queries involving user input. | Parameterized SQL queries are used. |
| Usability (QR-5) | Test with seven new users. | At least six complete the required activities within five minutes. |
| Reliability (QR-6) | Submit invalid inputs. | Appropriate errors appear without crashing. |
| Compatibility (QR-7) | Run Flask in a supported desktop browser. | Application operates correctly. |
| Data integrity (QR-8) | Delete or edit individual tasks. | Other tasks remain unchanged. |
| Privacy (QR-9) | Verify database access controls. | Task data is protected by appropriate database credentials. |
| Functional correctness (QR-10) | Run automated tests for core functions. | Add, update, delete, next, today, and tomorrow pass. |
| Date accuracy (QR-11) | Test month and year boundaries. | Today and Tomorrow views identify correct dates. |
| Deadline visibility (QR-12) | Inspect tasks with and without deadlines. | Dated tasks display countdowns and overdue tasks are identifiable. |

### 5. Regression Testing
Regression testing will be performed after new features and bug fixes are merged.

The team will rerun existing automated tests to ensure that changes do not break previously implemented functionality. Particular attention will be given to the six core functions:
- Add
- Update
- Delete
- Next
- Today
- Tomorrow

Additional regression tests will cover categories, priority levels, filtering, countdowns, calendar functionality, task completion, and calendar export.

A final smoke and regression test suite will be executed during Sprint 4.

## Scope: What Is NOT Covered, and Why
The following areas are intentionally excluded from testing because they are outside the project's scope, involve external systems, or require resources beyond the team's available time.

### 1. Native Mobile Applications
Testing native Android or iOS applications is excluded because Flow State is designed as a browser-based application. The team will only verify compatibility with supported desktop web browsers.

### 2. Email and Gmail Notifications
Testing email notifications, automated reminders, and Gmail integration is excluded because these features are explicitly outside the project scope.

### 3. Two-Way Calendar Synchronization
Testing two-way synchronization with Google Calendar or other external calendar services is excluded. The application only supports one-way `.ics` file export. Testing will verify that exported files are valid and can be imported into compatible calendar applications, but ongoing synchronization will not be tested.

### 4. Multiuser Functionality
Testing shared task lists, multiple user accounts, permissions, and simultaneous editing is excluded because the application is intended for individual students rather than collaborative multiuser task management.

### 5. Production Deployment and Large-Scale Load Testing
Testing deployment on public production servers and supporting large numbers of simultaneous users is excluded. The performance requirement only specifies that 100 tasks must load in under one second under the team's defined local testing conditions.

### 6. Extensive Browser and Operating System Compatibility
Testing every browser, operating system, and device combination is excluded because of time and resource limitations. Testing will focus on supported desktop browsers and the local Flask environment.

### 7. Database Infrastructure Failure Recovery
Extensive testing of MySQL server crashes, hardware failures, backup restoration, and disaster recovery is excluded. The team will perform basic database connection failure and error-handling tests, but full infrastructure recovery is outside the project's scope.

### 8. Independent Security Audits
Formal penetration testing, third-party security audits, and advanced vulnerability assessments are excluded because the project does not require a production-level security certification. The team will still verify the security requirements specified in `requirements.md`, including credential protection, parameterized SQL queries, and database access controls.

These exclusions are deliberate decisions based on the project's requirements, available time, and development resources. They do not affect the testing of the features explicitly included in the project scope.

## Pass and Fail Criteria
A test case passes when its actual result matches the expected result.
A test case fails when the application does not behave according to its documented acceptance criteria.
A test case is marked as blocked when another unresolved issue prevents it from being executed.

### 1. Functional Pass Criteria
The application must satisfy the following conditions:
- All implemented features meet their acceptance criteria.
- Tasks can be created, edited, deleted, and completed successfully.
- Task information persists after restarting the application.
- Today, Tomorrow, and upcoming-task views display correct results.
- Categories, colours, and filtering work correctly.
- Priority levels are saved and displayed correctly.
- Tasks without priorities remain visible without priority colours.
- Calendar entries appear on the correct dates.
- Calendar navigation works across month and year boundaries.
- Countdown and overdue information are accurate.
- Calendar export generates valid `.ics` files.
- The six core functions pass their existing automated tests.

### 2. Coverage Threshold
Before the v1.0 release:
- 100% of critical and high-priority functional test cases must pass.
- At least 90% of all applicable planned test cases must pass.
- All six core automated functions must pass.
- All required Sprint 1–4 features must have their relevant tests executed.
- All known failed or blocked tests must be documented and reviewed.

The 90% threshold is an overall test execution target, not permission to release a feature that fails its acceptance criteria. Any outstanding failure affecting a required feature must be resolved or explicitly assessed before release.

### 3. Defect Severity
Defects will be classified using four severity levels.

| Severity | Description | Release Criteria |
| :--- | :--- | :--- |
| Critical | Application crashes, data loss, database corruption, or major functionality becomes unusable. | Zero unresolved critical defects. |
| High | Important functionality does not work or produces incorrect results. | Zero unresolved high-severity defects. |
| Medium | A feature has limited problems, but the application remains usable. | May be accepted if documented and approved by the team. |
| Low | Minor visual problems, formatting issues, or small usability inconveniences. | May remain if documented and accepted by the team. |

### 4. Performance Pass Criteria
- A list containing 100 tasks must load in under one second.
- Performance measurements must be recorded under documented testing conditions.
- Repeated tests should demonstrate that the requirement is consistently satisfied.

### 5. Usability Pass Criteria
Seven new users will participate in usability testing. Each participant must:
1. Add five tasks.
2. Edit one task.
3. Complete one task.
4. Delete one task.

At least six out of seven participants must complete all activities within five minutes.

### 6. Overall Release Decision
The application will pass final acceptance when:
- All critical and high-severity defects have been resolved.
- Functional acceptance criteria are satisfied.
- The six core automated functions pass.
- The performance requirement is met.
- The usability requirement is met.
- Required regression tests pass.
- Remaining medium- and low-severity defects are flagged and addressed dependent on severity