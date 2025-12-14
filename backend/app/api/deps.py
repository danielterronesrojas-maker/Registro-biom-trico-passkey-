from __future__ import annotations
from sqlalchemy.orm import Session
from typing import Generator
from app.db.session import get_db

def get_db_session() -> Generator[Session, None, None]:
    yield from get_db()