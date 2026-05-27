import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import AuthenticatedUser, require_roles

router = APIRouter()


@router.get(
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


@router.get(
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


@router.post(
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

    normalized_email = (
        asset.email.lower().strip()
        if asset.email
        else None
    )

    normalized_username = (
        asset.employee_username.lower().strip()
        if asset.employee_username
        else None
    )

    hashed_password = (
        security.hash_password(
            asset.employee_password.strip()
        )
        if asset.employee_password
        else None
    )

    db_asset = models.Asset(
        employee_name=(
            asset.employee_name.strip()
            if asset.employee_name
            else None
        ),
        employee_id=(
            asset.employee_id.strip()
            if asset.employee_id
            else None
        ),
        email=normalized_email,
        employee_username=normalized_username,
        employee_password_hash=hashed_password,
        department=(
            asset.department.strip()
            if asset.department
            else None
        ),
        location=(
            asset.location.strip()
            if asset.location
            else None
        ),
        laptop_no=(
            asset.laptop_no.strip()
            if asset.laptop_no
            else None
        ),
        charger_no=(
            asset.charger_no.strip()
            if asset.charger_no
            else None
        ),
        mouse_no=(
            asset.mouse_no.strip()
            if asset.mouse_no
            else None
        ),
        headset_no=(
            asset.headset_no.strip()
            if asset.headset_no
            else None
        ),
        other_devices=(
            asset.other_devices.strip()
            if asset.other_devices
            else None
        ),
        is_active=True,
    )

    db.add(db_asset)

    db.commit()

    db.refresh(db_asset)

    return db_asset


@router.put(
    "/api/assets/{asset_id}",
    response_model=schemas.AssetOut,
)
def update_asset(
    asset_id: int,
    payload: schemas.AssetCreate,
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

    asset.employee_name = (
        payload.employee_name.strip()
        if payload.employee_name
        else None
    )

    asset.employee_id = (
        payload.employee_id.strip()
        if payload.employee_id
        else None
    )

    asset.email = (
        payload.email.lower().strip()
        if payload.email
        else None
    )

    asset.employee_username = (
        payload.employee_username.lower().strip()
        if payload.employee_username
        else None
    )

    asset.department = (
        payload.department.strip()
        if payload.department
        else None
    )

    asset.location = (
        payload.location.strip()
        if payload.location
        else None
    )

    asset.laptop_no = (
        payload.laptop_no.strip()
        if payload.laptop_no
        else None
    )

    asset.charger_no = (
        payload.charger_no.strip()
        if payload.charger_no
        else None
    )

    asset.mouse_no = (
        payload.mouse_no.strip()
        if payload.mouse_no
        else None
    )

    asset.headset_no = (
        payload.headset_no.strip()
        if payload.headset_no
        else None
    )

    asset.other_devices = (
        payload.other_devices.strip()
        if payload.other_devices
        else None
    )

    if payload.employee_password:

        asset.employee_password_hash = security.hash_password(
            payload.employee_password.strip()
        )

    db.commit()

    db.refresh(asset)

    return asset


@router.put(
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

    if payload.is_active is False:
        reason = (payload.inactive_reason or "").strip()
        if not reason:
            raise HTTPException(
                status_code=400,
                detail="Inactive reason is required when deactivating an asset",
            )

        asset.inactive_reason = reason
        asset.inactive_reason_detail = (
            (payload.inactive_reason_detail or "").strip() or None
        )
        asset.inactive_reason_updated_at = datetime.datetime.utcnow()
        asset.inactive_reason_updated_by = user.username

    if payload.is_active is True:
        asset.inactive_reason = None
        asset.inactive_reason_detail = None
        asset.inactive_reason_updated_at = datetime.datetime.utcnow()
        asset.inactive_reason_updated_by = user.username

    db.commit()

    db.refresh(asset)

    return asset


@router.delete("/api/assets/{asset_id}")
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


@router.get(
    "/api/assets/{asset_id}/credentials",
    response_model=schemas.AssetCredentialsOut,
)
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

    return schemas.AssetCredentialsOut(
        id=asset.id,
        employee_username=getattr(
            asset,
            "employee_username",
            None,
        ),
        email=getattr(
            asset,
            "email",
            None,
        ),
        password_configured=bool(
            getattr(
                asset,
                "employee_password_hash",
                None,
            )
        ),
    )


@router.put(
    "/api/assets/{asset_id}/credentials",
    response_model=schemas.AssetCredentialsOut,
)
def update_asset_credentials(
    asset_id: int,
    payload: schemas.AssetCredentialsUpdate,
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

    if payload.employee_username is not None:

        asset.employee_username = (
            payload.employee_username.lower().strip()
            if payload.employee_username
            else None
        )

    if payload.email is not None:

        asset.email = (
            payload.email.lower().strip()
            if payload.email
            else None
        )

    if payload.laptop_username is not None:

        asset.laptop_username = (
            payload.laptop_username.strip()
            if payload.laptop_username
            else None
        )

    if payload.employee_password:

        asset.employee_password_hash = security.hash_password(
            payload.employee_password.strip()
        )

    db.commit()

    db.refresh(asset)

    return schemas.AssetCredentialsOut(
        id=asset.id,
        employee_username=getattr(
            asset,
            "employee_username",
            None,
        ),
        email=getattr(asset, "email", None),
        password_configured=bool(
            getattr(
                asset,
                "employee_password_hash",
                None,
            )
        ),
    )


@router.get(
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

    status_history = crud.get_asset_status_history(
        db,
        asset_id=asset_id,
    )

    assignment_history = crud.get_asset_assignment_history(
        db,
        asset_id=asset_id,
    )

    return {
        "asset": asset,
        "status_history": status_history,
        "assignment_history": assignment_history,
    }


@router.get("/api/assets/{asset_id}/components")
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


@router.post("/api/assets/{asset_id}/components")
def update_asset_components(
    asset_id: int,
    payload: dict,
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

    if "processor" in payload:
        asset.processor = payload.get("processor")

    if "cpu" in payload:
        asset.cpu = payload.get("cpu")

    if "ram" in payload:
        asset.ram = payload.get("ram")

    if "storage" in payload:
        asset.storage = payload.get("storage")

    db.commit()

    db.refresh(asset)

    return {
        "success": True,
        "message": "Components updated successfully",
    }


@router.get(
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
