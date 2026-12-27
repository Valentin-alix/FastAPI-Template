from alembic import command
from alembic.config import Config
from sqlalchemy import Engine


def schema_objects(engine: Engine) -> set[str]:
    query = """
        SELECT pg_describe_object(classid, objid, objsubid)
        FROM pg_depend
        WHERE refclassid = 'pg_namespace'::regclass
          AND refobjid = current_schema()::regnamespace
    """
    with engine.connect() as connection:
        return set(connection.exec_driver_sql(query).scalars())


def test_migration_round_trip(empty_schema: Engine) -> None:
    config = Config("alembic/alembic.ini")
    command.ensure_version(config)
    initial = schema_objects(empty_schema)
    command.upgrade(config, "head")
    command.check(config)
    command.downgrade(config, "base")
    assert schema_objects(empty_schema) == initial
    command.upgrade(config, "head")
    command.check(config)
