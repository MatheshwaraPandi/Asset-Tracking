import os
import time

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError

from . import models
from .database import SessionLocal, engine
from .deps import ensure_default_users
from .migrate import ensure_schema_columns
from .paths import UPLOAD_DIR
from .routers import (
    assets,
    auth,
    health,
    root,
)


# ==================================================
# DATABASE INIT
# ==================================================

MAX_DB_RETRIES = 20

for attempt in range(MAX_DB_RETRIES):

    try:

        # ------------------------------------------
        # Ensure DB schema updates
        # ------------------------------------------

        ensure_schema_columns(engine)

        # ------------------------------------------
        # Create tables
        # ------------------------------------------

        models.Base.metadata.create_all(
            bind=engine
        )

        print(
            f"Database connected ({engine.url})"
        )

        break

    except OperationalError as error:

        print(
            f"Waiting for database... "
            f"({attempt + 1}/{MAX_DB_RETRIES})"
        )

        print(f"Database error: {error}")

        time.sleep(3)

else:

    raise RuntimeError(
        "Database connection failed"
    )


# ==================================================
# CREATE UPLOAD DIRECTORY
# ==================================================

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ==================================================
# APP LIFESPAN
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    db = SessionLocal()

    try:

        # ------------------------------------------
        # Create default users
        # ------------------------------------------

        ensure_default_users(db)

    finally:

        db.close()

    yield


# ==================================================
# FASTAPI APP
# ==================================================

app = FastAPI(
    title="Asset MgMt API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


# ==================================================
# STATIC FILES
# ==================================================

app.mount(
    "/api/uploads",
    StaticFiles(
        directory=str(UPLOAD_DIR)
    ),
    name="uploads",
)


# ==================================================
# CORS
# ==================================================

def _get_allowed_origins() -> list[str]:

    configured = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://asset-mgmt.sgtstaging.com",
        os.getenv(
            "NEXT_PUBLIC_APP_URL",
            "",
        ),
        os.getenv(
            "NEXTAUTH_URL",
            "",
        ),
    ]

    # ------------------------------------------
    # Add custom origins from env
    # ------------------------------------------

    extra_origins = os.getenv(
        "CORS_ORIGINS",
        "",
    )

    if extra_origins:

        configured.extend(
            extra_origins.split(",")
        )

    allow_origins: list[str] = []

    for origin in configured:

        cleaned = origin.strip()

        if (
            cleaned
            and cleaned not in allow_origins
        ):
            allow_origins.append(cleaned)

    print(
        "Allowed CORS origins:",
        allow_origins,
    )

    return allow_origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/api/ping")
def ping():

    return {
        "success": True,
        "message": "API is running",
    }


# ==================================================
# ROUTERS
# ==================================================

app.include_router(
    health.router
)

app.include_router(
    root.router
)

app.include_router(
    auth.router
)

app.include_router(
    assets.router
)


# ==================================================
# GLOBAL ERROR HANDLER
# ==================================================

@app.get("/")
def home():

    return {
        "name": "Asset MgMt API",
        "status": "running",
    }


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
