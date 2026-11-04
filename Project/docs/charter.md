# Project Charter — Team 12

## Project title
Flow State

## Description
A web-based to do app that allows students to see their deadlines organized and at a glance. It features categorized tags and allows the user to export the calendar to their personal calendar.

## Objectives and goals
1. A task list of 100 items loads within a second.
2. Usable: 6 out of 7 new users will be able to add 5 tasks from the list, edit one, complete one, and delete another within 5 minutes.
3. All six core functions (add, update, delete, next, today, tomorrow) work from the Flask web page and pass their tests in Project/tests/.
4. Every task with a deadline shows a countdown, and the today and tomorrow views list exactly the tasks due on those days.

## Scope
**In scope**
- An app that allows tasks to be organized in categories
- Encouraging messages when completing a task
- Adding, editing and deleting tasks & deadlines
- Marking tasks as completed
- Organizing tasks into categories/tags

**Out of scope**
- An android app that required a download. 
- Sending Gmail/email notifications
- Two-way sync with Google Calendar (we only export to it)
- Sharing task lists between multiple users


## Definition of done
The app is up and running with all branches merged to main, all tests passing, and all code reviewed and approved by fellow team members. The app successfully allows the user to add categorized tasks to a list displayed via a calendar view with options to add, delete, and update said tasks and export to an external calendar. 

## Team and roles

| Member | GitLab userid | Sprint 1 | Sprint 2 | Sprint 3 | Sprint 4 |
|---|---|---|---|---|---|
| Joshua | jmbyju | Developer | Scrum Master | Developer | Developer |
| Ananya | a83mishr1 | Scrum Master | Developer | Developer | Product Owner |
| Ali | aabzakh | Developer | Developer | Product Owner | Scrum Master |
| Noor | nalmubar1 | Developer | Product Owner | Scrum Master | Developer |
| Daniel | d527wang1 | Product Owner | Developer | Developer | Developer |

## Assumptions
- The free Aiven MySQL tier is enough for the team database and each member’s own test database.
- Every member can install Python, create a virtual environment and run Flask on their own laptop.
- Everyone has GitLab access and can push branches and open merge requests.
- We can meet at least once a week outside the lab slot (online is fine).
- Code from Labs 2-4 can be reused as the starting point for the six functions.


## Constraints
- Time: this is a 0.25-unit course, so each of us has roughly 1-2 hours a week for it alongside other courses.
- Tooling: we must use Flask, MySQL on Aiven, and GitLab issues, boards and merge requests.
- Rotation: each member must implement, test and review at least once across the six functions.
- Skills: most of us are new to Flask, so the web pages stay simple (plain HTML forms).
- Deadlines are fixed; we plan around them rather than counting on extensions, and are ready to use grace days if we miss a deadline. 

## Risks
| Risk | How likely | How bad | What we will do about it |
|---|---|---|---|
| A team member gets sick or is swamped by midterms | Medium | Medium | The rotation table lets someone else pick up the work; flag blockers on the board early |
| The Aiven free tier goes down, gets slow or hits its limits | Low | High | Keep `schema.sql` committed so the database can be rebuilt on another member’s Aiven service |
| Merge conflicts or a broken main branch | Medium | Medium | Small branches, `git pull origin main` before starting, merge only after review and passing tests |
| Extra features (email, confetti, calendar export) eat time needed for the core | High | Medium | Finish the six core functions first; extras only once they are merged and tested |
| A database password gets committed to GitLab | Low | High | Keep logins in `.env` (already in `.gitignore`) and check the diff before every commit |

## Sign-off

Ali Abzakh – Wed, Nov 4
Ananya Mishra – Wed, Nov 4
Joshua Byju – Wed, Nov 4
Daniel Wang – Wed, Nov 4
Noor Al Mubarak – Wed, Nov 4
