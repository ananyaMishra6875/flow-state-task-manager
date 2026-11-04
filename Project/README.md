# The SE 101 Term Project

Your team will devise, design, build, test and demonstrate a working piece of software,
using Scrum, in GitLab, over four sprints.

## What you can build

1. **A web To-Do application** — used in a browser and run locally, like the Lab 5 warm-up;
   public hosting is not required. Evolve the warm-up into something genuinely usable by someone
   who is not you.
2. **An Android To-Do application.** It can be built and tested entirely on the Android
   emulator; a phone helps for the demo but is not required. See the handbook, §2.6.
3. **Something you propose.** It must be comparable in scope, and it must be approved
   through your charter before you start. Ambitious proposals are welcome; the failure mode
   is over-reach, so be honest about scope.

Options 1 and 2 are not lesser choices. A well-built To-Do application beats an ambitious
half-finished anything.

## Scope, honestly

SE 101 is a **0.25-unit course**. Across the project you have roughly two hours per person
per week outside class, plus the Thursday lab. For a team of five over five weeks that is
on the order of fifty to sixty person-hours **in total**, including everything you write
down.

Scope accordingly. The single most common way this project fails is a team planning as if
they had a term-long capstone and then delivering nothing. **A small thing that works,
is tested, and is demonstrated beats a large thing that does not.** Your charter should
describe something you could finish in half the time available, because you will not have
half the time you think you do.

## Deliverables and marks

The project is worth **45% of the course**. The course outline assesses it as three
components. The marks below are given in **course percentage points**, not as percentages of
the project, so they add to 45 and you can check them directly against the outline.

| Course % | Component | Where |
|---|---|---|
| 5 | **Charter and backlogs** | docs/charter.md, GitLab issue boards |
| 10 | **Presentation and review sessions** — three rounds, marked per member | live, in the lab slot |
| 30 | **Software, tests and documentation** | src/, tests/, docs/, tagged `v1.0` |
| **45** | | |

Inside the 30, expect the weight to fall roughly like this: **source code and build 12**,
**tests and test report 10**, **documentation 4**, and **progress and git hygiene 4** —
commits, issues, boards, role rotation. That is guidance on where to spend your effort, not a
rubric. Tutors mark against these weights using written marking guidance, applied the same way
to every team.

Two things to notice. The charter and backlogs are worth 5 points, not because they do not
matter — they set up everything else — but because they are cheap to produce well and the
marks are in the software. And the review sessions are marked **per member**, so 10 of your
45 depend on your own answers about your own work, not on your team's.

Note what is **not** on this list, deliberately: there is no separate user manual (put setup
and usage in your README), no presentation deck (the live review is the presentation), and
no retrospective document (a short issue per sprint is enough; see Working rules). The time
that would have gone into those should go into working software.

### A note on the sprint review mark
It is recorded **per member, not per team**. Each of you is asked questions directly, and
answers for your own contribution. A team where one person can answer everything and four
cannot is a team with a problem, and the marks will say so.

## Working rules

**Work rotation (implement, test, review).** For each substantial piece of work, three different
members, all on one branch and one merge request:

- the **implementer** writes the code **and its unit tests** --- as you have since Lab 2;
- the **tester** adds **independent tests**, written from the user story's acceptance criteria
  rather than from the code: edge cases, error cases, and how it works with the rest of the system;
- the **reviewer** reads both, and approves before the merge.

**When a tester's test fails**, the tester pushes the failing test and says so in the merge request,
and the implementer fixes the code on the same branch. Never change or delete someone else's test
to make it pass without agreeing it in the merge request; if a test turns out to be wrong, its
author fixes it. Over the project, every member takes each of the three roles at least once. This
is checked against GitLab metadata: the tester is credited for test commits on a merge request
where they did not also write the code.

*(This differs from Lab 5, where the tester wrote all the tests. Writing code without its unit
tests is not a habit worth keeping.)*

**Scrum roles.** Each sprint, one member is **product owner** (orders the backlog, speaks for the
user, accepts or rejects finished work) and a different member is **Scrum master** (runs sprint
planning and the retrospective, chases whatever is blocking the team). Pass both roles on at the
start of each sprint, so that over the four sprints **every member holds one of them at least
once**. Nobody holds both in the same sprint. The product owner and Scrum master are still
developers: they implement, test and review like everyone else. Record each sprint's holders in
the charter's *Team and roles* table, and update it when the roles change.

Four sprints and two roles make eight slots, so a team of five or six has room for everyone. One
rotation that works, for members A to E:

| Sprint | Product owner | Scrum master |
|---|---|---|
| 1 | A | B |
| 2 | C | D |
| 3 | E | A |
| 4 | B | C |

Everyone holds a role at least once, and A, B and C hold one of each. A team of six covers
everyone in the first three sprints (A/B, C/D, E/F) and chooses freely for the fourth.

**Labels.** Every issue carries type::, priority::, severity::. Once sprints begin, the issues
the team takes into a sprint also carry sprint::N and an **estimate**, points::1, 2, 3, 5 or 8,
agreed by the team at sprint planning (lecture module 07). An issue bigger than 8 points is too
big: split it. Velocity in the retrospective is the sum of the points on issues finished in the
sprint. The board is expected to be *live* — reflecting what is actually happening, not
reconstructed the night before a review.

**Retrospectives.** At the end of each sprint, open an issue titled "Sprint N retrospective",
labelled sprint::N (it needs no other labels), and write five short lines in it: what went
well; what did not; the one thing you will change next sprint; velocity (points planned,
points done); and whether last sprint's change actually happened. Write it the day of the
review, not later, then close the issue. Three honest sentences beat a page of process
language.

**AI use is disclosed in each merge request**, exactly as in Lab 5: the description says who
did what, plus one line on generative-AI use from each member who worked on it --- what for, what
it produced, what you checked or changed --- or "none". The template is in Step 3 of the Lab 5
README, and handbook §5.7 says what a specific line contains. There is no separate AI log for the
project. At the sprint reviews you may be asked about your own lines.

**Definition of done.** Agree one, write it in the charter, and hold to it. "Merged with
tests passing and reviewed by someone who did not write it" is a reasonable starting point.

**Tag your release** when you are finished:

    git tag v1.0
    git push origin v1.0

## Sprint reviews

Three rounds. Ten minutes at the interim rounds, longer at the final one:

- **Demo working software.** Not slides, not a walkthrough of code. Something running.
- **Answer questions**, individually, about what you personally did.

For the final round, your recorded demo video is submitted in advance so that the live time
is spent on questions rather than on watching. Put it in docs/.

If a review arrives and there is nothing running, say so plainly at the start. It is a bad
outcome but a recoverable one, and it is much better than fifteen minutes of explaining why
the thing that does not work would have worked.

## Getting help

Ask in the Thursday lab slot, where the tutors are on the floor, or on Piazza. A team that is
stuck and says nothing until December is the one failure mode we cannot help with.

## Deadlines

All dates are in **Part 3 of the SE 101 Course Handbook** on Learn.
