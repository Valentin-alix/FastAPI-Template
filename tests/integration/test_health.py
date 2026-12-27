from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.base import engine


def test_health(monkeypatch: pytest.MonkeyPatch, sql_statements: list[str]) -> None:
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert len(sql_statements) == 1
        engine.dispose()
        monkeypatch.setenv("PGDATABASE", "missing_" + uuid4().hex)
        assert client.get("/health").status_code == 503
