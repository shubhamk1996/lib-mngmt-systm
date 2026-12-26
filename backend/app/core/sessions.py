"""Database-backed session validity for individually revocable JWTs."""

import hashlib
import time

from sqlalchemy import (
    Table, Column, MetaData, String,
    BigInteger, delete, insert, select,
)
from sqlalchemy.orm import Session

from app.core.database import engine

metadata = MetaData()

sessions = Table(
    "auth_session",
    metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("expires_at", BigInteger, nullable=False, index=True),
)


def ensure_session_table() -> None:
    metadata.create_all(engine, tables=[sessions])


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def register_session(
    db: Session,
    token: str,
    expiry: int
) -> None:
    db.execute(
        delete(sessions).where(
            sessions.c.expires_at <= int(time.time())
        )
    )

    db.execute(
        insert(sessions).values(
            token_hash=digest(token),
            expires_at=expiry,
        )
    )
    db.commit()


def active_session(db: Session, token: str) -> bool:
    return db.scalar(
        select(sessions.c.token_hash).where(
            sessions.c.token_hash == digest(token),
            sessions.c.expires_at > int(time.time()),
        )
    ) is not None


def revoke_session(db: Session, token: str) -> bool:
    result = db.execute(
        delete(sessions).where(
            sessions.c.token_hash == digest(token)
        )
    )

    db.commit()

    return bool(result.rowcount)
