---
name: start-change
description: Start a code change in this repository. Use when asked to implement a feature, fix a bug or work on an issue, before editing code.
---

# Start a change

1. State the goal and the acceptance criteria in a few lines. If you cannot tell when it is done,
   ask one question.
2. Choose the risk level from `docs/workflow.md` and say it.
3. Check `git status` and the branch. If there is unrelated work, or you are on `main`, use
   `make worktree NAME=<type>/<topic>` and work there. Never stash or discard someone's changes.
4. Read the playbook that matches, from the table in `docs/README.md`.
5. For R2 and R3, write the plan with the template in `docs/plans/README.md`. **Stop and ask for
   approval.** Do not write product code before it.
6. Write the failing test, watch it fail for the right reason, then make the change.
7. Run `make check` before each commit.

When the change is finished, use the `finish-change` skill.
