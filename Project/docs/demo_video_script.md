# Demo Video Script — Flow State (Team 12)

Target length: **about 4 minutes** (limit: 3 to 5). Due with the final deliverables, **Wed 2 Dec, 5:00 PM**.
Show only the running app: no slides, no code. Each member narrates a part they built.

The user in the story is **Sam**, a first-year student with a deadline that has already slipped.

## Before recording

1. Merge Joshua's label fix (#43) and record from the updated `main`. Without it, High and Low
   priorities are white text on white, and Take 4 does not work.
2. Create the demo data. `demo_seed.sql` makes its own database, `flow_state_demo`, so it does not touch
   the team's tasks. **Run it on the day you record**, because it sets deadlines relative to that day:

   ```bash
   mysql -h localhost -u YOUR_USERNAME -p < Project/docs/demo_seed.sql
   ```

3. In your `.env`, point `SE101_DB_*` at that database (`SE101_DB_NAME=flow_state_demo`). Start the app
   as in the README and open http://127.0.0.1:5001. Change `.env` back afterwards.
4. Browser full screen, at least 1440 px wide, on a 1080p or 720p recording. Hide bookmarks, turn off
   notifications, and never show `.env` or the terminal.
5. Rehearse once with a timer, then run the seed file again so Take 1 starts clean. Pick a quiet room;
   no music.
6. Record all takes **in order, on the same day, on one machine**: each starts where the last one ended.
   Either the speaker drives, or one person drives while the others narrate.

## Script

### Take 1 — Who it is for (Daniel, 0:00–0:25)

| On screen | Say |
|---|---|
| Home page, top. Scroll slowly past Overdue, Next, Today, Tomorrow, All Tasks. | "This is Flow State, a to-do app that shows students their deadlines at a glance. Meet Sam, a first-year student with labs, assignments and clubs to keep track of. Sam opens Flow State to answer one question: what do I need to do next? The Today section I built lists what is due today: a physics lab report and a math problem set." |

### Take 2 — Add a task, and an error handled (Ali, 0:25–1:10)

| On screen | Say |
|---|---|
| Add form: name `English essay outline`; due **tomorrow, 5:00 PM**; category `School`; priority `Medium`. Click **Add task**. *Cut the typing.* | "Sam has just been given an English essay outline, due tomorrow at five. I built adding tasks, categories and the Tomorrow view. Sam enters a name, a due date, a category and a priority." |
| Message: "Task added." Scroll to **Tomorrow**. | "The task is saved, and it appears under Tomorrow. Its School label has the same colour as every other School task." |
| Add the **same name** again, with any due date. *Cut the typing.* Message: "Could not add task: a task with item 'English essay outline' already exists". | "Later, Sam forgets and adds it again. Task names must be unique, so the app says why it refused, and the original is unchanged." |

### Take 3 — Rescue an overdue task (Noor, 1:10–1:45)

| On screen | Say |
|---|---|
| **Overdue**: Chemistry quiz review, red countdown. | "One deadline has already slipped. The Overdue section, which I built, puts unfinished late tasks first, so Sam sees the chemistry review straight away." |
| **Edit** in that row. Due: **2026-12-04, 5:00 PM**. Click **Save changes**. *Cut the typing.* | "Sam gets an extension to Friday, opens Edit, and moves the due date. I also wrote the update function behind this form." |
| Message: "Task updated." Overdue: "No overdue tasks." | "The task is no longer late, so Overdue is now empty." |

### Take 4 — What to do next, with a tie (Joshua, 1:45–2:20)

| On screen | Say |
|---|---|
| **Next** and **Today**: Physics lab report (High) is Next. Point at the two 23:59 deadlines. | "I built Next, priorities and countdowns. Two tasks are due tonight at exactly 11:59, so the date alone cannot decide. Priority breaks the tie: physics is High and math is Medium, so physics comes first." |
| Hold still on a countdown for 2–3 seconds. | "Every unfinished task with a deadline has a live countdown, so Sam can see how much time is left." |

### Take 5 — Complete, filter, delete (Ananya, 2:20–3:00)

| On screen | Say |
|---|---|
| **Mark complete** on Physics lab report. Message: "Great job! You did it! Task completed." Scroll to **Next**: Math problem set. | "Sam finishes the lab report and marks it complete. Flow State records the time and gives some encouragement, and Next moves on to math. I built completing, filtering and deleting tasks." |
| **Filter by category**: School, **Apply filter**. Scroll. Then **Clear filter**. | "To focus on schoolwork, Sam filters by School, then clears the filter to see everything again." |
| **Delete** on Buy concert tickets. Show the dialog for 2 seconds, then **OK**. Message: "Task deleted." | "The concert is sold out, so Sam deletes that task. The app asks first, because deleting cannot be undone." |

### Take 6 — See the month (Daniel, then Joshua, 3:00–3:35)

| On screen | Say |
|---|---|
| **Calendar** in the navigation bar. December, today highlighted. | **Daniel:** "To plan the month, Sam opens the calendar view I built. Each task is on the day it is due, in its category colour, and the chemistry review is now on Friday." |
| **Previous month** (November), then **This month**. | "Sam can also look back at earlier months, which Noor added." |
| **Export Calendar**. Show the downloaded `flow-state-2026-12.ics`. *Do not open or import it unless the export fix is merged.* | **Joshua:** "I built Export, which downloads the month's deadlines as a calendar file. One bug is still open: the exported times are read as UTC, so in winter they land five hours early in Waterloo." |

**If the export fix (D-2) is merged before you record**, check the file in a real calendar first. Then
Joshua's line becomes: "I built Export, which downloads the month's deadlines as a calendar file that Sam
can add to a personal calendar."

### Take 7 — What is not done, and close (Noor, 3:35–4:05)

| On screen | Say |
|---|---|
| **Back to Task View**, home page at the top. Hold still. | "Some things are not done yet. The category filter does not apply to the Overdue section. Tasks cannot be renamed, and every task needs a due date, although our requirements say it is optional. Clicking a calendar day does nothing. Our test report lists the rest. What does work: in our usability test, six of seven new users added, edited, completed and deleted tasks in under five minutes. This is Flow State, by Team 12. Thank you." |

## If something goes wrong

- **Wrong task in Next, or tasks missing:** run `demo_seed.sql` again and restart from Take 1.
- **Recording past midnight:** run it again; "today" has changed.
- **Too long:** in Take 5, cut the filter; in Take 6, cut the November step. Keep Take 7.

## Before submitting

- [ ] 3 to 5 minutes; text readable on a laptop; every voice clear.
- [ ] No passwords, `.env`, terminal, code or slides on screen.
- [ ] Every sentence is still true of the version tagged `v1.0` (check Takes 6 and 7 after late fixes).
- [ ] Each speaker agrees with their "I built" lines and can answer questions on that code.
- [ ] `.mp4`, 720p or 1080p, small file, in `Project/docs/`, and pushed before 5:00 PM on 2 Dec.
- [ ] AI use for this script is in the merge request description (handbook §5.7).
