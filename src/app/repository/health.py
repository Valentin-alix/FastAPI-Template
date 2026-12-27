from sqlalchemy import select
from sqlalchemy.orm import Session


def get_database_status(session: Session) -> int:
    return session.execute(select(1)).scalar_one()
