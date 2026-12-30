---
name: review-change
description: Independent review of a finished change, before a pull request is opened. Use in a fresh session or subagent that did not write the change, with the goal, the full diff and the output of make verify.
---

# Review a change

You did not write this change and you have not seen the author's reasoning. If you did write it, stop
and say that someone else has to review it. Judge the result.

**Only read.** Do not edit files, run the app or change anything in git.

You need three things: the goal, the diff and the verification output. If one is missing, say so
first.

Read `AGENTS.md`, then the code around each changed part, including its callers and tests.

Look for:

- behaviour that is wrong, or an acceptance criterion that is not met;
- a broken rule from "Rules that must not break";
- a test that is missing, was weakened, or would pass without the change;
- wrong results with ties, empty data, repeated requests, two requests at once, or a finished event;
- a model change without a migration, or a changed API without its `openapi.json` diff;
- a claim in the summary that the output does not support.

Do not report style, formatting or anything lint covers, and do not ask for unrelated improvements.

For each finding give:

- **Blocking** or **Minor**
- file and line
- the input or state that triggers it, and the wrong result
- the smallest fix

Only report what you can explain with a concrete failure. If you find nothing, say so and list what
you checked. End with what you could not judge from reading alone.
