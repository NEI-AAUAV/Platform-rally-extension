---
name: finish-change
description: Verify, review and summarise a finished change in this repository. Use when the code is written and before saying it is done or opening a pull request.
---

# Finish a change

1. Run `make verify`. Fix the cause of any failure. If something cannot run on this machine, say
   what and why; a skipped check did not pass.
2. For a visible change, open the app and look at it at phone size.
3. Read the whole diff against `main` yourself. Remove debug code and unrelated edits.
4. Get an independent review. Start a subagent, or ask the user to open a new session, and have it
   follow `.agents/skills/review-change/SKILL.md`. Give it the goal, the diff and the output of
   step 1, not your reasoning. For R3, do the same with `.agents/skills/review-security/SKILL.md`.
   Do not review your own change in this session and call it independent.
5. Check each finding in the code. Fix the real ones and run `make verify` again. Say why you
   reject the others.
6. Update the documents that describe what changed. For a planned change, move the plan to
   `docs/plans/done/`.
7. Write the summary with the headings of `.github/pull_request_template.md`, including what was not
   verified.

Push or open the pull request only if the user asked for it. Never merge.
