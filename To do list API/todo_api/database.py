from collections.abc import AsyncIterator
from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession,async_sessionmaker,create_async_engine
from sqlalchemy.orm import DeclarativeBase

from todo_api.config import settings

class Base(DeclarativeBase):
    pass

async_database_url = make_url(settings.database_url).set(
    drivername="sqlite+aiosqlite"
)

async_engine = create_async_engine(async_database_url)

@event.listens_for(async_engine.sync_engine, "connect")
def enable_sqlite_foreign_keys(
    dbapi_connection,
    connection_record,
) -> None:
    cursor = dbapi_connection.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()

async_session_factory = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
    autoflush=False,
)

async def get_async_database() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        yield session