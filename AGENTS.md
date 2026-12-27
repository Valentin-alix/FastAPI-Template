# FastAPI Template

Python 3.15. Keep FastAPI code in `src/app/` and tests in `tests/`.

## Validation

Run commands from the repository root:

- `uv run poe verify` applies Ruff fixes and formatting, checks naming, complexity, imports and types, then runs affected tests with pytest-testmon.
- `uv run poe check_naming` uses ast-grep to flag single-letter bindings, Pyright suppressions and incorrectly named direct indexes such as `{user.id: user for user in users}` assigned to variables or `self` attributes.
- `uv run poe verify_full` runs all checks and the full test suite on four pytest workers. It includes Vulture and jscpd. Install Node.js and start Docker. Run this after editing `index-name.yml` because testmon tracks Python dependencies. CI runs it on Ubuntu with PostgreSQL 18.
- `uv run poe coverage` measures line and branch coverage on demand.
- Ruff targets 110 characters per line and enforces a maximum cyclomatic complexity of 15, 15 branches and 60 statements per function.

## Simplicity

- Choose the simplest implementation that meets current requirements. Avoid speculative abstractions, configuration flags and single-use wrappers that merely forward calls.
- Reuse existing logic before adding functions or classes.
- Remove imports, parameters, dependencies and compatibility layers made obsolete by your changes. Add backward compatibility only when explicitly required. Remove obsolete formats and migration code. Never delete user data without explicit approval.
- Trust established internal invariants. Avoid redundant checks and exception handlers for impossible cases. Never silently swallow errors.

## Architecture

- Keep OpenAPI accurate for every route. Set a unique, stable `operation_id` and document success and error statuses, including dependency errors. Use FastAPI's inferred schemas where possible. For raw requests and streamed responses, specify the media type, schema and body requirements with `openapi_extra`, `response_class` and `responses` as needed. Check the generated contract with `uv run pytest tests/checks/test_openapi.py`.

- Keep HTTP handling in `routes/`, workflow orchestration in `service/`, payload checks in `validation/`, data structures in `schemas/` and filesystem operations in `repository/`. Preserve atomic writes and idempotent retries. Keep ORM mappings in models/ and connection management in models/base.py.

- Keep application modules independent of tests and Alembic. Avoid cycles between sibling modules.
- Separate calculations from presentation and I/O.
- Declare new layers in `pyproject.toml`. Only `main` and `routes` may import FastAPI or Starlette. Check new packages have an `__init__.py` so Grimp discovers them. Run the Poe task from the repository root with `uv run poe check_imports`.

- Keep responsibilities in the appropriate modules and layers. Keep constructors focused on initialization.
- Avoid blocking operations in async functions and signal handlers.

- Open sessions in services and use `sessions.begin()` for writes. Inject sessions into repositories, keep SQL there and scope SQLAlchemy updates and deletes with a nonempty inline `.where(...)`. Avoid manual commits and rollbacks.
- Read application environment variables in `config.py`. Define ORM fields with `Mapped[T]` and optional `mapped_column()`. Let Base derive table names. End foreign keys with `_id`, dates with `_date`, timestamps with `_at` and exception names with `Error`.

- Register new models in `alembic/env.py`. Run `uv run poe db_revision -m description`, review the migration, then run `db_upgrade`, `db_current` and `db_check` through Poe.

## Naming and typing

- Name service functions with a business verb and subject, except CLI entry point `main`. Use `validate_` for payload validation, `parse_` for decoding and `iter_` for iterator producers. Use `is_`, `has_`, `can_` or `should_` for boolean checks. Actions returning a success flag keep their business verb.
- Name public repository functions after the database operation and its subject. Use `get_` for one item, `list_` for multiple items, `exists_` for presence, `count_` for totals, and `insert_`, `update_` or `delete_` for writes. Make conditions explicit, e.g. `insert_account_if_absent`. `uv run poe check_naming` enforces these prefixes.

- Name lookup dictionaries `value_by_key`, e.g. `user_by_account_id` or `users_by_server_id` for groups. Use `price_by_server_id_and_item_id` for tuple keys and `price_by_item_id_by_server_id[server_id][item_id]` for nested indexes. Name records, payloads, headers, metadata and keyword arguments by purpose.
- Use plural nouns for collections, including irregular plurals such as `children`.
- Phrase boolean states as predicates such as `is_connected`, `has_items` or `can_move`. Use action names such as `skip_cache` for options.
- Include units in numeric durations, e.g. `timeout_seconds`, `delay_ms` or `duration_turns`. Preserve external API and serialized field names.

- Use descriptive names for variables and parameters. Single-character names are forbidden even in loops, comprehensions, generator expressions, and lambdas. The exceptions are `_` and generic type parameters, including `TypeVar`, `ParamSpec`, `TypeVarTuple`, `Generic[T]`, and declarations such as `class Box[T]` or `def first[T](...)`.
- Don't use `TYPE_CHECKING`. Resolve circular imports at the source by restructuring dependencies or moving shared types into an independent module.
- Validate and type external input at boundaries; reuse existing schema models. Avoid speculative fallbacks and `# pyright: ignore`.

## Documentation

- Update documentation when a change makes it inaccurate. Only edit `README.md` when the user explicitly requests it.
- Keep project-specific goals, plans and experiment results under `docs/projects/<project>/`.
- Use concise comments when they explain a non-obvious decision or constraint. Avoid restating the code.
- Use docstrings only for non-obvious contracts or constraints. Keep documentation concise and remove information made obsolete by your changes.

## Tests

- Keep unit tests in `tests/unit/` without database or network access, PostgreSQL tests in `tests/integration/` and tooling checks in `tests/checks/`.
- Local integration tests automatically start or reuse `fastapi-template-tests-postgres-18` across workers and pytest runs. Its data lives in memory. Run `docker stop fastapi-template-tests-postgres-18` between runs to free memory and clear it. CI sets `TEST_POSTGRES_PORT` to reuse its PostgreSQL service on localhost.
- Use a temporary PostgreSQL schema per integration module. Verify migration round trips leave no schema objects behind and can upgrade again.
- Count SQL statements outside concurrent requests. Expect one SQL statement for the health check.
- Keep test suites independent. Share helpers through `tests/fixtures/`, which must not import any test suite.

- Name test modules `test_*.py`. Define fixtures in `tests/fixtures/` or `conftest.py`. Avoid sleeps and calls between tests. Keep JSON and JSONL test data under `tests/fixtures/`. Run `uv run poe check_fixtures` to verify placement.

- Reproduce the issue or establish current behavior before making a change. Verify the change before adding or updating regression tests.
- Each test must protect a distinct observable behavior or meaningful regression. Avoid tests that merely repeat schema definitions, constants, tuning values, mock returns, implementation details or existing coverage.
- Remove redundant or obsolete tests within the scope of your changes.

## Before finishing

- Review your diff, including new files, for unnecessary complexity, duplication, dead code, redundant tests and unrelated changes.
- Simplify your changes before final validation. Keep cleanup scoped to the task.

## Local setup

Run `uv sync --locked` and `uv run poe skills_sync` from the root. Copy `cicd/.env.example` to `cicd/.env` for local development only. Start PostgreSQL with `docker compose -f cicd/docker-compose.yml -f cicd/local.yml up -d --wait postgres`, then run `uv run poe db_upgrade` and `uv run poe dev`. Check `GET /health` on port 8000. Stop the local database with `docker compose -f cicd/docker-compose.yml stop postgres`.

See `.agents/skills/workflow.md` for the project workflow. Refresh the FastAPI skill after dependency upgrades.

For the containerized API, stop the development server and run `bash cicd/start.sh`. Compose runs migrations before starting the API. Replace the example password before initializing a deployment database. The optional Debian/Ubuntu installer `cicd/install.sh` requires root and grants the invoking sudo user Docker group access.
