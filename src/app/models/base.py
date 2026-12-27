import re
from app.config import DATABASE_URL
from enum import Enum, StrEnum

from sqlalchemy import Enum as SQLEnum
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, declared_attr, sessionmaker


class Base(DeclarativeBase):
    type_annotation_map = {
        StrEnum: SQLEnum(
            Enum,
            values_callable=lambda members: [member.value for member in members],
            native_enum=False,
            create_constraint=True,
        ),
    }
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "pk": "%(table_name)s_pkey",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )

    @declared_attr.directive
    @classmethod
    def __tablename__(cls) -> str:
        name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", cls.__name__)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
sessions = sessionmaker(engine)
