import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("layer", "source", "rule"),
    [
        ("repository", "session.execute(delete(User))", "scoped-write"),
        ("repository", "sa.update(User).values(active=False).where()", "scoped-write"),
        ("repository", "update(User).where(User.id == key).values(active=False)", None),
        ("repository", "session.commit()", "transaction-boundary"),
        ("repository", "with sessions.begin(): pass", "injected-session"),
        ("service", "session.execute(statement)", "repository-sql"),
        ("service", "engine = create_engine(url)", "engine-location"),
        ("service", "class User(Base): pass", "model-location"),
        ("service", "@router.get('/')\ndef get_user(): pass", "route-location"),
        ("service", "token = os.getenv('TOKEN')", "environment-location"),
        ("unit", "time.sleep(1)", "no-test-sleep"),
        ("unit", "test_other()", "independent-tests"),
        ("unit", "@pytest.fixture\ndef user(): pass", "fixture-location"),
        ("fixtures", "@pytest.fixture\ndef user(): pass", None),
        ("models", "class UserModel(Base): pass", "model-name"),
        ("models", "created: Mapped[datetime]", "mapped-field-name"),
        ("models", "start: Mapped[date]", "mapped-field-name"),
        ("models", "owner: Mapped[int] = mapped_column(ForeignKey('user.id'))", "mapped-field-name"),
        ("models", "class User(Base): id = sa.Column(Integer)", "mapped-field"),
        ("models", "class User(Base): id = mapped_column()", "mapped-annotation"),
        ("models", "class User(Base): id: int = mapped_column()", "mapped-annotation"),
        ("models", "class User(Base): id: Mapped[int] = mapped_column()", None),
        (
            "models",
            "class User(Base): id: Mapped[UUID] = mapped_column(primary_key=True)",
            "integer-primary-key",
        ),
        (
            "models",
            "class Account(Base): id: Mapped[int] = mapped_column(primary_key=True)",
            None,
        ),
        ("models", 'role = SQLEnum("user", "admin")', "orm-enum"),
        ("models", 'role = sa.Enum(Role, name="user_role")', None),
        ("migrations", 'role = sa.Enum("user", "admin")', None),
        ("models", "class User(Base): __tablename__ = 'users'", "table-name"),
        ("migrations", "id = sa.Column(Integer)", None),
        ("repository", "def save(): pass", "repository-operation"),
        ("service", "def save(): pass", "service-action"),
        ("service", "def main(): pass", None),
        ("service", "def create_account() -> bool: return True", None),
        ("service", "def check_database() -> bool: return True", "boolean-check"),
        ("validation", "def read_trace(): pass", "validation-operation"),
        ("validation", "def parse_entries() -> Iterator[int]: yield 1", "iterator-name"),
        ("validation", "def iter_entries() -> Iterator[int]: yield 1", None),
        ("validation", "def should_retry() -> bool: return True", None),
        ("service", "lookup = {user.id: user for user in users}", "index-name"),
        ("service", "self.user_by_id = {user.id: user for user in users}", None),
        ("service", "values = [x for x in items]", "short-variable"),
        ("schemas", "def first[T](values: list[T]) -> T: return values[0]", None),
        ("service", "value = unknown  # pyright: ignore", "pyright-ignore"),
        ("repository", "async def list_users(): pass", None),
    ],
)
def test_naming_rules(layer: str, source: str, rule: str | None, tmp_path: Path) -> None:
    rules = Path(__file__).parents[2] / "index-name.yml"
    folder = tmp_path / ("tests" if layer in {"unit", "fixtures"} else "app") / layer
    folder.mkdir(parents=True)
    (folder / "example.py").write_text(source, encoding="utf-8")
    result = subprocess.run(
        ["ast-grep", "scan", "--rule", str(rules), str(folder)],
        capture_output=True,
        encoding="utf-8",
    )
    diagnostics = result.stdout + result.stderr
    if rule is None:
        assert result.returncode == 0, diagnostics
    else:
        assert result.returncode != 0
        assert rule in diagnostics, diagnostics
