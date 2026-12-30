# How a change gets made

The same path for people and agents. A person approves plans, merges and deploys.

| Stage | Who | Output | Gate |
|---|---|---|---|
| 1. Intake | Person | Issue: problem, acceptance criteria, out of scope | You can tell when it is done |
| 2. Plan (R2, R3) | Agent or person | `docs/plans/active/<date>-<topic>.md` | A person approves it |
| 3. Implement | One author, one worktree, one branch | Failing test, then the change | `make check` |
| 4. Verify | Same author | Command output; for UI, a screenshot or browser test | `make verify` |
| 5. Review | Someone else, or an agent with fresh context | Findings with file, line and failure | No open blocking finding |
| 6. Pull request | Person owns it | What, why, evidence, what was not verified | CI passes, a person approves |
| 7. Release | Person | Deploy and a check on the live app | Never an agent alone |
| 8. Learn | Both | A test, a lint rule or one line in `AGENTS.md` | The same mistake gets caught next time |

## Risk levels

Use the highest level that applies. When unsure, go one up.

| Level | Examples in Rally | Plan | Review |
|---|---|---|---|
| **R0** | Docs, comments, wording | No | Person |
| **R1** | Bug fix or small feature in one area | No | Reviewer agent + person |
| **R2** | New endpoint, additive migration, a change across API and web | Yes | Reviewer agent + person who knows the area |
| **R3** | Login, ABAC, what a team can see, scoring, a migration that rewrites or drops data, idempotency, `deploy/`, workflows | Yes, with a way back | Both reviewer agents + person who knows the area |

## Size

Aim for under 250 changed lines, without generated files. Refactoring goes in its own pull request.
If a change is larger, split it by layer or by behaviour, each part working on its own.

## Reviewing with an agent

The reviewer must not be the author's session: it should judge the change, not the reasoning
behind it. Start a subagent or a new session, in any tool, and tell it to follow
`.agents/skills/review-change/SKILL.md`. For R3, also use `.agents/skills/review-security/SKILL.md`.
Give it the issue, the diff and the verification output.

Check each finding before acting on it. A reviewer can be wrong; say why when you reject one.

## Working in parallel

`make worktree NAME=...` gives each change its own folder and branch. `make verify` uses its own
throwaway database, so several can run at once, except for the browser tests: they need ports 4173
and 4174 and fail if another preview server is using them. `make dev` uses fixed ports, so run it in one worktree at
a time.

## Keeping the instructions honest

- Add a line to `AGENTS.md` only for something an agent got wrong and could not have found in the
  code. If a tool can enforce it, write the check instead.
- Keep `AGENTS.md` under 100 lines. Remove a rule when nothing breaks without it.
- A pull request that changes behaviour also updates the document that describes it.

## Using any coding agent

| Part | Works with |
|---|---|
| `AGENTS.md`, `docs/`, `make` | Any agent, and people |
| `.agents/skills/` | Tools that read the open [Agent Skills](https://agentskills.io/specification.md) format from there. In others, tell the agent to follow the file |
| `.githooks/pre-push` | Anything that runs git, after `make setup`, in branches that contain the file. It stops accidents; only GitHub branch rules enforce it |
| `.claude/` | Claude Code only: a link to `.agents/skills` and its permission rules |
| `.gemini/settings.json` | Gemini CLI only: makes it read `AGENTS.md`. Trust the folder first, or it ignores the project skills |

Write new guidance in the shared places. Add a folder for one tool only for something that tool
cannot get any other way, and never put rules there that others need.

On Windows, turn on `git config core.symlinks true` before cloning, or `.claude/skills` becomes a
text file.
