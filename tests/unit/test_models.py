from app.models.base import Base


def test_table_name_splits_acronyms_and_words() -> None:
    class HTTPAccessLog(Base):
        __abstract__ = True

    assert HTTPAccessLog.__tablename__ == "http_access_log"
