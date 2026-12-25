from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

# READ COMMITTED lets a request see the latest rows after it takes a row lock.
url = get_settings().database_url
# Strict mode: the database must reject over-long values, never cut them silently.
strict = {"init_command": "SET SESSION sql_mode='STRICT_ALL_TABLES'"}
engine = create_engine(
    url,
    pool_pre_ping=True,
    isolation_level="READ COMMITTED",
    connect_args=strict if url.startswith("mysql") else {},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """One session per request. Services decide when to commit."""
    with SessionLocal() as session:
        yield session
