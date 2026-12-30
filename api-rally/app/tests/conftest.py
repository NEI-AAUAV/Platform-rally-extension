import os as _os
import tempfile as _tempfile

_os.environ.setdefault("TEAM_JWT_SECRET_KEY", "test-secret-key-for-testing-only")
_os.environ.setdefault("PACE_CACHE_TTL_SECONDS", "0")
from collections.abc import AsyncIterator
from unittest.mock import patch

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from redis.backoff import ExponentialWithJitterBackoff
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.api.deps import get_db

# Rally is an OIDC resource server: it validates authentik-issued tokens via
# JWKS discovery and no longer reads a local signing key, so there is nothing to
# mock at import time.
from app.core.config import settings as app_settings
from app.main import app

# Import every model so Base.metadata is complete before create_all in pg_session.
from app.models import (  # noqa: F401
    Activity,
    ActivityResult,
    BadgeDefinition,
    CheckPoint,
    DynamicAward,
    DynamicRule,
    EvaluationHistory,
    EventParticipation,
    RallyEvent,
    RallySettings,
    RallyStaffAssignment,
    Team,
    TeamBadge,
    User,
)
from app.models.base import Base

# The suite runs without Redis, and the client sleeps between its ten connection
# retries: 2 to 5 s for every score or login. Keep the retries, drop the sleep.
ExponentialWithJitterBackoff.compute = lambda *_: 0

# Test database setup — async SQLite (aiosqlite). A single shared file lets the
# get_db override and the db fixtures see each other's committed data.

# Keep the throwaway sqlite file out of the repo tree (was ./test.db). One file
# per xdist worker so parallel workers don't share a single sqlite file.
_SQLITE_PATH = f"{_tempfile.gettempdir()}/rally_test{_os.getenv('PYTEST_XDIST_WORKER', '')}.db"
SQLALCHEMY_DATABASE_URL = f"sqlite+aiosqlite:///{_SQLITE_PATH}"
engine = create_async_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = async_sessionmaker(engine, autoflush=False, expire_on_commit=False)

# Export Session for other test files
Session = TestingSessionLocal


async def sqlite_override_get_db():
    async with TestingSessionLocal() as db:
        yield db


app.dependency_overrides[get_db] = sqlite_override_get_db


# NOTE: the ORM models use PostgreSQL-only column types (ARRAY), so the schema
# cannot be created on SQLite. The suite therefore mocks the database/CRUD layer
# rather than exercising a real schema. The async engine below only provides a
# real AsyncSession object for the get_db override; no tables are created.


@pytest_asyncio.fixture
async def db():
    """An AsyncSession bound to the test database (no schema; for mock-based tests)."""
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def db_session():
    """Alias of the db fixture for tests that use this name."""
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
def client():
    """Synchronous TestClient — works against the async app."""
    return TestClient(app)


@pytest.fixture
def mock_auth():
    """Mock authentication for tests"""
    with (
        patch("app.api.api_v1.team_members.require_team_management_permission"),
        patch("app.api.api_v1.team_members.require_add_team_member_permission"),
        patch("app.api.api_v1.rally_settings.validate_settings_update_access"),
    ):
        yield


# NOTE: --require-pg is registered in the rootdir conftest (api-rally/conftest.py)
# so it is recognised regardless of which test path is passed to pytest.


def require_or_skip_pg(request, exc: Exception) -> None:
    """Skip a Postgres-backed test when the DB is unreachable — unless the run
    was invoked with --require-pg, in which case fail loudly instead of hiding
    half the suite behind silent skips. Shared by every real-schema fixture so
    the policy is enforced in exactly one place.
    """
    if request.config.getoption("--require-pg"):
        pytest.fail(
            f"Postgres required (--require-pg) but unavailable: {exc}",
            pytrace=False,
        )
    pytest.skip(f"Postgres not available for integration tests: {exc}")


_PG_SCHEMA = app_settings.SCHEMA_NAME


def _worker_suffix() -> str:
    """`_gw0`, `_gw1`, … under pytest-xdist; empty string for a serial run."""
    worker = _os.getenv("PYTEST_XDIST_WORKER", "")
    return f"_{worker}" if worker else ""


def _async_test_pg_url() -> str:
    """Test Postgres URI with the asyncpg driver, one database per xdist worker.

    The schema name is baked into the ORM at import time (`settings.SCHEMA_NAME`
    appears in every `__table_args__` and ForeignKey), so parallel workers cannot
    be separated by schema — they would all fight over `rally_tascas` and the
    per-test DROP/CREATE would blow up with a duplicate-key error on
    `pg_namespace`. Separating them by *database* keeps the schema name constant
    and gives each worker its own `..._test_gwN`.
    """
    base = str(app_settings.TEST_POSTGRES_URI).replace("postgresql://", "postgresql+asyncpg://", 1)
    return base + _worker_suffix()


_ensured_worker_dbs: set[str] = set()


async def _ensure_worker_db() -> None:
    """Create this xdist worker's `..._test_gwN` database if it does not exist.

    No-op for a serial run: `${POSTGRES_DB}_test` is created by CI / run-tests.sh.
    CREATE DATABASE cannot run inside a transaction, so this connects with
    AUTOCOMMIT to the always-present `${POSTGRES_DB}` and issues it there.
    """
    suffix = _worker_suffix()
    if not suffix or suffix in _ensured_worker_dbs:
        return

    db_name = f"{app_settings.POSTGRES_DB}_test{suffix}"
    admin_url = str(app_settings.POSTGRES_URI).replace("postgresql://", "postgresql+asyncpg://", 1)
    admin_engine = create_async_engine(admin_url, poolclass=NullPool, isolation_level="AUTOCOMMIT")
    try:
        async with admin_engine.connect() as conn:
            exists = await conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": db_name}
            )
            if exists.scalar() is None:
                # CREATE DATABASE takes no bind parameters; db_name is built from
                # our own settings plus the xdist worker id, never user input.
                await conn.exec_driver_sql(f'CREATE DATABASE "{db_name}"')
    finally:
        await admin_engine.dispose()

    _ensured_worker_dbs.add(suffix)


@pytest_asyncio.fixture
async def _pg_engine(request):
    """Engine bound to a freshly-created rally schema on the test Postgres.

    Shared by `pg_session` and `pg_client` so both talk to the same schema —
    `pg_session` opens one long-lived session for direct CRUD calls from the
    test body; `pg_client` opens a fresh session per HTTP request (TestClient
    drives its own event loop, so reusing one AsyncSession/asyncpg connection
    across both raises "attached to a different loop" / "another operation is
    in progress"). Skips when Postgres is unreachable so the mock-based suite
    still runs in isolation locally.
    """
    # NullPool: no pooled connections to carry between event loops. TestClient
    # drives the app on its own loop (via httpx/anyio), separate from the
    # pytest-asyncio loop this fixture and `pg_session` run on — a pooled
    # asyncpg connection reused across those loops raises "attached to a
    # different loop" / "another operation is in progress".
    try:
        await _ensure_worker_db()
    except (SQLAlchemyError, OSError) as exc:
        require_or_skip_pg(request, exc)

    # lock_timeout turns the one mistake this fixture pair invites — the test
    # body leaving an uncommitted write on `pg_session`, then driving a request
    # through `pg_client`, whose own session blocks on that row lock — into a
    # fast, named failure. Without it the request waits forever (nothing will
    # ever commit `pg_session`, and Postgres sees no deadlock cycle to break),
    # TestClient blocks the test thread, and the whole CI shard hangs.
    engine = create_async_engine(
        _async_test_pg_url(),
        poolclass=NullPool,
        connect_args={"server_settings": {"lock_timeout": "15000"}},
    )
    try:
        async with engine.begin() as conn:
            await conn.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{_PG_SCHEMA}" CASCADE')
            await conn.exec_driver_sql(f'CREATE SCHEMA "{_PG_SCHEMA}"')
            await conn.run_sync(Base.metadata.create_all)
    except (SQLAlchemyError, OSError) as exc:
        await engine.dispose()
        require_or_skip_pg(request, exc)

    try:
        yield engine
    finally:
        async with engine.begin() as conn:
            await conn.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{_PG_SCHEMA}" CASCADE')
        await engine.dispose()


@pytest_asyncio.fixture
async def pg_session(_pg_engine) -> AsyncIterator[AsyncSession]:
    """A single session against the shared test-Postgres schema.

    Real-schema fixture (exercises actual column types, constraints, SQL) —
    the counterpart to the SQLite-stub `db`/`db_session` fixtures above, which
    only provide a session object for mock-based tests. For use directly from
    the test body (seeding data, asserting post-request state) — not shared
    with `pg_client`, which opens its own sessions per request.
    """
    maker = async_sessionmaker(_pg_engine, expire_on_commit=False)
    async with maker() as session:
        yield session


@pytest.fixture
def pg_client(_pg_engine) -> TestClient:
    """TestClient whose get_db opens a fresh session per request on the same
    Postgres schema as `pg_session`.

    A request driven through TestClient runs on its own event loop, so it
    cannot share `pg_session`'s AsyncSession/asyncpg connection directly.
    Instead it gets a new session from the same engine per call — the same
    pattern `app/tests/integration/test_api_e2e_postgres.py::e2e_client` uses.
    Combine with `as_admin`/`as_user`/`as_team` to bypass OIDC for a role.
    """
    maker = async_sessionmaker(_pg_engine, expire_on_commit=False)

    async def override_get_db():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides[get_db] = (
            sqlite_override_get_db  # restore the module-level SQLite override
        )


async def make_event(pg_session, **overrides):
    from app.domain.event_configuration.reconciler import reconcile_event_config

    overrides.setdefault("name", "Test Event")
    overrides.setdefault("is_current", True)
    # event_profile keeps the model column's "custom" default when the caller
    # doesn't ask for a specific profile, same as raw model construction
    # always did. Whatever profile ends up in play, seed config-backed
    # capabilities (e.g. QR self check-in) from it via the same reconciler
    # crud_activity.rally_event.create() uses, so a fixture that does pass an
    # explicit profile gets the matching config instead of an empty dict.
    event_type = overrides.get("event_type", "rally_tascas")
    event_profile = overrides.get("event_profile", "custom")
    overrides["config"] = reconcile_event_config(
        event_type=event_type,
        profile=event_profile,
        config=overrides.get("config"),
    )
    event = RallyEvent(**overrides)
    pg_session.add(event)
    await pg_session.commit()
    await pg_session.refresh(event)
    return event


async def make_team(pg_session, name="TeamA", event_id=None):
    from app.crud.crud_team import team as crud_team
    from app.schemas.team import TeamCreate

    obj = await crud_team.create(pg_session, obj_in=TeamCreate(name=name), commit=True)
    if event_id is not None:
        obj.event_id = event_id
        pg_session.add(obj)
        await pg_session.commit()
        await pg_session.refresh(obj)
    return obj


async def set_rally_settings(pg_session, **overrides):
    from app.crud.crud_rally_settings import rally_settings
    from app.schemas.rally_settings import RallySettingsResponse, RallySettingsUpdate

    current = await rally_settings.get_or_create(pg_session)
    data = RallySettingsResponse.model_validate(current).model_dump(exclude={"id"})
    data.update(overrides)
    return await rally_settings.update(
        pg_session, id=current.id, obj_in=RallySettingsUpdate(**data), commit=True
    )


def _fake_detailed_user(**overrides):
    from app.schemas.user import DetailedUser

    base = {"id": 1, "name": "Test Admin", "disabled": False, "scopes": ["admin"]}
    base.update(overrides)
    return DetailedUser(**base)


def _fake_auth_data(**overrides):
    from app.api.auth import AuthData

    base = {"oidc_sub": "test-admin-sub", "name": "Test Admin", "scopes": ["admin"]}
    base.update(overrides)
    return AuthData(**base)


@pytest.fixture
def as_admin():
    """Override auth dependencies so requests act as an admin user.

    Bypasses OIDC/JWKS entirely (no token needed) — mirrors the `mock_auth`
    fixture's approach of patching auth checks rather than faking tokens.
    """
    from app.api import deps
    from app.api.auth import api_nei_auth, api_nei_auth_optional

    user = _fake_detailed_user(scopes=["admin"])
    auth_data = _fake_auth_data(scopes=["admin"])
    app.dependency_overrides[api_nei_auth] = lambda: auth_data
    app.dependency_overrides[api_nei_auth_optional] = lambda: auth_data
    app.dependency_overrides[deps.get_admin] = lambda: user
    app.dependency_overrides[deps.get_admin_or_staff] = lambda: user
    app.dependency_overrides[deps.get_guide] = lambda: user
    app.dependency_overrides[deps.get_participant] = lambda: user
    app.dependency_overrides[deps.get_current_user_optional] = lambda: user
    app.dependency_overrides[deps.get_current_user] = lambda: user
    try:
        yield user
    finally:
        for dep in (
            api_nei_auth,
            api_nei_auth_optional,
            deps.get_admin,
            deps.get_admin_or_staff,
            deps.get_guide,
            deps.get_participant,
            deps.get_current_user_optional,
            deps.get_current_user,
        ):
            app.dependency_overrides.pop(dep, None)


@pytest.fixture
def as_staff():
    """Override auth dependencies so requests act as rally staff.

    Mirrors `as_admin`'s shape but with the `rally-staff` scope instead of
    `admin` — the two most commonly needed identities for the ABAC-gated
    staff routes (`get_staff_with_checkpoint_access`, `get_admin_or_staff`).
    `staff_checkpoint_id` starts unset; set it on the returned user
    (`as_staff.staff_checkpoint_id = checkpoint.id`) the same way tests
    already mutate `as_admin`'s user object, since `get_staff_with_checkpoint_access`
    accepts a staff-scoped user with that field already populated without
    needing a real `RallyStaffAssignment` row.
    """
    from app.api import deps
    from app.api.auth import api_nei_auth, api_nei_auth_optional

    user = _fake_detailed_user(id=3, name="Test Staff", scopes=["rally-staff"])
    auth_data = _fake_auth_data(
        oidc_sub="test-staff-sub", name="Test Staff", scopes=["rally-staff"]
    )
    app.dependency_overrides[api_nei_auth] = lambda: auth_data
    app.dependency_overrides[api_nei_auth_optional] = lambda: auth_data
    app.dependency_overrides[deps.get_admin_or_staff] = lambda: user
    app.dependency_overrides[deps.get_guide] = lambda: user
    app.dependency_overrides[deps.get_participant] = lambda: user
    app.dependency_overrides[deps.get_current_user_optional] = lambda: user
    app.dependency_overrides[deps.get_current_user] = lambda: user
    try:
        yield user
    finally:
        for dep in (
            api_nei_auth,
            api_nei_auth_optional,
            deps.get_admin_or_staff,
            deps.get_guide,
            deps.get_participant,
            deps.get_current_user_optional,
            deps.get_current_user,
        ):
            app.dependency_overrides.pop(dep, None)


@pytest.fixture
def as_user():
    """Override auth dependencies so requests act as a plain participant."""
    from app.api import deps
    from app.api.auth import api_nei_auth

    user = _fake_detailed_user(id=2, name="Test User", scopes=[])
    auth_data = _fake_auth_data(oidc_sub="test-user-sub", name="Test User", scopes=[])
    app.dependency_overrides[api_nei_auth] = lambda: auth_data
    app.dependency_overrides[deps.get_participant] = lambda: user
    app.dependency_overrides[deps.get_current_user_optional] = lambda: user
    try:
        yield user
    finally:
        for dep in (api_nei_auth, deps.get_participant, deps.get_current_user_optional):
            app.dependency_overrides.pop(dep, None)


def as_team(team_id: int, team_name: str = "Test Team"):
    """Override the team-token dependencies so requests act as a given team.

    Not a fixture itself (needs the team id, only known after creating one) —
    call from within a test: `with as_team(team.id): ...` isn't needed since
    dependency_overrides is process-global; use it as a context manager.
    """
    from contextlib import contextmanager

    from app.api import deps
    from app.schemas.team_auth import TeamTokenData

    @contextmanager
    def _override():
        token = TeamTokenData(team_id=team_id, team_name=team_name)
        app.dependency_overrides[deps.get_current_team] = lambda: token
        app.dependency_overrides[deps.get_current_team_optional] = lambda: token
        try:
            yield token
        finally:
            app.dependency_overrides.pop(deps.get_current_team, None)
            app.dependency_overrides.pop(deps.get_current_team_optional, None)

    return _override()
