# FastAPI Template

Python 3.15. Work from the repository root. See [.agents/skills/workflow.md](.agents/skills/workflow.md) for the project workflow.

## Validation

- Review and trust project hooks via `/hooks`. After `apply_patch`, Ruff fixes and formats edited Python files. Python, `pyproject.toml` and `uv.lock` patches trigger `uv run poe verify_hook` at turn end with one retry.
- For shell edits or inactive hooks, run `uv run poe verify_hook` manually. It checks the code and runs affected tests without rewriting sources. Use `uv run poe verify` for repository-wide fixes.
- After editing `index-name.yml`, run `uv run poe verify_full` with Node.js and Docker. Testmon tracks Python dependencies and can miss rule changes.
- Before final validation, review the diff and new files. Remove unrelated changes you introduced, duplication, dead code and redundant tests.

## Design

- Reuse existing logic. Avoid speculative abstractions, forwarding wrappers, unnecessary flags and compatibility code. Remove obsolete code and dependencies. Never delete user data without explicit approval.
- Validate and type external input at boundaries using existing schemas. Trust internal invariants. Never silently swallow errors.
- Separate calculations from presentation and I/O. Keep constructors focused on initialization. Avoid blocking async functions and signal handlers.
- Update affected documentation. Edit `README.md` only on explicit request. Keep project plans and results in `docs/projects/<project>/`. Reserve comments and docstrings for non-obvious decisions and contracts.

## Architecture

Keep application code in `src/app/`. Read environment variables in `config.py`. Only `main` and `routes` may import FastAPI or Starlette.

- `routes/` handles HTTP. Give each route a stable, unique `operation_id`. Document success and error responses, including dependency errors. Prefer inferred schemas. Explicitly describe raw bodies and streams. Verify with `uv run pytest tests/checks/test_openapi.py`.
- `service/` orchestrates workflows and opens sessions. Use `sessions.begin()` for writes. Avoid manual commits and rollbacks.
- `validation/` checks payloads. `schemas/` defines data structures.
- `repository/` owns SQL and filesystem operations. Inject sessions, scope updates and deletes with a nonempty inline `.where(...)`, preserve atomic writes and make retries idempotent.
- `models/` holds ORM mappings and `models/base.py` manages connections. Use `Mapped[T]` with optional `mapped_column()`. Let Base derive table names.

Declare new layers in `pyproject.toml` and add package `__init__.py` files for Grimp. Keep the app independent of tests and Alembic. Resolve cycles by moving shared types into independent modules. Avoid `TYPE_CHECKING` and `# pyright: ignore`.

Register models in `alembic/env.py`. Run `uv run poe db_revision -m description`, review the migration, then run `db_upgrade`, `db_current` and `db_check` through Poe.

## Naming

- Use descriptive names, including in loops and lambdas. Single characters are reserved for `_` and generic type parameters. Preserve external API and serialized names.
- Use a business verb and subject for services except CLI `main`. Use `validate_` for payloads, `parse_` for decoding and `iter_` for iterator producers.
- Name public repository functions by operation and subject. Use `get_`, `list_`, `exists_`, `count_`, `insert_`, `update_` or `delete_`. State conditions explicitly, e.g. `insert_account_if_absent`.
- Use plurals for collections and `value_by_key` for lookups. Distinguish tuple keys (`price_by_server_id_and_item_id`) from nested indexes (`price_by_item_id_by_server_id`). Name payloads and records by purpose.
- Use `is_`, `has_`, `can_` or `should_` for predicates. Keep action verbs for options and actions returning success flags.
- Include units in durations. End foreign keys with `_id`, dates with `_date`, timestamps with `_at` and exceptions with `Error`.

## Tests

- Establish current behavior before editing. Verify the fix before adding regression tests. Cover distinct observable behavior. Avoid repeating constants, schemas, mocks or implementation details.
- Keep `tests/unit/` offline and database-free, PostgreSQL tests in `tests/integration/` and tooling checks in `tests/checks/`.
- Use `test_*.py`. Avoid sleeps and calls between tests. Put fixtures in `conftest.py` or `tests/fixtures/`. Keep shared helpers and JSON/JSONL data in `tests/fixtures/`, independent of test suites.
- Use a temporary PostgreSQL schema per integration module. Verify migration round trips leave no objects and can upgrade again. Count SQL outside concurrent requests. Expect one statement for health checks.
- Local tests reuse an in-memory PostgreSQL 18 container. Run `docker stop fastapi-template-tests-postgres-18` between runs to clear it. CI uses `TEST_POSTGRES_PORT`.

## Local setup

Run `uv sync --locked` and `uv run poe skills_sync`. Refresh the FastAPI skill after dependency upgrades. Copy `cicd/.env.example` to `cicd/.env` for local development only.

```sh
docker compose -f cicd/docker-compose.yml -f cicd/local.yml up -d --wait postgres
uv run poe db_upgrade
uv run poe dev
```

Check `GET /health` on port 8000. Stop PostgreSQL with `docker compose -f cicd/docker-compose.yml stop postgres`.

For the containerized API, stop the dev server and run `bash cicd/start.sh`. Replace the example password before initializing a deployment database. The optional Debian/Ubuntu installer `cicd/install.sh` requires root and grants the sudo user Docker group access.
