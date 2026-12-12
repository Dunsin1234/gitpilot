import os

from pathlib import Path
from functools import lru_cache

from dotenv import dotenv_values

from sqlalchemy import create_engine, URL
from sqlalchemy.orm import Session


ROOT_DIR = Path(__file__).resolve().parents[2]


def get_database_url():

    config = dotenv_values(
        ROOT_DIR / ".env.infra"
    )

    password = (
        os.getenv("POSTGRES_PASSWORD")
        or config.get("POSTGRES_PASSWORD")
    )

    if not password:
        raise RuntimeError(
            "POSTGRES_PASSWORD is not configured"
        )

    return URL.create(
        drivername="postgresql+psycopg",
        username="devpilot",
        password=password,
        host="127.0.0.1",
        port=5433,
        database="devpilot"
    )


@lru_cache(maxsize=1)
def get_engine():

    return create_engine(
        get_database_url(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        echo=False
    )


def SessionLocal():

    return Session(
        bind=get_engine(),
        expire_on_commit=False
    )


def get_db():

    with SessionLocal() as session:
        yield session
