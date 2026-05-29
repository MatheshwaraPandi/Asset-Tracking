import datetime
from sqlalchemy.orm import Session

from . import models, schemas, security

DEFAULT_ASSET_STATUS = "In Use"
DEFAULT_ASSIGNMENT_STATUS = "Assigned"


# =========================================================
# NORMALIZERS
# =========================================================

def normalize_email(value: str | None) -> str | None:

    if not isinstance(value, str):
        return None

    cleaned = value.strip().lower()

    return cleaned or None


def normalize_username(value: str | None) -> str | None:

    if not isinstance(value, str):
        return None

    cleaned = value.strip().lower()

    return cleaned or None


def _normalize_asset_payload(data: dict):

    normalized = dict(data)

    for key in (
        "employee_name",
        "employee_id",
        "email",
        "employee_username",
        "laptop_username",
        "laptop_no",
        "charger_no",
        "mouse_no",
        "headset_no",
        "other_devices",
        "department",
        "location",
        "hostname",
        "brand",
        "model",
        "cpu",
        "ram",
        "storage",
        "service_status",
        "service_notes",
        "service_vendor",
        "service_handover_date",
        "service_return_date",
        "service_invoice_number",
        "service_invoice_amount",
        "asset_status",
        "assignment_status",
        "inactive_reason",
        "inactive_reason_detail",
    ):

        value = normalized.get(key)

        if isinstance(value, str):

            trimmed = value.strip()

            normalized[key] = (
                normalize_email(trimmed)
                if key == "email"
                else normalize_username(trimmed)
                if key in (
                    "employee_username",
                    "laptop_username",
                )
                else (trimmed or None)
            )

    return normalized


# =========================================================
# ASSET LIST
# =========================================================

def get_assets(db: Session):

    return (
        db.query(models.Asset)
        .order_by(models.Asset.last_updated.desc())
        .all()
    )


def get_assets_for_email(
    db: Session,
    email: str,
):

    normalized = normalize_email(email)

    if not normalized:
        return []

    return (
        db.query(models.Asset)
        .filter(models.Asset.email.ilike(normalized))
        .order_by(models.Asset.last_updated.desc())
        .all()
    )


# =========================================================
# HISTORY HELPERS
# =========================================================

def _create_asset_status_history(
    db: Session,
    *,
    asset_id: int,
    status: str,
    effective_date: str | None,
    updated_by: str | None,
):

    entry = models.AssetStatusHistory(
        asset_id=asset_id,
        status=status,
        effective_date=effective_date,
        updated_by=updated_by,
    )

    db.add(entry)

    return entry


def _create_assignment_history(
    db: Session,
    *,
    asset_id: int,
    assignment_status: str,
    effective_date: str | None,
    employee_name: str | None,
    employee_id: str | None,
    email: str | None,
    updated_by: str | None,
):

    entry = models.AssetAssignmentHistory(
        asset_id=asset_id,
        assignment_status=assignment_status,
        effective_date=effective_date,
        employee_name=employee_name,
        employee_id=employee_id,
        email=normalize_email(email),
        updated_by=updated_by,
    )

    db.add(entry)

    return entry


# =========================================================
# CREATE OR UPDATE ASSET
# =========================================================

def create_or_update_asset(
    db: Session,
    asset: schemas.AgentAssetCreate,
):

    data = (
        asset.model_dump(exclude_unset=True)
        if hasattr(asset, "model_dump")
        else asset.dict(exclude_unset=True)
    )

    data = _normalize_asset_payload(data)

    db_asset = None

    employee_id = data.get("employee_id")

    if employee_id:

        db_asset = (
            db.query(models.Asset)
            .filter(models.Asset.employee_id == employee_id)
            .first()
        )

    serial = data.get("serial_number")

    if not db_asset and serial:

        db_asset = (
            db.query(models.Asset)
            .filter(models.Asset.serial_number == serial)
            .order_by(models.Asset.last_updated.desc())
            .first()
        )

    if db_asset:

        for key, value in data.items():

            if value is not None:
                setattr(db_asset, key, value)

        db_asset.last_updated = datetime.datetime.utcnow()

    else:

        db_asset = models.Asset(**data)

        db_asset.last_updated = datetime.datetime.utcnow()

        db_asset.asset_status = DEFAULT_ASSET_STATUS
        db_asset.asset_status_date = (
            datetime.datetime.utcnow().date().isoformat()
        )

        db_asset.assignment_status = (
            DEFAULT_ASSIGNMENT_STATUS
            if any(
                data.get(key)
                for key in (
                    "employee_name",
                    "employee_id",
                    "email",
                )
            )
            else "Unassigned"
        )

        db_asset.assignment_status_date = (
            datetime.datetime.utcnow().date().isoformat()
        )

        db.add(db_asset)

    db.commit()

    db.refresh(db_asset)

    return db_asset


# =========================================================
# CREATE MANUAL ASSET
# =========================================================

def create_manual_asset(
    db: Session,
    asset: schemas.AssetManualCreate,
):

    data = (
        asset.model_dump(exclude_unset=True)
        if hasattr(asset, "model_dump")
        else asset.dict(exclude_unset=True)
    )

    data = _normalize_asset_payload(data)

    now = datetime.datetime.utcnow()

    employee_password = data.pop(
        "employee_password",
        None,
    )

    if employee_password:

        data["employee_password_hash"] = (
            security.hash_password(
                employee_password
            )
        )

    db_asset = models.Asset(**data)

    db_asset.last_updated = now

    db_asset.asset_status = DEFAULT_ASSET_STATUS

    db_asset.asset_status_date = (
        now.date().isoformat()
    )

    db_asset.asset_status_last_updated_at = now

    db_asset.assignment_status = (
        DEFAULT_ASSIGNMENT_STATUS
        if any(
            data.get(key)
            for key in (
                "employee_name",
                "employee_id",
                "email",
            )
        )
        else "Unassigned"
    )

    db_asset.assignment_status_date = (
        now.date().isoformat()
    )

    db_asset.assignment_status_last_updated_at = now

    db.add(db_asset)

    db.commit()

    db.refresh(db_asset)

    return db_asset


# =========================================================
# UPDATE ASSET ASSIGNMENT
# =========================================================

def update_asset_assignment(
    db: Session,
    asset_id: int,
    update: schemas.AssetAssignmentUpdate,
    *,
    updated_by: str | None = None,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    data = (
        update.model_dump(exclude_unset=True)
        if hasattr(update, "model_dump")
        else update.dict(exclude_unset=True)
    )

    data = _normalize_asset_payload(data)

    laptop_password = data.pop(
        "laptop_password",
        None,
    )

    if laptop_password:

        db_asset.laptop_password_hash = (
            security.hash_password(
                laptop_password
            )
        )

    previous_employee = {
        "employee_name": db_asset.employee_name,
        "employee_id": db_asset.employee_id,
        "email": db_asset.email,
    }

    for key, value in data.items():
        setattr(db_asset, key, value)

    current_employee = {
        "employee_name": db_asset.employee_name,
        "employee_id": db_asset.employee_id,
        "email": db_asset.email,
    }

    now = datetime.datetime.utcnow()

    if previous_employee != current_employee:

        had_previous = any(previous_employee.values())
        has_current = any(current_employee.values())

        next_status = (
            "Reassigned"
            if had_previous and has_current
            else "Assigned"
            if has_current
            else "Unassigned"
        )

        db_asset.assignment_status = next_status

        db_asset.assignment_status_date = (
            now.date().isoformat()
        )

        db_asset.assignment_status_last_updated_at = now

        db_asset.assignment_status_last_updated_by = (
            updated_by
        )

        _create_assignment_history(
            db,
            asset_id=db_asset.id,
            assignment_status=next_status,
            effective_date=db_asset.assignment_status_date,
            employee_name=db_asset.employee_name,
            employee_id=db_asset.employee_id,
            email=db_asset.email,
            updated_by=updated_by,
        )

    db_asset.last_updated = now

    db.commit()

    db.refresh(db_asset)

    return db_asset


# =========================================================
# ADMIN LOGIN
# =========================================================

def get_admin_by_username(
    db: Session,
    username: str,
):

    return (
        db.query(models.Admin)
        .filter(models.Admin.username == username)
        .first()
    )


# =========================================================
# EMPLOYEE LOGIN HELPERS
# =========================================================

def get_asset_by_email(
    db: Session,
    email: str,
):

    normalized = normalize_email(email)

    if not normalized:
        return None

    return (
        db.query(models.Asset)
        .filter(models.Asset.email.ilike(normalized))
        .order_by(models.Asset.last_updated.desc())
        .first()
    )


def get_asset_by_username(
    db: Session,
    username: str,
):

    normalized = normalize_username(username)

    if not normalized:
        return None

    return (
        db.query(models.Asset)
        .filter(
            models.Asset.employee_username.ilike(
                normalized
            )
        )
        .order_by(models.Asset.last_updated.desc())
        .first()
    )


def get_asset_by_login_identifier(
    db: Session,
    login: str,
):

    raw = (login or "").strip()

    if not raw:
        return None

    if "@" in raw:

        return get_asset_by_email(
            db,
            raw,
        )

    user = get_asset_by_username(
        db,
        raw,
    )

    if user:
        return user

    return get_asset_by_email(
        db,
        raw,
    )


# =========================================================
# PASSWORD HELPERS
# =========================================================

def set_employee_password(
    db: Session,
    asset_id: int,
    password_hash: str,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    db_asset.employee_password_hash = password_hash

    db_asset.last_updated = (
        datetime.datetime.utcnow()
    )

    db.commit()

    db.refresh(db_asset)

    return db_asset


def update_asset_credentials(
    db: Session,
    *,
    asset_id: int,
    employee_username: str | None = None,
    email: str | None = None,
    password_hash: str | None = None,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    if employee_username is not None:

        db_asset.employee_username = (
            normalize_username(
                employee_username
            )
        )

    if email is not None:

        db_asset.email = (
            normalize_email(
                email
            )
        )

    if password_hash is not None:

        db_asset.employee_password_hash = (
            password_hash
        )

    db_asset.last_updated = (
        datetime.datetime.utcnow()
    )

    db.commit()

    db.refresh(db_asset)

    return db_asset


def update_asset_self_service(
    db: Session,
    asset_id: int,
    update: schemas.EmployeeAssetSelfUpdate,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    data = (
        update.model_dump(exclude_unset=True)
        if hasattr(update, "model_dump")
        else update.dict(exclude_unset=True)
    )

    data = _normalize_asset_payload(data)

    laptop_password = data.pop("laptop_password", None)

    if laptop_password:
        db_asset.laptop_password_hash = security.hash_password(laptop_password)

    for key in ("employee_name", "email", "location", "other_devices", "laptop_username"):
        if key in data:
            setattr(db_asset, key, data.get(key))

    db_asset.last_updated = datetime.datetime.utcnow()

    db.commit()
    db.refresh(db_asset)

    return db_asset


def update_asset_service(
    db: Session,
    asset_id: int,
    update: schemas.AssetServiceUpdate,
    *,
    updated_by: str | None = None,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    data = (
        update.model_dump(exclude_unset=True)
        if hasattr(update, "model_dump")
        else update.dict(exclude_unset=True)
    )

    data = _normalize_asset_payload(data)

    for key, value in data.items():
        setattr(db_asset, key, value)

    db_asset.service_last_updated_by = updated_by
    db_asset.last_updated = datetime.datetime.utcnow()

    db.commit()
    db.refresh(db_asset)

    return db_asset


def update_asset_status(
    db: Session,
    asset_id: int,
    update: schemas.AssetStatusUpdate,
    *,
    updated_by: str | None = None,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    now = datetime.datetime.utcnow()

    db_asset.is_active = update.is_active
    db_asset.inactive_reason = (
        None if update.is_active else update.inactive_reason
    )
    db_asset.inactive_reason_detail = (
        None if update.is_active else update.inactive_reason_detail
    )
    db_asset.inactive_reason_updated_at = now
    db_asset.inactive_reason_updated_by = updated_by
    db_asset.last_updated = now

    db.commit()
    db.refresh(db_asset)

    return db_asset


def update_asset_tracking(
    db: Session,
    asset_id: int,
    update: schemas.AssetTrackingUpdate,
    *,
    updated_by: str | None = None,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return None

    now = datetime.datetime.utcnow()

    asset_status_changed = (
        db_asset.asset_status != update.asset_status
        or db_asset.asset_status_date != update.asset_status_date
    )
    assignment_status_changed = (
        db_asset.assignment_status != update.assignment_status
        or db_asset.assignment_status_date != update.assignment_status_date
    )

    db_asset.asset_status = update.asset_status
    db_asset.asset_status_date = update.asset_status_date
    db_asset.asset_status_last_updated_at = now
    db_asset.asset_status_last_updated_by = updated_by

    db_asset.assignment_status = update.assignment_status
    db_asset.assignment_status_date = update.assignment_status_date
    db_asset.assignment_status_last_updated_at = now
    db_asset.assignment_status_last_updated_by = updated_by
    db_asset.last_updated = now

    if asset_status_changed:
        _create_asset_status_history(
            db,
            asset_id=db_asset.id,
            status=update.asset_status,
            effective_date=update.asset_status_date,
            updated_by=updated_by,
        )

    if assignment_status_changed:
        _create_assignment_history(
            db,
            asset_id=db_asset.id,
            assignment_status=update.assignment_status,
            effective_date=update.assignment_status_date,
            employee_name=db_asset.employee_name,
            employee_id=db_asset.employee_id,
            email=db_asset.email,
            updated_by=updated_by,
        )

    db.commit()
    db.refresh(db_asset)

    return db_asset


# =========================================================
# GET BY ID
# =========================================================

def get_asset_by_id(
    db: Session,
    asset_id: int,
):

    return (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )


# =========================================================
# DELETE ASSET
# =========================================================

def delete_asset(
    db: Session,
    asset_id: int,
):

    db_asset = (
        db.query(models.Asset)
        .filter(models.Asset.id == asset_id)
        .first()
    )

    if not db_asset:
        return False

    db.query(models.AssetComponent).filter(
        models.AssetComponent.asset_id == asset_id
    ).delete(synchronize_session=False)

    db.query(models.AssetStatusHistory).filter(
        models.AssetStatusHistory.asset_id == asset_id
    ).delete(synchronize_session=False)

    db.query(models.AssetAssignmentHistory).filter(
        models.AssetAssignmentHistory.asset_id == asset_id
    ).delete(synchronize_session=False)

    db.query(models.LoginOTP).filter(
        models.LoginOTP.asset_id == asset_id
    ).delete(synchronize_session=False)

    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.asset_id == asset_id
    ).delete(synchronize_session=False)

    db.delete(db_asset)

    db.commit()

    return True


# =========================================================
# TRACKING
# =========================================================

def get_asset_status_history(
    db: Session,
    asset_id: int,
):

    return (
        db.query(models.AssetStatusHistory)
        .filter(
            models.AssetStatusHistory.asset_id
            == asset_id
        )
        .order_by(
            models.AssetStatusHistory.created_at.desc()
        )
        .all()
    )


def get_asset_assignment_history(
    db: Session,
    asset_id: int,
):

    return (
        db.query(models.AssetAssignmentHistory)
        .filter(
            models.AssetAssignmentHistory.asset_id
            == asset_id
        )
        .order_by(
            models.AssetAssignmentHistory.created_at.desc()
        )
        .all()
    )


# =========================================================
# DEVICE COMPONENTS
# =========================================================

def get_asset_components(
    db: Session,
    asset_id: int,
):

    return (
        db.query(models.AssetComponent)
        .filter(
            models.AssetComponent.asset_id
            == asset_id
        )
        .order_by(models.AssetComponent.id.asc())
        .all()
    )


def create_asset_component(
    db: Session,
    asset_id: int,
    component: schemas.AssetComponentCreate,
):

    data = (
        component.model_dump(exclude_unset=True)
        if hasattr(component, "model_dump")
        else component.dict(exclude_unset=True)
    )

    db_component = models.AssetComponent(
        asset_id=asset_id,
        **data,
    )

    db_component.last_updated = (
        datetime.datetime.utcnow()
    )

    db.add(db_component)

    db.commit()

    db.refresh(db_component)

    return db_component


def update_asset_component(
    db: Session,
    component_id: int,
    update: schemas.AssetComponentUpdate,
):

    db_component = (
        db.query(models.AssetComponent)
        .filter(
            models.AssetComponent.id
            == component_id
        )
        .first()
    )

    if not db_component:
        return None

    data = (
        update.model_dump(exclude_unset=True)
        if hasattr(update, "model_dump")
        else update.dict(exclude_unset=True)
    )

    for key, value in data.items():
        setattr(db_component, key, value)

    db_component.last_updated = (
        datetime.datetime.utcnow()
    )

    db.commit()

    db.refresh(db_component)

    return db_component


def delete_asset_component(
    db: Session,
    component_id: int,
):

    db_component = (
        db.query(models.AssetComponent)
        .filter(
            models.AssetComponent.id
            == component_id
        )
        .first()
    )

    if not db_component:
        return False

    db.delete(db_component)

    db.commit()

    return True


# =========================================================
# TOKEN HELPERS
# =========================================================

def get_asset_by_upload_token(
    db: Session,
    token: str,
):

    return (
        db.query(models.Asset)
        .filter(models.Asset.upload_token == token)
        .first()
    )
