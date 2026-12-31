from sqlalchemy.ext.asyncio import (
    async_sessionmaker as sqlalchemy_async_sessionmaker,
    AsyncEngine as SQLAlchemyAsyncEngine,
    AsyncSession as SQLAlchemyAsyncSession,
    create_async_engine as create_sqlalchemy_async_engine,
)
from sqlalchemy.pool import AsyncAdaptedQueuePool as SQLAlchemyAsyncAdaptedQueuePool, Pool as SQLAlchemyPool

from src.config.manager import settings


class AsyncDatabase:
    def __init__(self):
        # Pydantic v2 note: `pydantic.PostgresDsn` was previously constructed here
        # (`PostgresDsn(url=..., scheme=...)`) and its result treated as a plain string via
        # `.replace(...)` below — both are v1-only behaviors (v2's PostgresDsn takes no
        # `scheme=` kwarg and isn't a str subclass). This is just a connection string, so a
        # plain f-string is simpler and behavior-preserving.
        self.postgres_uri: str = (
            f"{settings.DB_POSTGRES_SCHEMA}://{settings.DB_POSTGRES_USERNAME}:{settings.DB_POSTGRES_PASSWORD}"
            f"@{settings.DB_POSTGRES_HOST}:{settings.DB_POSTGRES_PORT}/{settings.DB_POSTGRES_NAME}"
        )
        self.async_engine: SQLAlchemyAsyncEngine = create_sqlalchemy_async_engine(
            url=self.set_async_db_uri,
            echo=settings.IS_DB_ECHO_LOG,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_POOL_OVERFLOW,
            # Pydantic/SQLAlchemy v2 note: the sync QueuePool used here previously raises
            # `Pool class QueuePool cannot be used with asyncio engine` on modern SQLAlchemy
            # (the old 2.0.0b3 beta apparently allowed it). AsyncAdaptedQueuePool is the
            # correct async-engine equivalent.
            poolclass=SQLAlchemyAsyncAdaptedQueuePool,
        )
        # Bug note: this used to be a single eagerly-created `AsyncSession` instance shared
        # by every request (`get_async_session` yielded it, then closed it in `finally` —
        # so the *second* request to touch the DB would use an already-closed session and
        # fail). `async_sessionmaker` was already imported above but never actually used,
        # which is what this was clearly meant to be. Fixed to the standard pattern: a
        # session factory, with a fresh session created per request (see api/dependencies/session.py).
        self.async_sessionmaker = sqlalchemy_async_sessionmaker(
            bind=self.async_engine,
            class_=SQLAlchemyAsyncSession,
            expire_on_commit=settings.IS_DB_EXPIRE_ON_COMMIT,
        )
        self.pool: SQLAlchemyPool = self.async_engine.pool

    @property
    def set_async_db_uri(self) -> str:
        """
        Set the synchronous database driver into asynchronous version by utilizing AsyncPG:

            `postgresql://` => `postgresql+asyncpg://`
        """
        return (
            self.postgres_uri.replace("postgresql://", "postgresql+asyncpg://")
            if self.postgres_uri
            else self.postgres_uri
        )


async_db: AsyncDatabase = AsyncDatabase()
