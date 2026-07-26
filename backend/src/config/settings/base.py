import logging
import pathlib

import decouple
import pydantic

ROOT_DIR: pathlib.Path = pathlib.Path(__file__).parent.parent.parent.parent.parent.resolve()


class BackendBaseSettings(pydantic.BaseModel):
    # Pydantic v2 note: this class was originally `pydantic.BaseSettings` (moved to the
    # separate `pydantic-settings` package in v2 and hard-removed from `pydantic` core —
    # broke on any fresh install). Switched to plain BaseModel since every field already
    # gets its value from `decouple.config(...)` as a literal default at class-body
    # evaluation time — pydantic's own env-parsing (what BaseSettings adds) was never
    # actually exercised, so this is behavior-preserving, not a functional change.
    TITLE: str = "DAPSQL FARN-Stack Template Application"
    VERSION: str = "0.1.0"
    TIMEZONE: str = "UTC"
    DESCRIPTION: str | None = None
    DEBUG: bool = False

    SERVER_HOST: str = decouple.config("BACKEND_SERVER_HOST", cast=str)  # type: ignore
    SERVER_PORT: int = decouple.config("BACKEND_SERVER_PORT", cast=int)  # type: ignore
    SERVER_WORKERS: int = decouple.config("BACKEND_SERVER_WORKERS", cast=int)  # type: ignore
    API_PREFIX: str = "/api"
    DOCS_URL: str = "/docs"
    OPENAPI_URL: str = "/openapi.json"
    REDOC_URL: str = "/redoc"
    OPENAPI_PREFIX: str = ""

    DB_POSTGRES_HOST: str = decouple.config("POSTGRES_HOST", cast=str)  # type: ignore
    DB_MAX_POOL_CON: int = decouple.config("DB_MAX_POOL_CON", cast=int)  # type: ignore
    DB_POSTGRES_NAME: str = decouple.config("POSTGRES_DB", cast=str)  # type: ignore
    DB_POSTGRES_PASSWORD: str = decouple.config("POSTGRES_PASSWORD", cast=str)  # type: ignore
    DB_POOL_SIZE: int = decouple.config("DB_POOL_SIZE", cast=int)  # type: ignore
    DB_POOL_OVERFLOW: int = decouple.config("DB_POOL_OVERFLOW", cast=int)  # type: ignore
    DB_POSTGRES_PORT: int = decouple.config("POSTGRES_PORT", cast=int)  # type: ignore
    DB_POSTGRES_SCHEMA: str = decouple.config("POSTGRES_SCHEMA", cast=str)  # type: ignore
    DB_TIMEOUT: int = decouple.config("DB_TIMEOUT", cast=int)  # type: ignore
    DB_POSTGRES_USERNAME: str = decouple.config("POSTGRES_USERNAME", cast=str)  # type: ignore

    IS_DB_ECHO_LOG: bool = decouple.config("IS_DB_ECHO_LOG", cast=bool)  # type: ignore
    IS_DB_FORCE_ROLLBACK: bool = decouple.config("IS_DB_FORCE_ROLLBACK", cast=bool)  # type: ignore
    IS_DB_EXPIRE_ON_COMMIT: bool = decouple.config("IS_DB_EXPIRE_ON_COMMIT", cast=bool)  # type: ignore

    API_TOKEN: str = decouple.config("API_TOKEN", cast=str)  # type: ignore
    AUTH_TOKEN: str = decouple.config("AUTH_TOKEN", cast=str)  # type: ignore
    JWT_TOKEN_PREFIX: str = decouple.config("JWT_TOKEN_PREFIX", cast=str)  # type: ignore
    JWT_SECRET_KEY: str = decouple.config("JWT_SECRET_KEY", cast=str)  # type: ignore
    JWT_SUBJECT: str = decouple.config("JWT_SUBJECT", cast=str)  # type: ignore
    JWT_MIN: int = decouple.config("JWT_MIN", cast=int)  # type: ignore
    JWT_HOUR: int = decouple.config("JWT_HOUR", cast=int)  # type: ignore
    JWT_DAY: int = decouple.config("JWT_DAY", cast=int)  # type: ignore
    JWT_ACCESS_TOKEN_EXPIRATION_TIME: int = JWT_MIN * JWT_HOUR * JWT_DAY

    IS_ALLOWED_CREDENTIALS: bool = decouple.config("IS_ALLOWED_CREDENTIALS", cast=bool)  # type: ignore
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",  # React default port
        "http://0.0.0.0:3000",
        "http://127.0.0.1:3000",  # React docker port
        "http://127.0.0.1:3001",
        "http://localhost:5173",  # Qwik default port
        "http://0.0.0.0:5173",
        "http://127.0.0.1:5173",  # Qwik docker port
        "http://127.0.0.1:5174",
    ]
    ALLOWED_METHODS: list[str] = ["*"]
    ALLOWED_HEADERS: list[str] = ["*"]

    LOGGING_LEVEL: int = logging.INFO
    LOGGERS: tuple[str, str] = ("uvicorn.asgi", "uvicorn.access")

    HASHING_ALGORITHM_LAYER_1: str = decouple.config("HASHING_ALGORITHM_LAYER_1", cast=str)  # type: ignore
    HASHING_ALGORITHM_LAYER_2: str = decouple.config("HASHING_ALGORITHM_LAYER_2", cast=str)  # type: ignore
    HASHING_SALT: str = decouple.config("HASHING_SALT", cast=str)  # type: ignore
    JWT_ALGORITHM: str = decouple.config("JWT_ALGORITHM", cast=str)  # type: ignore

    # AES (Gemini) — a key deliberately separate from penelitian/experiments' own, so AES
    # calls don't compete with the thesis experiments for the same 500 req/day free-tier cap.
    GEMINI_API_KEY: str = decouple.config("GEMINI_API_KEY", default="", cast=str)  # type: ignore
    AES_GEMINI_MODEL: str = decouple.config("AES_GEMINI_MODEL", default="gemini-3.1-flash-lite", cast=str)  # type: ignore

    # Predictive risk model (CatBoost, trained on the academic_running_dropout_grad framing
    # — see services/risk/train.py). Paths are resolved relative to ROOT_DIR.
    RISK_MODEL_PATH: str = decouple.config(  # type: ignore
        "RISK_MODEL_PATH", default="./backend/ml_artifacts/catboost_academic_running_dropout_grad.cbm", cast=str
    )
    RISK_TRAINING_DATA_DIR: str = decouple.config(  # type: ignore
        "RISK_TRAINING_DATA_DIR", default="../penelitian/experiments/_data/processed", cast=str
    )

    # Moodle DB (direct read/write MVP shortcut — LTI 1.3 AGS is the long-term path, see the
    # sage-ta integration section in claude/CLAUDE.md). Defaults match a not-yet-running local
    # instance; Moodle is a separate database from sage-ta's own `db` service.
    MOODLE_DB_TYPE: str = decouple.config("MOODLE_DB_TYPE", default="pgsql", cast=str)  # type: ignore
    MOODLE_DB_HOST: str = decouple.config("MOODLE_DB_HOST", default="db", cast=str)  # type: ignore
    MOODLE_DB_PORT: int = decouple.config("MOODLE_DB_PORT", default=5432, cast=int)  # type: ignore
    MOODLE_DB_NAME: str = decouple.config("MOODLE_DB_NAME", default="moodle", cast=str)  # type: ignore
    MOODLE_DB_USERNAME: str = decouple.config("MOODLE_DB_USERNAME", default="moodle", cast=str)  # type: ignore
    MOODLE_DB_PASSWORD: str = decouple.config("MOODLE_DB_PASSWORD", default="", cast=str)  # type: ignore
    MOODLE_DB_SCHEMA: str = decouple.config("MOODLE_DB_SCHEMA", default="public", cast=str)  # type: ignore
    MOODLE_DB_TABLE_PREFIX: str = decouple.config("MOODLE_DB_TABLE_PREFIX", default="m_", cast=str)  # type: ignore

    class Config(pydantic.BaseConfig):
        case_sensitive: bool = True
        env_file: str = f"{str(ROOT_DIR)}/.env"
        validate_assignment: bool = True

    @property
    def set_backend_app_attributes(self) -> dict[str, str | bool | None]:
        """
        Set all `FastAPI` class' attributes with the custom values defined in `BackendBaseSettings`.
        """
        return {
            "title": self.TITLE,
            "version": self.VERSION,
            "debug": self.DEBUG,
            "description": self.DESCRIPTION,
            "docs_url": self.DOCS_URL,
            "openapi_url": self.OPENAPI_URL,
            "redoc_url": self.REDOC_URL,
            "openapi_prefix": self.OPENAPI_PREFIX,
            "api_prefix": self.API_PREFIX,
        }
