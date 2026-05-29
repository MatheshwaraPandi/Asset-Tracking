from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import crud, schemas, security
from ..database import get_db
from ..deps import (
    AuthenticatedUser,
    ensure_default_users,
    get_current_user,
    issue_session_payload,
)

router = APIRouter()


@router.post(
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

    return issue_session_payload(
        subject=user.username,
        role=user.role,
        name=user.username,
    )


@router.post("/api/auth/employee-login")
@router.post("/auth/employee-login")
async def employee_login(
    payload: schemas.EmployeeLogin,
    db: Session = Depends(get_db),
):

    login_value = (payload.login or "").strip()
    password = (payload.password or "").strip()

    if not login_value or not password:
        raise HTTPException(
            status_code=400,
            detail="Login and password required",
        )

    asset = crud.get_asset_by_login_identifier(
        db,
        login_value,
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

    subject = (
        asset.email
        or getattr(asset, "employee_username", None)
        or f"asset:{asset.id}"
    )

    return issue_session_payload(
        subject=subject,
        role="employee",
        email=asset.email,
        name=asset.employee_name,
        asset_id=asset.id,
    )


@router.post("/api/auth/change-password")
@router.post("/auth/change-password")
async def change_password(
    payload: schemas.EmployeeChangePassword,
    db: Session = Depends(get_db),
):

    login_value = (payload.login or "").strip()
    old_password = (payload.old_password or "").strip()
    new_password = (payload.new_password or "").strip()

    if not login_value or not old_password or not new_password:
        raise HTTPException(
            status_code=400,
            detail="Login, old password, and new password are required",
        )

    asset = crud.get_asset_by_login_identifier(
        db,
        login_value,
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
            status_code=400,
            detail="Password not configured. Contact HR to set an initial password.",
        )

    valid = security.verify_password(
        old_password,
        stored_hash,
    )

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    asset.employee_password_hash = security.hash_password(
        new_password
    )

    db.commit()

    return {
        "success": True,
        "message": "Password changed successfully",
    }


@router.get("/api/me")
@router.get("/me")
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
