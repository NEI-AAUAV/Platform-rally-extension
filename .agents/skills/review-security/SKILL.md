---
name: review-security
description: Security review for R3 changes - login, ABAC, what teams can see, uploads, tokens, deploy files and workflows. Use in a fresh session or subagent that did not write the change, with the goal and the full diff.
---

# Review a change for security

You review one change for ways to abuse it. You did not write it.

**Only read.** Do not edit files, run the app or change anything in git.

Assume a participant who is a computer science student, has a valid team token, reads network
responses and wants to win.

Read `AGENTS.md` and `docs/playbooks/participant-data-review.md`, then follow each input in the diff
to where it is used.

Check:

- **Access:** can a team, guide, staff member or manager reach data or actions outside their scope,
  including by changing an id? Is the check on the server?
- **Leaks:** do responses, errors, streams, push messages, exports or logs reveal the route, staff
  notes, access codes or another team's data?
- **Tokens:** team JWT, OIDC, check-in HMAC: signature, expiry, audience, comparison time.
- **Replay and races:** can repeating or overlapping a request gain points or skip a payment?
- **Input:** uploads, URLs fetched by the server, spreadsheet formulas in exports, raw SQL.
- **Delivery:** workflow permissions, unpinned actions, untrusted text in shell steps, secrets, and
  anything that lets pull request code run on the self-hosted runner.

For each finding give severity, file and line, the exact steps of the attack, what the attacker
gains, and the smallest fix. Leave out risks you cannot tie to this diff. If you find nothing, list
the paths you followed.
