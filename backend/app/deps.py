import os
import smtplib
import shutil

from dataclasses import dataclass
from email.message import EmailMessage
from typing import Optional

from fastapi import Depends, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import crud, models, security
from .database import get_db
from .paths import UPLOAD_DIR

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


def send_email(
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
        print("Email sending failed")


def safe_image_ext(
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


def save_upload(
    asset_id: int,
    token: str,
    field: str,
    upload: UploadFile,
) -> str:

    ext = safe_image_ext(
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
