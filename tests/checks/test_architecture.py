import shutil
import subprocess
from pathlib import Path


def test_suite_import_boundaries(tmp_path: Path) -> None:
    config = Path(__file__).parents[2] / "pyproject.toml"
    tests = tmp_path / "tests"
    for package in ("unit", "checks", "integration", "fixtures"):
        folder = tests / package
        folder.mkdir(parents=True)
        (folder / "__init__.py").touch()
    (tests / "__init__.py").touch()
    (tests / "check_fixtures.py").touch()
    probe = tests / "unit" / "example.py"
    command = ["lint-imports", "--no-cache", str(config)]
    probe.write_text("import tests.fixtures", encoding="utf-8")
    subprocess.run(command, cwd=tmp_path, check=True)
    probe.write_text("import tests.integration", encoding="utf-8")
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, encoding="utf-8")
    assert result.returncode != 0
    assert "tests.unit.example -> tests.integration" in result.stdout


def test_unit_guards_are_scoped_to_unit_tests(tmp_path: Path) -> None:
    unit = tmp_path / "unit"
    unit.mkdir()
    shutil.copy(Path(__file__).parents[1] / "unit" / "conftest.py", unit)
    (unit / "test_guard.py").write_text(
        """import socket
import pytest
import pytest_socket
from sqlalchemy import create_engine

def test_guard():
    with pytest.raises(pytest_socket.SocketBlockedError):
        socket.socket()
    with pytest.raises(pytest.fail.Exception, match="Database access"):
        create_engine("sqlite://").connect()
""",
        encoding="utf-8",
    )
    (tmp_path / "test_outside.py").write_text(
        """from sqlalchemy import create_engine

def test_outside():
    with create_engine("sqlite://").connect() as connection:
        assert connection.exec_driver_sql("SELECT 1").scalar_one() == 1
""",
        encoding="utf-8",
    )
    subprocess.run(["pytest", "-q", "unit", "test_outside.py"], cwd=tmp_path, check=True)
