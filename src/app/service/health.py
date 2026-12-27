from sqlalchemy.exc import OperationalError
from app.models.base import sessions
from app.repository.health import get_database_status


def is_database_available() -> bool:
    try:
        with sessions() as session:
            return get_database_status(session) == 1
    except OperationalError:
        return False
