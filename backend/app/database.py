import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


# ==================================================
# BASE PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
BACKEND_ENV_PATH = BASE_DIR.parent / ".env"

load_dotenv(BACKEND_ENV_PATH)


# ==================================================
# SQLITE SAFETY CHECK
# ==================================================

def _can_safely_replace_files(directory: Path) -> bool:
    """
    Verify the filesystem supports atomic file replacement.
    Some Docker-mounted volumes fail this operation.
    """

    directory.mkdir(parents=True, exist_ok=True)

    source = directory / ".fs-write-check.tmp"
    target = directory / ".fs-write-check.done"

    try:
        source.write_text("ok", encoding="utf-8")

        source.replace(target)

        target.unlink()

        return True

    except OSError:

        for candidate in (source, target):

            try:
                if candidate.exists():
                    candidate.unlink()

            except OSError:
                pass

        return False


# ==================================================
# SQLITE FALLBACK
# ==================================================

def _default_sqlite_url() -> str:
    """
    Use local SQLite when writable.
    Otherwise fallback to temp directory.
    """

    if _can_safely_replace_files(BASE_DIR):

        db_path = BASE_DIR / "rmm.db"

        return f"sqlite:///{db_path.as_posix()}"

    temp_dir = Path(tempfile.gettempdir()) / "asset-rmm"

    temp_dir.mkdir(parents=True, exist_ok=True)

    db_path = temp_dir / "rmm.db"

    return f"sqlite:///{db_path.as_posix()}"


# ==================================================
# DATABASE URL
# ==================================================

# Production:
# DATABASE_URL=postgresql://...

DEFAULT_SQLITE_URL = _default_sqlite_url()

SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    DEFAULT_SQLITE_URL,
).strip()


# ==================================================
# SQLALCHEMY ENGINE
# ==================================================

engine_kwargs = {
    "pool_pre_ping": True,
}

# SQLite specific options
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):

    engine_kwargs.update(
        {
            "connect_args": {
                "check_same_thread": False,
            }
        }
    )

else:
    # PostgreSQL / MySQL options
    engine_kwargs.update(
        {
            "pool_size": 10,
            "max_overflow": 20,
        }
    )

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    **engine_kwargs,
)


# ==================================================
# SESSION
# ==================================================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ==================================================
# BASE MODEL
# ==================================================

Base = declarative_base()


# ==================================================
# DATABASE DEPENDENCY
# ==================================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
