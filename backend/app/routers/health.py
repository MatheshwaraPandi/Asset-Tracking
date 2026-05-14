from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import engine, get_db, SQLALCHEMY_DATABASE_URL
from ..deps import AuthenticatedUser, require_roles

router = APIRouter()


@router.get("/api/health/db")
def health_db(
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_roles("admin", "hr")),
):

    try:
        dialect = (
            db.bind.dialect.name
            if getattr(db, "bind", None) is not None and getattr(db.bind, "dialect", None) is not None
            else None
        )

        db.execute(text("SELECT 1"))
        asset_count = db.execute(text("SELECT COUNT(*) FROM assets")).scalar()
        component_count = db.execute(text("SELECT COUNT(*) FROM asset_components")).scalar()

        return {
            "ok": True,
            "dialect": dialect,
            "database_url": str(getattr(engine, "url", SQLALCHEMY_DATABASE_URL)),
            "asset_count": int(asset_count or 0),
            "asset_component_count": int(component_count or 0),
        }
    except Exception as exc:
        return {
            "ok": False,
            "database_url": str(getattr(engine, "url", SQLALCHEMY_DATABASE_URL)),
            "error": str(exc),
        }

