import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import AuthenticatedUser, require_roles
from ..paths import UPLOAD_DIR

router = APIRouter()


def _ensure_asset_exists(db: Session, asset_id: int):
    asset = crud.get_asset_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


def _ensure_employee_scope(user: AuthenticatedUser, asset_id: int):
    if user.role == "employee" and user.asset_id != asset_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this asset")


def _public_url(filename: str) -> str:
    base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    return f"{base}/api/uploads/{filename}" if base else f"/api/uploads/{filename}"


def _save_generic_upload(uploaded: UploadFile, *, prefix: str) -> str:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    original_name = Path(uploaded.filename or "upload.bin").name.replace("/", "_").replace("\\", "_")
    safe_name = original_name or "upload.bin"
    suffix = Path(safe_name).suffix.lower()

    if suffix not in {".pdf", ".png", ".jpg", ".jpeg"}:
        raise HTTPException(status_code=400, detail="Only PDF, PNG, JPG files are allowed")

    unique_filename = f"{secrets.token_hex(8)}_{prefix}_{safe_name}"
    file_path = UPLOAD_DIR / unique_filename

    with file_path.open("wb") as buffer:
        while True:
            chunk = uploaded.file.read(1024 * 1024)
            if not chunk:
                break
            buffer.write(chunk)

    uploaded.file.close()
    return _public_url(unique_filename)


def _asset_credentials_payload(asset) -> schemas.AssetCredentialsOut:
    return schemas.AssetCredentialsOut(
        id=asset.id,
        employee_username=asset.employee_username,
        email=asset.email,
        password_configured=bool(getattr(asset, "employee_password_hash", None)),
    )


@router.post("/api/assets/{asset_id}/upload-token", response_model=schemas.UploadTokenOut)
@router.post("/assets/{asset_id}/upload-token", response_model=schemas.UploadTokenOut)
def create_upload_token(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    asset = _ensure_asset_exists(db, asset_id)

    token = secrets.token_urlsafe(32)
    asset.upload_token = token
    db.commit()
    db.refresh(asset)

    return schemas.UploadTokenOut(upload_token=token)


@router.post("/api/assets/{asset_id}/self-service-upload-token", response_model=schemas.UploadTokenOut)
@router.post("/assets/{asset_id}/self-service-upload-token", response_model=schemas.UploadTokenOut)
def create_self_service_upload_token(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("employee", "admin", "hr")),
):
    asset = _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)

    token = secrets.token_urlsafe(32)
    asset.upload_token = token
    db.commit()
    db.refresh(asset)

    return schemas.UploadTokenOut(upload_token=token)


@router.get("/api/public/upload/{token}", response_model=schemas.PublicUploadInfoOut)
@router.get("/public/upload/{token}", response_model=schemas.PublicUploadInfoOut)
def public_upload_info(
    token: str,
    db: Session = Depends(get_db),
):
    asset = crud.get_asset_by_upload_token(db, token)
    if not asset:
        raise HTTPException(status_code=404, detail="Invalid upload token")

    return schemas.PublicUploadInfoOut(
        id=asset.id,
        employee_name=asset.employee_name,
        employee_id=asset.employee_id,
        hostname=asset.hostname,
        brand=asset.brand,
        model=asset.model,
        serial_number=asset.serial_number,
        laptop_front_image=asset.laptop_front_image,
        laptop_rear_image=asset.laptop_rear_image,
        mouse_image=asset.mouse_image,
        charger_image=asset.charger_image,
    )


@router.post("/api/public/upload/{token}", response_model=schemas.AssetOut)
@router.post("/public/upload/{token}", response_model=schemas.AssetOut)
async def public_upload_asset_file(
    token: str,
    laptop_front: UploadFile | None = File(default=None),
    laptop_rear: UploadFile | None = File(default=None),
    mouse: UploadFile | None = File(default=None),
    charger: UploadFile | None = File(default=None),
    file: UploadFile | None = File(default=None),
    image: UploadFile | None = File(default=None),
    upload: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    asset = crud.get_asset_by_upload_token(db, token)
    if not asset:
        raise HTTPException(status_code=404, detail="Invalid upload token")

    uploaded_files = {
        "laptop_front_image": laptop_front,
        "laptop_rear_image": laptop_rear,
        "mouse_image": mouse,
        "charger_image": charger,
    }

    generic = file or image or upload
    if generic:
        uploaded_files["service_invoice_path"] = generic

    if not any(uploaded_files.values()):
        raise HTTPException(status_code=400, detail="No file uploaded")

    for field, uploaded in uploaded_files.items():
        if not uploaded:
            continue

        if field == "service_invoice_path":
            setattr(
                asset,
                field,
                _save_generic_upload(uploaded, prefix="invoice"),
            )
        else:
            setattr(
                asset,
                field,
                security.save_upload(
                    asset.id,
                    token,
                    field,
                    uploaded,
                ),
            )

    db.commit()
    db.refresh(asset)
    return asset


@router.get("/api/public/assets/{asset_id}", response_model=schemas.PublicAssetOut)
def get_public_asset(
    asset_id: int,
    db: Session = Depends(get_db),
):
    asset = _ensure_asset_exists(db, asset_id)
    return asset


@router.get("/api/assets", response_model=list[schemas.AssetOut])
@router.get("/assets", response_model=list[schemas.AssetOut])
def get_assets(
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr", "employee")),
):
    if user.role == "employee":
        return crud.get_assets_for_email(db, user.email)

    return crud.get_assets(db)


@router.get("/api/assets/{asset_id}", response_model=schemas.AssetOut)
@router.get("/assets/{asset_id}", response_model=schemas.AssetOut)
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr", "employee")),
):
    asset = _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)
    return asset


@router.get("/api/assets/{asset_id}/credentials", response_model=schemas.AssetCredentialsOut)
@router.get("/assets/{asset_id}/credentials", response_model=schemas.AssetCredentialsOut)
def get_asset_credentials(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    asset = _ensure_asset_exists(db, asset_id)
    return _asset_credentials_payload(asset)


@router.put("/api/assets/{asset_id}/credentials", response_model=schemas.AssetCredentialsOut)
@router.put("/assets/{asset_id}/credentials", response_model=schemas.AssetCredentialsOut)
def update_asset_credentials(
    asset_id: int,
    payload: schemas.AssetCredentialsUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    asset = _ensure_asset_exists(db, asset_id)

    password_hash = None
    if payload.employee_password and payload.employee_password.strip():
        password_hash = security.hash_password(payload.employee_password.strip())

    updated = crud.update_asset_credentials(
        db,
        asset_id=asset_id,
        employee_username=payload.employee_username,
        email=payload.email,
        password_hash=password_hash,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return _asset_credentials_payload(updated)


@router.put("/api/assets/{asset_id}/self-service", response_model=schemas.AssetOut)
@router.put("/assets/{asset_id}/self-service", response_model=schemas.AssetOut)
def update_self_service_asset(
    asset_id: int,
    payload: schemas.EmployeeAssetSelfUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("employee", "admin", "hr")),
):
    _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)

    updated = crud.update_asset_self_service(db, asset_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return updated


@router.put("/api/assets/{asset_id}/service", response_model=schemas.AssetOut)
@router.put("/assets/{asset_id}/service", response_model=schemas.AssetOut)
def update_asset_service(
    asset_id: int,
    payload: schemas.AssetServiceUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    _ensure_asset_exists(db, asset_id)

    updated = crud.update_asset_service(
        db,
        asset_id,
        payload,
        updated_by=user.username,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return updated


@router.post("/api/assets/{asset_id}/service-invoice", response_model=schemas.AssetOut)
@router.post("/assets/{asset_id}/service-invoice", response_model=schemas.AssetOut)
async def upload_service_invoice(
    asset_id: int,
    invoice: UploadFile | None = File(default=None),
    file: UploadFile | None = File(default=None),
    upload: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    asset = _ensure_asset_exists(db, asset_id)

    uploaded = invoice or file or upload
    if not uploaded:
        raise HTTPException(status_code=400, detail="No file uploaded")

    asset.service_invoice_path = _save_generic_upload(uploaded, prefix="invoice")
    asset.service_last_updated_by = user.username
    db.commit()
    db.refresh(asset)
    return asset


@router.put("/api/assets/{asset_id}/status", response_model=schemas.AssetOut)
@router.put("/assets/{asset_id}/status", response_model=schemas.AssetOut)
def update_asset_status(
    asset_id: int,
    payload: schemas.AssetStatusUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    _ensure_asset_exists(db, asset_id)

    updated = crud.update_asset_status(
        db,
        asset_id,
        payload,
        updated_by=user.username,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return updated


@router.get("/api/assets/{asset_id}/tracking", response_model=schemas.AssetTrackingOut)
@router.get("/assets/{asset_id}/tracking", response_model=schemas.AssetTrackingOut)
def get_asset_tracking(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr", "employee")),
):
    asset = _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)

    return {
        "asset": asset,
        "status_history": crud.get_asset_status_history(db, asset_id),
        "assignment_history": crud.get_asset_assignment_history(db, asset_id),
    }


@router.put("/api/assets/{asset_id}/tracking", response_model=schemas.AssetTrackingOut)
@router.put("/assets/{asset_id}/tracking", response_model=schemas.AssetTrackingOut)
def update_asset_tracking(
    asset_id: int,
    payload: schemas.AssetTrackingUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr", "employee")),
):
    _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)

    updated = crud.update_asset_tracking(
        db,
        asset_id,
        payload,
        updated_by=user.username,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return {
        "asset": updated,
        "status_history": crud.get_asset_status_history(db, asset_id),
        "assignment_history": crud.get_asset_assignment_history(db, asset_id),
    }


@router.post("/api/assets", response_model=schemas.AssetOut)
@router.post("/assets", response_model=schemas.AssetOut)
def create_asset(
    asset: schemas.AssetCreate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    db_asset = models.Asset(
        employee_name=asset.employee_name.strip() if asset.employee_name else None,
        employee_id=asset.employee_id.strip() if asset.employee_id else None,
        email=asset.email.lower().strip() if asset.email else None,
        employee_username=asset.employee_username.lower().strip() if asset.employee_username else None,
        employee_password_hash=(
            security.hash_password(asset.employee_password.strip())
            if asset.employee_password
            else None
        ),
        department=asset.department.strip() if asset.department else None,
        location=asset.location.strip() if asset.location else None,
        laptop_no=asset.laptop_no.strip() if asset.laptop_no else None,
        charger_no=asset.charger_no.strip() if asset.charger_no else None,
        mouse_no=asset.mouse_no.strip() if asset.mouse_no else None,
        headset_no=asset.headset_no.strip() if asset.headset_no else None,
        other_devices=asset.other_devices.strip() if asset.other_devices else None,
        is_active=True,
    )

    db.add(db_asset)
    db.commit()
    db.refresh(db_asset)

    return db_asset


@router.put("/api/assets/{asset_id}", response_model=schemas.AssetOut)
@router.put("/assets/{asset_id}", response_model=schemas.AssetOut)
def update_asset_assignment(
    asset_id: int,
    payload: schemas.AssetAssignmentUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    _ensure_asset_exists(db, asset_id)

    updated = crud.update_asset_assignment(
        db,
        asset_id,
        payload,
        updated_by=user.username,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Asset not found")

    return updated


@router.delete("/api/assets/{asset_id}")
@router.delete("/assets/{asset_id}")
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    deleted = crud.delete_asset(db, asset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Asset not found")

    return {
        "success": True,
        "message": "Asset deleted successfully",
    }


@router.get("/api/assets/{asset_id}/device-components", response_model=list[schemas.AssetComponentOut])
@router.get("/assets/{asset_id}/device-components", response_model=list[schemas.AssetComponentOut])
def get_asset_device_components(
    asset_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr", "employee")),
):
    _ensure_asset_exists(db, asset_id)
    _ensure_employee_scope(user, asset_id)
    return crud.get_asset_components(db, asset_id=asset_id)


@router.post("/api/assets/{asset_id}/device-components", response_model=schemas.AssetComponentOut)
@router.post("/assets/{asset_id}/device-components", response_model=schemas.AssetComponentOut)
def create_asset_device_component(
    asset_id: int,
    payload: schemas.AssetComponentCreate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    _ensure_asset_exists(db, asset_id)
    return crud.create_asset_component(db, asset_id=asset_id, component=payload)


@router.put("/api/device-components/{component_id}", response_model=schemas.AssetComponentOut)
@router.put("/device-components/{component_id}", response_model=schemas.AssetComponentOut)
def update_asset_device_component(
    component_id: int,
    payload: schemas.AssetComponentUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    updated = crud.update_asset_component(
        db,
        component_id=component_id,
        update=payload,
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Component not found")

    return updated


@router.delete("/api/device-components/{component_id}")
@router.delete("/device-components/{component_id}")
def delete_asset_device_component(
    component_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):
    deleted = crud.delete_asset_component(
        db,
        component_id=component_id,
    )

    if not deleted:
        raise HTTPException(status_code=404, detail="Component not found")

    return {
        "success": True,
        "message": "Component deleted successfully",
    }
