# Review what participants receive

For any change to a response that a team, a guide or the public can get.

- [ ] The response of a post not yet reached has no real name, description or coordinates.
- [ ] No id, count, order, timestamp or error message gives away the route or another team's data.
- [ ] `staff_script`, `challenge_brief`, `expected_answer` and `access_code` are absent.
- [ ] A test asserts what the response does **not** contain.
- [ ] A team token cannot read another team's resource by changing an id.
- [ ] The event's display switches are applied in the API (`services/visibility_policy.py`).
- [ ] Draft posts are excluded.
- [ ] Live streams, push messages and exports follow the same rules as the endpoint.
- [ ] Logs contain no access codes, tokens or precise locations.
