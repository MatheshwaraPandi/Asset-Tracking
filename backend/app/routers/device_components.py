from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..deps import AuthenticatedUser, require_roles

router = APIRouter()


@router.get(
    "/api/assets/{asset_id}/device-components",
    response_model=list[schemas.AssetComponentOut],
)
def get_asset_device_components(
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

    if user.role == "employee" and user.asset_id != asset_id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to access this asset",
        )

    return crud.get_asset_components(
        db,
        asset_id=asset_id,
    )


@router.post(
    "/api/assets/{asset_id}/device-components",
    response_model=schemas.AssetComponentOut,
)
def create_asset_device_component(
    asset_id: int,
    payload: schemas.AssetComponentCreate,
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

    return crud.create_asset_component(
        db,
        asset_id=asset_id,
        component=payload,
    )


@router.put(
    "/api/device-components/{component_id}",
    response_model=schemas.AssetComponentOut,
)
def update_asset_device_component(
    component_id: int,
    payload: schemas.AssetComponentUpdate,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    updated = crud.update_asset_component(
        db,
        component_id=component_id,
        update=payload,
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Component not found",
        )

    return updated


@router.delete("/api/device-components/{component_id}")
def delete_asset_device_component(
    component_id: int,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(
        require_roles("admin", "hr")
    ),
):

    deleted = crud.delete_asset_component(
        db,
        component_id=component_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Component not found",
        )

    return {
        "success": True,
        "message": "Component deleted successfully",
    }

