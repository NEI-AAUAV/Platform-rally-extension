# Change scoring (R3)

Points decide who wins, and a team's score can change after it has finished an activity. A mistake
here is a public argument on the night of the event.

1. Read `api-rally/app/models/activities/ACTIVITY_SCORING.md`.
2. In the plan, write one worked example with numbers: three teams, before and after.
3. Turn that example into a failing test, plus ties, one team, a team with no members, and the
   minimum and maximum.
4. Keep formulas in `app/models/activities/`. Services orchestrate; they do not invent points.
5. A new setting is off by default, so existing editions keep their results.
6. Check every place that shows points: staff evaluation, team progress, scoreboard, badges, and
   the Excel and PDF exports.
7. Recomputing twice must give the same total.
8. Update `ACTIVITY_SCORING.md` in the same pull request.
9. Say in the pull request whether past editions change.
