import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Dev default: SQLite file. Production: set DATABASE_URL to PostgreSQL, e.g.
# postgresql+psycopg://user:pass@localhost:5432/math_platform
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
DATABASE_URL = os.getenv("DATABASE_URL")
if APP_ENV == "production":
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL must be configured in production")
    if not DATABASE_URL.startswith("postgresql+psycopg://"):
        raise RuntimeError("Production DATABASE_URL must use PostgreSQL with psycopg")
DATABASE_URL = DATABASE_URL or "sqlite:///./dev.db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
