# 0001. One workflow for people and agents

Date: 2026-12-30. Status: pilot. Review after five real changes.

## Context

Most changes here are written with coding agents, by a team that changes every year. The repository
had good tests and CI but no agent instructions, and no single command that said whether a change
was good.

## Decision

- `AGENTS.md` is the source of instructions, because many tools read it. `CLAUDE.md` only imports it.
- The rules live in tools where possible. `make check` and `make verify` run most
  of what CI blocks on. Coverage floors and the fullstack browser suite stay in CI.
- Playbooks are plain Markdown, so any agent or person can follow them. Skills only start the flow.
- Nothing essential is tied to one tool. Skills and reviews live in `.agents/skills/`, an open
  format. `.claude/` holds a link to them and permission rules, for which we found no shared
  format. `.gemini/` only points Gemini CLI to `AGENTS.md`.
- One agent writes a change and a separate one reviews it. A second reviewer covers security for R3.
- A person approves R2 and R3 plans, merges and deploys.

## Alternatives

- **A shared plugin for all NEI repositories:** one place to update, but tied to one tool.
- **Agents that go from issue to merge:** rejected while `main` does not require passing checks.

## Consequences

- A reviewer is told to only read; the shared format cannot enforce it.
- Some files repeat across NEI repositories and can drift.
- Instruction files cost context on every run, and
  [a 2026 study](https://arxiv.org/abs/2602.11988) found they often do not improve results. The
  pilot has to show that these ones do; otherwise cut them.
