from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
)

import datetime

from .database import Base


# =========================================================
# ADMIN USERS
# =========================================================

class Admin(Base):
    __tablename__ = "admins"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    username = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    hashed_password = Column(
        String,
        nullable=False,
    )

    role = Column(
        String,
        nullable=False,
        default="admin",
    )


# =========================================================
# MAIN ASSET TABLE
# =========================================================

class Asset(Base):
    __tablename__ = "assets"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    # ==================================================
    # EMPLOYEE / ASSIGNMENT DETAILS
    # ==================================================

    employee_name = Column(
        String,
        nullable=True,
    )

    employee_id = Column(
        String,
        unique=True,
        index=True,
        nullable=True,
    )

    email = Column(
        String,
        index=True,
        nullable=True,
    )

    employee_username = Column(
        String,
        index=True,
        nullable=True,
    )

    employee_password_hash = Column(
        String,
        nullable=True,
    )

    laptop_username = Column(
        String,
        nullable=True,
    )

    laptop_password_hash = Column(
        String,
        nullable=True,
    )

    laptop_no = Column(
        String,
        nullable=True,
    )

    charger_no = Column(
        String,
        nullable=True,
    )

    mouse_no = Column(
        String,
        nullable=True,
    )

    headset_no = Column(
        String,
        nullable=True,
    )

    other_devices = Column(
        String,
        nullable=True,
    )

    department = Column(
        String,
        nullable=True,
    )

    location = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # PUBLIC UPLOAD TOKEN
    # ==================================================

    upload_token = Column(
        String,
        unique=True,
        index=True,
        nullable=True,
    )

    # ==================================================
    # IMAGE PATHS
    # ==================================================

    laptop_front_image = Column(
        String,
        nullable=True,
    )

    laptop_rear_image = Column(
        String,
        nullable=True,
    )

    mouse_image = Column(
        String,
        nullable=True,
    )

    charger_image = Column(
        String,
        nullable=True,
    )

    service_invoice_path = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # DEVICE INFORMATION
    # ==================================================

    hostname = Column(
        String,
        nullable=True,
    )

    os_name = Column(
        String,
        nullable=True,
    )

    brand = Column(
        String,
        nullable=True,
    )

    model = Column(
        String,
        nullable=True,
    )

    model_number = Column(
        String,
        nullable=True,
    )

    serial_number = Column(
        String,
        index=True,
        nullable=True,
    )

    cpu = Column(
        String,
        nullable=True,
    )

    number_of_cpus = Column(
        String,
        nullable=True,
    )

    cores_per_cpu = Column(
        String,
        nullable=True,
    )

    logical_processors = Column(
        String,
        nullable=True,
    )

    ram = Column(
        String,
        nullable=True,
    )

    storage = Column(
        String,
        nullable=True,
    )

    network_connection = Column(
        String,
        nullable=True,
    )

    os_installation_date = Column(
        String,
        nullable=True,
    )

    user_accounts = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # SERVICE INFORMATION
    # ==================================================

    service_status = Column(
        String,
        nullable=True,
    )

    service_notes = Column(
        Text,
        nullable=True,
    )

    service_vendor = Column(
        String,
        nullable=True,
    )

    service_handover_date = Column(
        String,
        nullable=True,
    )

    service_return_date = Column(
        String,
        nullable=True,
    )

    service_invoice_number = Column(
        String,
        nullable=True,
    )

    service_invoice_amount = Column(
        String,
        nullable=True,
    )

    service_last_updated_by = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # ASSET TRACKING
    # ==================================================

    asset_status = Column(
        String,
        nullable=True,
        default="In Use",
    )

    asset_status_date = Column(
        String,
        nullable=True,
    )

    asset_status_last_updated_at = Column(
        DateTime,
        nullable=True,
    )

    asset_status_last_updated_by = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # ASSIGNMENT TRACKING
    # ==================================================

    assignment_status = Column(
        String,
        nullable=True,
        default="Assigned",
    )

    assignment_status_date = Column(
        String,
        nullable=True,
    )

    assignment_status_last_updated_at = Column(
        DateTime,
        nullable=True,
    )

    assignment_status_last_updated_by = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # ACTIVE STATUS
    # ==================================================

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    inactive_reason = Column(
        String,
        nullable=True,
    )

    inactive_reason_detail = Column(
        Text,
        nullable=True,
    )

    inactive_reason_updated_at = Column(
        DateTime,
        nullable=True,
    )

    inactive_reason_updated_by = Column(
        String,
        nullable=True,
    )

    # ==================================================
    # TIMESTAMPS
    # ==================================================

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )

    last_updated = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
        nullable=False,
    )


# =========================================================
# ASSET COMPONENTS
# =========================================================

class AssetComponent(Base):
    __tablename__ = "asset_components"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    asset_id = Column(
        Integer,
        index=True,
        nullable=False,
    )

    component_type = Column(
        String,
        nullable=False,
    )

    identifier = Column(
        String,
        nullable=True,
    )

    brand = Column(
        String,
        nullable=True,
    )

    model = Column(
        String,
        nullable=True,
    )

    color = Column(
        String,
        nullable=True,
    )

    status = Column(
        String,
        nullable=False,
        default="In Use",
    )

    assigned_to = Column(
        String,
        nullable=True,
    )

    location = Column(
        String,
        nullable=True,
    )

    notes = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )

    last_updated = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
        nullable=False,
    )


# =========================================================
# LOGIN OTP TABLE
# =========================================================

class LoginOTP(Base):
    __tablename__ = "login_otps"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    email = Column(
        String,
        index=True,
        nullable=False,
    )

    hashed_code = Column(
        String,
        nullable=False,
    )

    asset_id = Column(
        Integer,
        nullable=False,
    )

    purpose = Column(
        String,
        nullable=False,
        default="employee_login",
    )

    expires_at = Column(
        DateTime,
        nullable=False,
    )

    consumed_at = Column(
        DateTime,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )


# =========================================================
# PASSWORD RESET TOKENS
# =========================================================

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    email = Column(
        String,
        index=True,
        nullable=False,
    )

    token = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    asset_id = Column(
        Integer,
        nullable=False,
    )

    expires_at = Column(
        DateTime,
        nullable=False,
    )

    consumed_at = Column(
        DateTime,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )


# =========================================================
# ASSET STATUS HISTORY
# =========================================================

class AssetStatusHistory(Base):
    __tablename__ = "asset_status_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    asset_id = Column(
        Integer,
        index=True,
        nullable=False,
    )

    status = Column(
        String,
        nullable=False,
    )

    effective_date = Column(
        String,
        nullable=True,
    )

    updated_by = Column(
        String,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )


# =========================================================
# ASSET ASSIGNMENT HISTORY
# =========================================================

class AssetAssignmentHistory(Base):
    __tablename__ = "asset_assignment_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    asset_id = Column(
        Integer,
        index=True,
        nullable=False,
    )

    assignment_status = Column(
        String,
        nullable=False,
    )

    effective_date = Column(
        String,
        nullable=True,
    )

    employee_name = Column(
        String,
        nullable=True,
    )

    employee_id = Column(
        String,
        nullable=True,
    )

    email = Column(
        String,
        nullable=True,
    )

    updated_by = Column(
        String,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.datetime.utcnow,
        nullable=False,
    )
