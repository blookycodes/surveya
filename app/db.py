from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import normalize_database_url, settings


def build_engine(database_url: str | None = None) -> Engine:
    url = normalize_database_url(database_url or settings.database_url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


SQLITE_AUDIT_TRIGGERS = (
    """
    CREATE TRIGGER IF NOT EXISTS prevent_audit_update
    BEFORE UPDATE ON audit_entries
    BEGIN
        SELECT RAISE(ABORT, 'Audit log entries are immutable and cannot be updated');
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS prevent_audit_delete
    BEFORE DELETE ON audit_entries
    BEGIN
        SELECT RAISE(ABORT, 'Audit log entries are immutable and cannot be deleted');
    END;
    """,
)

POSTGRES_AUDIT_TRIGGERS = (
    """
    CREATE OR REPLACE FUNCTION forbid_audit_mutation()
    RETURNS TRIGGER AS $$
    BEGIN
        RAISE EXCEPTION 'Audit log entries are immutable and cannot be modified or deleted';
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger WHERE tgname = 'prevent_audit_mutation'
        ) THEN
            CREATE TRIGGER prevent_audit_mutation
            BEFORE UPDATE OR DELETE ON audit_entries
            FOR EACH ROW EXECUTE FUNCTION forbid_audit_mutation();
        END IF;
    END;
    $$;
    """,
)


def init_db(target_engine: Engine | None = None) -> None:
    """Create database tables and dialect-specific audit immutability triggers."""
    import app.models  # noqa: F401

    bind = target_engine or engine
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "sqlite":
        with bind.begin() as conn:
            for stmt in SQLITE_AUDIT_TRIGGERS:
                conn.execute(text(stmt))
    elif bind.dialect.name == "postgresql":
        with bind.begin() as conn:
            for stmt in POSTGRES_AUDIT_TRIGGERS:
                conn.execute(text(stmt))
