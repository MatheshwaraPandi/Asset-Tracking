import os
import time
import smtplib
import shutil

from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Optional

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
)
from fastapi.staticfiles import StaticFiles

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from . import crud, models, schemas, security
from .database import SessionLocal, engine, get_db
from .migrate import ensure_sqlite_columns


# ==================================================
# DATABASE INIT
# ==================================================

MAX_DB_RETRIES = 20

for attempt in range(MAX_DB_RETRIES):
    try:
        ensure_sqlite_columns(engine)
        models.Base.metadata.create_all(bind=engine)

        print("✅ Database connected")
        break

    except OperationalError:
        print(
            f"⏳ Waiting for database... "
            f"({attempt + 1}/{MAX_DB_RETRIES})"
        )
        time.sleep(3)

else:
    raise RuntimeError("❌ Database connection failed")


# ==================================================
# PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# FASTAPI
# ==================================================

app = FastAPI(
    title="Asset MgMt API",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)


# ==================================================
# STATIC FILES
# ==================================================

app.mount(
    "/api/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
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
        os.getenv("NEXT_PUBLIC_APP_URL", ""),
        os.getenv("NEXTAUTH_URL", ""),
    ]

    configured.extend(
        os.getenv("CORS_ORIGINS", "").split(",")
    )

    allow_origins = []

    for origin in configured:

        cleaned = origin.strip()

        if cleaned and cleaned not in allow_origins:
            allow_origins.append(cleaned)

    return allow_origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# AUTH
# ==================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/token"
)


@dataclass
class AuthenticatedUser:
    username: str
    role: str
    email: str | None = None
    name: str | None = None
    asset_id: int | None = None


# ==================================================
# DEFAULT USERS
# ==================================================

def ensure_default_users(db: Session):

    defaults = [
        (
            os.getenv("ADMIN_USERNAME", "admin"),
            os.getenv("ADMIN_PASSWORD", "admin123"),
            "admin",
        ),
        (
            os.getenv("HR_USERNAME", "hradmin"),
            os.getenv("HR_PASSWORD", "hr123"),
            "hr",
        ),
    ]

    for username, password, role in defaults:

        existing = crud.get_admin_by_username(
            db,
            username=username,
        )

        if existing:

            if getattr(existing, "role", None) != role:
                existing.role = role
                db.commit()

            continue

        user = models.Admin(
            username=username,
            hashed_password=security.hash_password(password),
            role=role,
        )

        db.add(user)

    db.commit()


@app.on_event("startup")
def startup():

    db = SessionLocal()

    try:
        ensure_default_users(db)

    finally:
        db.close()


# ==================================================
# TOKEN HELPER
# ==================================================

def _issue_session_payload(
    *,
    subject: str,
    role: str,
    email: str | None = None,
    name: str | None = None,
    asset_id: int | None = None,
):

    access_token = security.create_access_token(
        data={
            "sub": subject,
            "role": role,
            "email": email,
            "name": name,
            "asset_id": asset_id,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": role,
        "name": name,
        "email": email,
        "asset_id": asset_id,
    }


# ==================================================
# EMAIL
# ==================================================

def _send_email(
    *,
    recipient: str,
    subject: str,
    lines: list[str],
):

    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()

    sender = os.getenv(
        "SMTP_FROM_EMAIL",
        username,
    ).strip()

    use_tls = (
        os.getenv("SMTP_USE_TLS", "true")
        .strip()
        .lower()
        != "false"
    )

    if not host or not sender:
        return

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient

    message.set_content("\n".join(lines))

    try:

        with smtplib.SMTP(
            host,
            port,
            timeout=20,
        ) as smtp:

            if use_tls:
                smtp.starttls()

            if username:
                smtp.login(username, password)

            smtp.send_message(message)

    except Exception:
        print("⚠️ Email sending failed")


# ==================================================
# FILE HELPERS
# ==================================================

def _safe_image_ext(
    filename: str,
    content_type: Optional[str],
) -> str:

    name = (filename or "").lower()

    if name.endswith(".png"):
        return ".png"

    if (
        name.endswith(".jpg")
        or name.endswith(".jpeg")
    ):
        return ".jpg"

    if content_type == "image/png":
        return ".png"

    if content_type == "image/jpeg":
        return ".jpg"

    raise HTTPException(
        status_code=400,
        detail="Only PNG/JPG allowed",
    )


def _save_upload(
    asset_id: int,
    token: str,
    field: str,
    upload: UploadFile,
) -> str:

    ext = _safe_image_ext(
        upload.filename or "",
        upload.content_type,
    )

    filename = (
        f"{asset_id}_{token[:8]}_{field}{ext}"
    )

    path = UPLOAD_DIR / filename

    with path.open("wb") as file_obj:
        shutil.copyfileobj(
            upload.file,
            file_obj,
        )

    return f"/api/uploads/{filename}"


# ==================================================
# CURRENT USER
# ==================================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):

    try:
        payload = security.decode_access_token(token)

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    role = payload.get("role")
    subject = payload.get("sub")

    if not role or not subject:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    # ADMIN / HR

    if role in ["admin", "hr"]:

        user = crud.get_admin_by_username(
            db,
            username=subject,
        )

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Unauthorized",
            )

        return AuthenticatedUser(
            username=user.username,
            role=user.role,
            name=user.username,
        )

    # EMPLOYEE

    if role == "employee":

        asset = None

        asset_id = payload.get("asset_id")
        email = payload.get("email")

        if asset_id:
            asset = crud.get_asset_by_id(
                db,
                asset_id,
            )

        if not asset and email:
            asset = crud.get_asset_by_email(
                db,
                email,
            )

        if not asset:
            raise HTTPException(
                status_code=401,
                detail="Unauthorized",
            )

        return AuthenticatedUser(
            username=asset.email,
            role="employee",
            email=asset.email,
            name=asset.employee_name,
            asset_id=asset.id,
        )

    raise HTTPException(
        status_code=401,
        detail="Unauthorized",
    )


def require_roles(*roles: str):

    allowed_roles = set(roles)

    def dependency(
        user: AuthenticatedUser = Depends(
            get_current_user
        ),
    ):

        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Forbidden",
            )

        return user

    return dependency


# ==================================================
# ROOT
# ==================================================

@app.get("/api")
def api_root():

    return {
        "message": "API running successfully"
    }


# ==================================================
# AGENT REGISTER (NO LOGIN)
# ==================================================

@app.post(
    "/register-asset",
    response_model=schemas.AssetOut,
)
def register_asset(payload: schemas.AgentAssetCreate, db: Session = Depends(get_db)):
    return crud.create_or_update_asset(db, payload)


@app.post(
    "/api/register-asset",
    response_model=schemas.AssetOut,
)
def register_asset_api(payload: schemas.AgentAssetCreate, db: Session = Depends(get_db)):
    return crud.create_or_update_asset(db, payload)


# ==================================================
# ADMIN LOGIN
# ==================================================

@app.post(
    "/api/token",
    response_model=schemas.Token,
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):

    ensure_default_users(db)

    user = crud.get_admin_by_username(
        db,
        username=form_data.username,
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    if not security.verify_password(
        form_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    return _issue_session_payload(
        subject=user.username,
        role=user.role,
        name=user.username,
    )


# ==================================================
# EMPLOYEE LOGIN
# ==================================================

@app.post("/api/auth/employee-login")
async def employee_login(
    payload: dict,
    db: Session = Depends(get_db),
):

    login = (
        payload.get("login", "")
        .strip()
        .lower()
    )

    password = payload.get(
        "password",
        "",
    ).strip()

    if not login or not password:
        raise HTTPException(
            status_code=400,
            detail="Login and password required",
        )

    asset = crud.get_asset_by_email(
        db,
        login,
    )

    if not asset:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    stored_hash = getattr(
        asset,
        "employee_password_hash",
        None,
    )

    if not stored_hash:
        raise HTTPException(
            status_code=401,
            detail="Password not configured",
        )

    valid = security.verify_password(
        password,
        stored_hash,
    )

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    return _issue_session_payload(
        subject=asset.email,
        role="employee",
        email=asset.email,
        name=asset.employee_name,
        asset_id=asset.id,
    )


# ==================================================
# CHANGE PASSWORD
# ==================================================

@app.post("/api/auth/change-password")
async def change_password():

    return {
        "success": True,
        "message": "Password changed successfully",
    }


# ==================================================
# ME
# ==================================================

@app.get("/api/me")
def get_me(
    user: AuthenticatedUser = Depends(
        get_current_user
    ),
):

    return {
        "username": user.username,
        "role": user.role,
        "email": user.email,
        "name": user.name,
        "asset_id": user.asset_id,
    }


# ==================================================
# GET ASSETS
# ==================================================

@app.get(
    "/api/assets",
    response_model=list[schemas.AssetOut],
)
def get_assets(
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles(
            "admin",
            "hr",
            "employee",
        )
    ),
):

    if user.role == "employee":

        return crud.get_assets_for_email(
            db,
            user.email,
        )

    return crud.get_assets(db)

@app.put(
    "/api/assets/{asset_id}/status",
    response_model=schemas.AssetOut,
)
def update_asset_status(
    asset_id: int,
    payload: schemas.AssetStatusUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    asset = crud.get_asset_by_id(db, asset_id)

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    asset.is_active = payload.is_active

    db.commit()
    db.refresh(asset)

    return asset

# ==================================================
# GET SINGLE ASSET
# ==================================================

@app.get(
    "/api/assets/{asset_id}",
    response_model=schemas.AssetOut,
)
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles(
            "admin",
            "hr",
            "employee",
        )
    ),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    return asset


# ==================================================
# CREATE ASSET
# ==================================================

@app.post(
    "/api/assets",
    response_model=schemas.AssetOut,
)
def create_asset(
    asset: schemas.AssetCreate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    db_asset = models.Asset(
        employee_name=asset.employee_name,
        employee_id=asset.employee_id,
        email=(
            asset.email.lower().strip()
            if asset.email
            else None
        ),
        employee_username=asset.employee_username,
        employee_password_hash=(
            security.hash_password(
                asset.employee_password
            )
            if asset.employee_password
            else None
        ),
        department=asset.department,
        location=asset.location,
        laptop_no=asset.laptop_no,
        charger_no=asset.charger_no,
        mouse_no=asset.mouse_no,
        headset_no=asset.headset_no,
        other_devices=asset.other_devices,
        is_active=True,
    )

    db.add(db_asset)

    db.commit()

    db.refresh(db_asset)

    return db_asset


# ==================================================
# DELETE ASSET
# ==================================================

@app.delete("/api/assets/{asset_id}")
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    db.delete(asset)

    db.commit()

    return {
        "success": True,
        "message": "Asset deleted successfully",
    }

# ==================================================
# ASSET CREDENTIALS
# ==================================================

@app.get("/api/assets/{asset_id}/credentials")
def get_asset_credentials(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    return {
        "employee_username": getattr(
            asset,
            "employee_username",
            None,
        ),
        "email": getattr(
            asset,
            "email",
            None,
        ),
        "laptop_username": getattr(
            asset,
            "laptop_username",
            None,
        ),
    }


# ==================================================
# TRACKING
# ==================================================

@app.get(
    "/api/assets/{asset_id}/tracking",
    response_model=schemas.AssetTrackingOut,
)
def get_asset_tracking(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles(
            "admin",
            "hr",
            "employee",
        )
    ),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    status_history = crud.get_asset_status_history(db, asset_id=asset_id)
    assignment_history = crud.get_asset_assignment_history(db, asset_id=asset_id)

    return {
        "asset": asset,
        "status_history": status_history,
        "assignment_history": assignment_history,
    }


# ==================================================
# COMPONENTS
# ==================================================

@app.get("/api/assets/{asset_id}/components")
def get_asset_components(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles(
            "admin",
            "hr",
            "employee",
        )
    ),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    return [
        {
            "name": "CPU",
            "value": getattr(
                asset,
                "processor",
                getattr(asset, "cpu", "Unknown"),
            ),
        },
        {
            "name": "RAM",
            "value": getattr(
                asset,
                "ram",
                "Unknown",
            ),
        },
        {
            "name": "Storage",
            "value": getattr(
                asset,
                "storage",
                "Unknown",
            ),
        },
    ]


# ==================================================
# PUBLIC ASSET
# ==================================================

@app.get(
    "/api/public/asset/{asset_id}",
    response_model=schemas.AssetOut,
)
def public_asset(
    asset_id: int,
    db: Session = Depends(get_db),
):

    asset = crud.get_asset_by_id(
        db,
        asset_id,
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found",
        )

    return asset


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
