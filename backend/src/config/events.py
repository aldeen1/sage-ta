import contextlib
import typing

import fastapi
import loguru

from src.repository.events import dispose_db_connection, initialize_db_connection


@contextlib.asynccontextmanager
async def lifespan(backend_app: fastapi.FastAPI) -> typing.AsyncIterator[None]:
    """Startup/shutdown as a lifespan context manager.

    Pydantic v2 note: `FastAPI.add_event_handler("startup"/"shutdown", ...)` (the original
    wiring here) was removed in modern FastAPI in favor of this pattern — needed since this
    app now pulls in a newer FastAPI/Pydantic v2 for google-genai (see requirements.txt).
    """
    await initialize_db_connection(backend_app=backend_app)
    try:
        yield
    finally:
        try:
            await dispose_db_connection(backend_app=backend_app)
        except Exception:
            loguru.logger.exception("Error while disposing DB connection on shutdown")
