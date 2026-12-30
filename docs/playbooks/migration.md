# Change the database

**A green test suite does not prove a migration works.** Tests and fresh databases build tables
from the models (`create_all`), then jump to the latest revision. Only an existing database, which
means production, runs the migration. The API applies it when it starts.

1. Change the model in `app/models/`. A new model must be exported by
   `app/models/__init__.py`, or its table is never created.
2. Add `api-rally/alembic/versions/NNNN_topic.py` with the next number, and `down_revision` set to
   the previous one. Copy the shape of a recent file: use the helpers in
   `alembic/migration_utils.py`, which skip what already exists.
3. A new `NOT NULL` column needs a `server_default`, because old rows exist.
4. Write `downgrade()`.
5. Try it on a database that has data:
   1. On `main`, run `make dev-backend` and `make demo`.
   2. Switch to your branch and restart the API. Read its log.
   3. Check that the old rows are intact.
6. Model and migration go in the same commit.

Renaming, dropping or rewriting data is R3. Prefer two releases: add the new column and write to
both, then remove the old one later. Never run a migration by hand against production.
