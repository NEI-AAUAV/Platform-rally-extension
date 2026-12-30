# Add or change an endpoint

1. Write the failing test in `api-rally/app/tests/api/`, including who is refused. Use `pg_client`
   with `as_admin`, `as_staff`, `as_user` or `as_team`.
2. Schema in `app/schemas/`. Keep staff and participant responses in separate classes.
3. Rule in `app/services/<domain>_service.py`. Raise an error from `app/core/exceptions.py`; do not
   build HTTP errors in a service.
4. Route in `app/api/api_v1/<domain>.py`: authorisation, input and output only. A new module is
   registered in `app/api/api.py`.
5. Staff access goes through ABAC (`app/api/abac_deps.py`), not a role check written by hand.
6. An action that changes someone's result or access records an audit entry
   (`app/services/audit_service.py`).
7. `make check` regenerates `web-rally/openapi.json`. Read its diff: it is the public contract.
8. Add the response to `web-rally/tests/mocks/data.ts` if a browser test needs it.
9. If a team or the public can call it, follow `participant-data-review.md`.
