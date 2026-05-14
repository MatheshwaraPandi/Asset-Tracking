from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter()


@router.get("/api")
def api_root():

    return {
        "message": "API running successfully"
    }


@router.post(
    "/register-asset",
    response_model=schemas.AssetOut,
)
def register_asset(payload: schemas.AgentAssetCreate, db: Session = Depends(get_db)):
    return crud.create_or_update_asset(db, payload)


@router.post(
    "/api/register-asset",
    response_model=schemas.AssetOut,
)
def register_asset_api(payload: schemas.AgentAssetCreate, db: Session = Depends(get_db)):
    return crud.create_or_update_asset(db, payload)

