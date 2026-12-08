from contextvars import ContextVar
from functools import lru_cache
from time import perf_counter

from sqlalchemy import create_engine, text

from config import settings
from schema_names import domain_row


@lru_cache
def engine():
    return create_engine(
        settings()["database"],
        pool_size=2,
        max_overflow=3,
        pool_timeout=10,
        pool_recycle=1800,
        pool_pre_ping=True,
    )


@lru_cache
def limiter_engine():
    # Bound counters independently so in-flight application requests cannot
    # exhaust the pool they need for a separately committed budget check.
    return create_engine(
        settings()["database"],
        pool_size=1,
        max_overflow=1,
        pool_timeout=5,
        pool_recycle=1800,
        pool_pre_ping=True,
    )


db_elapsed = ContextVar("db_elapsed", default=None)


def query(db, sql, params):
    elapsed = db_elapsed.get()
    if elapsed is None:
        return db.execute(text(sql), params)
    start = perf_counter()
    try:
        return db.execute(text(sql), params)
    finally:
        db_elapsed.set(elapsed + perf_counter() - start)


def rows(db, sql, **params):
    return [domain_row(r) for r in query(db, sql, params).mappings()]


def one(db, sql, **params):
    result = rows(db, sql, **params)
    return result[0] if result else None


def execute(db, sql, **params):
    return query(db, sql, params)
