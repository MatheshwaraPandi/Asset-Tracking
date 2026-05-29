import os
import smtplib

from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Optional

from fastapi import Depends, HTTPException, UploadFile, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import crud, models, security
from .database import get_db
from .paths import UPLOAD_DIR


# ==================================================
# AUTH CONFIG
# ==================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/token"
)


# ==================================================
# AUTHENTICATED USER
# ==================================================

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

            if existing.role != role:
                existing.role = role
                db.commit()

            continue

        user = models.Admin(
            username=username.strip().lower(),
            hashed_password=security.hash_password(password),
            role=role,
        )

        db.add(user)

    db.commit()


# ==================================================
# JWT SESSION PAYLOAD
# ==================================================

def issue_session_payload(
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

def send_email(
    *,
    recipient: str,
    subject: str,
    lines: list[str],
):

    host = os.getenv("SMTP_HOST", "").strip()

    if not host:
        print("SMTP_HOST not configured")
        return

    port = int(
        os.getenv(
            "SMTP_PORT",
            "587",
        )
    )

    username = os.getenv(
        "SMTP_USERNAME",
        "",
    ).strip()

    password = os.getenv(
        "SMTP_PASSWORD",
        "",
    ).strip()

    sender = os.getenv(
        "SMTP_FROM_EMAIL",
        username,
    ).strip()

    use_tls = (
        os.getenv(
            "SMTP_USE_TLS",
            "true",
        )
        .strip()
        .lower()
        != "false"
    )

    if not sender:
        print("SMTP sender not configured")
        return

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient

    message.set_content(
        "\n".join(lines)
    )

    try:

        with smtplib.SMTP(
            host,
            port,
            timeout=20,
        ) as smtp:

            if use_tls:
                smtp.starttls()

            if username:
                smtp.login(
                    username,
                    password,
                )

            smtp.send_message(message)

    except Exception as exc:
        print(f"Email sending failed: {exc}")


# ==================================================
# IMAGE VALIDATION
# ==================================================

def safe_image_ext(
    filename: str,
    content_type: Optional[str],
) -> str:

    filename = (filename or "").lower()
    content_type = (content_type or "").lower()

    if filename.endswith(".png"):
        return ".png"

    if filename.endswith(".jpg") or filename.endswith(".jpeg"):
        return ".jpg"

    if content_type == "image/png":
        return ".png"

    if content_type == "image/jpeg":
        return ".jpg"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Only PNG and JPG images are allowed",
    )


# ==================================================
# FILE UPLOAD
# ==================================================

def save_upload(
    asset_id: int,
    token: str,
    field: str,
    upload: UploadFile,
) -> str:

    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    ext = safe_image_ext(
        upload.filename or "",
        upload.content_type,
    )

    safe_token = token[:8]

    filename = (
        f"{asset_id}_{safe_token}_{field}{ext}"
    )

    file_path = UPLOAD_DIR / filename

    try:

        with file_path.open("wb") as file_obj:

            max_bytes = int(
                os.getenv(
                    "MAX_UPLOAD_BYTES",
                    str(5 * 1024 * 1024),
                )
            )

            total = 0

            while True:

                chunk = upload.file.read(1024 * 1024)

                if not chunk:
                    break

                total += len(chunk)

                if total > max_bytes:

                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Image too large. Max {max_bytes} bytes allowed",
                    )

                file_obj.write(chunk)

    finally:
        upload.file.close()

    # ==================================================
    # PUBLIC HTTPS URL FIX
    # ==================================================

    public_base_url = os.getenv(
        "PUBLIC_BASE_URL",
        ""
    ).rstrip("/")

    if public_base_url:
        return f"{public_base_url}/api/uploads/{filename}"

    return f"/api/uploads/{filename}"


# ==================================================
# CURRENT USER
# ==================================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):

    try:

        payload = security.decode_access_token(
            token
        )

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    role = payload.get("role")
    subject = payload.get("sub")

    if not role or not subject:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    # ==================================================
    # ADMIN / HR
    # ==================================================

    if role in ("admin", "hr"):

        user = crud.get_admin_by_username(
            db,
            username=subject,
        )

        if not user:

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        return AuthenticatedUser(
            username=user.username,
            role=user.role,
            name=user.username,
        )

    # ==================================================
    # EMPLOYEE
    # ==================================================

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
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        return AuthenticatedUser(
            username=asset.email or str(asset.id),
            role="employee",
            email=asset.email,
            name=asset.employee_name,
            asset_id=asset.id,
        )

    # ==================================================
    # INVALID ROLE
    # ==================================================

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized",
    )


# ==================================================
# ROLE VALIDATION
# ==================================================

def require_roles(*roles: str):

    allowed_roles = {
        role.strip().lower()
        for role in roles
    }

    def dependency(
        user: AuthenticatedUser = Depends(
            get_current_user
        ),
    ):

        if user.role.lower() not in allowed_roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden",
            )

        return user

    return dependency

