from collections.abc import Generator
from pathlib import Path
from typing import Never

import psycopg
import pytest
import pytest_socket
from sqlalchemy import Engine
from sqlalchemy.pool import Pool


def forbid_database(*_args: object, **_kwargs: object) -> Never:
    pytest.fail("Database access is forbidden in unit tests. Move this test to tests/integration/.")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item: pytest.Item) -> Generator[None, bool, bool]:
    if not item.path.is_relative_to(Path(__file__).parent):
        return (yield)
    # Cover fixture setup and teardown, including session-scoped fixtures.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Engine, "raw_connection", forbid_database)
        patch.setattr(Pool, "connect", forbid_database)
        patch.setattr(psycopg, "connect", forbid_database)
        patch.setattr(psycopg.Connection, "connect", forbid_database)
        patch.setattr(psycopg.AsyncConnection, "connect", forbid_database)
        pytest_socket.disable_socket()
        try:
            return (yield)
        finally:
            pytest_socket.enable_socket()
