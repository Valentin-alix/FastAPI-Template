import os
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

import docker
import pytest
from alembic import command
from alembic.config import Config
from docker.errors import NotFound
from filelock import FileLock
from sqlalchemy import Engine, event
from sqlalchemy.exc import OperationalError
from sqlalchemy.schema import CreateSchema, DropSchema
from tenacity import Retrying, retry_if_exception_type, stop_after_delay, wait_fixed
from app.models.base import engine


def local_postgres_port() -> str:
    name = "fastapi-template-tests-postgres-18"
    with FileLock(Path(gettempdir()) / f"{name}.lock"), closing(docker.from_env()) as client:
        try:
            container = client.containers.get(name)
        except NotFound:
            container = client.containers.run(
                "postgres:18",
                name=name,
                detach=True,
                environment={"POSTGRES_PASSWORD": "postgres"},
                labels={"app.test": "postgres"},
                ports={"5432/tcp": ("127.0.0.1", 0)},
                tmpfs={"/var/lib/postgresql": "rw"},
            )
            container.reload()
        else:
            if container.labels.get("app.test") != "postgres":
                raise RuntimeError(f"Container {name} is not managed by the test suite")
            if container.status != "running":
                container.start()
                container.reload()
        bindings = container.ports["5432/tcp"]
        assert bindings, "PostgreSQL port is not published"
        return bindings[0]["HostPort"]


@pytest.fixture(scope="package")
def _postgres() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("PGHOSTADDR", raising=False)
        patch.delenv("PGSERVICE", raising=False)
        patch.setenv("PGHOST", "127.0.0.1")
        patch.setenv("PGPORT", os.getenv("TEST_POSTGRES_PORT") or local_postgres_port())
        patch.setenv("PGUSER", "postgres")
        patch.setenv("PGPASSWORD", "postgres")
        patch.setenv("PGDATABASE", "postgres")
        patch.setenv("PGCONNECT_TIMEOUT", "2")
        engine.dispose()
        connect = Retrying(
            retry=retry_if_exception_type(OperationalError),
            stop=stop_after_delay(30),
            wait=wait_fixed(0.1),
            reraise=True,
        )
        connect(engine.connect).close()
        yield


@pytest.fixture(scope="module")
def empty_schema(_postgres: None) -> Iterator[Engine]:
    schema = "test_" + uuid4().hex
    with engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    engine.dispose()
    try:
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("PGOPTIONS", "-c search_path=" + schema)
            with engine.connect() as connection:
                assert connection.exec_driver_sql("SELECT current_schema()").scalar_one() == schema
            yield engine
    finally:
        engine.dispose()
        with engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()


@pytest.fixture(scope="module")
def database(empty_schema: Engine) -> Engine:
    command.upgrade(Config("alembic/alembic.ini"), "head")
    return empty_schema


@pytest.fixture
def sql_statements(database: Engine) -> Iterator[list[str]]:
    statements: list[str] = []

    def record_statement(_connection: object, _cursor: object, statement: str, *_args: object) -> None:
        statements.append(statement)

    event.listen(database, "before_cursor_execute", record_statement)
    try:
        yield statements
    finally:
        event.remove(database, "before_cursor_execute", record_statement)
