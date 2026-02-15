from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List
import uuid
from datetime import datetime
from database import get_db_connection, get_user, get_properties_by_owner, get_property, update_property, create_property
from services.vector_store import vector_store
from loguru import logger

router = APIRouter(prefix="/api/owners", tags=["Owners"])

class PropertyCreate(BaseModel):
    address: str
    price: Optional[int] = Field(None, ge=0)
    bedrooms: Optional[int] = Field(None, ge=0)
    bathrooms: Optional[float] = Field(None, ge=0)
    sqft: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None

class PropertyResponse(PropertyCreate):
    id: str
    owner_id: str
    status: str
    created_at: str

@router.post("/{owner_id}/properties", response_model=PropertyResponse)
async def create_owner_property(owner_id: str, prop: PropertyCreate):
    # Verify owner exists
    owner = get_user(owner_id)
    if not owner or owner["role"] != "owner":
        raise HTTPException(404, "Owner not found")

    try:
        prop_id = create_property(
            owner_id=owner_id,
            address=prop.address,
            price=prop.price,
            bedrooms=prop.bedrooms,
            bathrooms=prop.bathrooms,
            sqft=prop.sqft,
            description=prop.description
        )

        # Prepare data for vector store (must include 'type')
        vector_data = {
    "id": prop_id,
    "address": prop.address,
    "type": "residential",
    "price": prop.price if prop.price is not None else 0,
    "bedrooms": prop.bedrooms if prop.bedrooms is not None else 0,
    "bathrooms": prop.bathrooms if prop.bathrooms is not None else 0.0,
    "sqft": prop.sqft if prop.sqft is not None else 0,
    "description": prop.description or "",
    "status": "available",
    "owner_id": owner_id,
    "neighborhood": "",
    "days_on_market": 0,
    "hoa_monthly": 0,
    "property_tax_annual": 0,
    "year_built": None,
    "listing_agent": "Owner",
}
        await vector_store.upsert_property(vector_data)

        now = datetime.utcnow().isoformat()
        return {
            **prop.dict(),
            "id": prop_id,
            "owner_id": owner_id,
            "status": "available",
            "created_at": now
        }
    except KeyError as e:
        logger.error(f"Missing key in property data: {e}")
        raise HTTPException(500, f"Missing required field: {e}")
    except Exception as e:
        logger.error(f"Failed to create property: {e}")
        raise HTTPException(500, "Internal server error")
    

@router.get("/{owner_id}/properties", response_model=List[PropertyResponse])
def list_owner_properties(owner_id: str):
    try:
        properties = get_properties_by_owner(owner_id)
        return properties
    except Exception as e:
        logger.error(f"Failed to fetch properties for owner {owner_id}: {e}")
        raise HTTPException(500, "Internal server error")

@router.get("/test")
async def test():
    return {"message": "owners router works"}

@router.patch("/properties/{prop_id}")
async def update_property_status(prop_id: str, status: str):
    allowed = ['available', 'pending', 'rented', 'sold']
    if status not in allowed:
        raise HTTPException(400, f"Status must be one of {allowed}")
    try:
        update_property(prop_id, {"status": status, "updated_at": datetime.utcnow().isoformat()})
        # Optionally update vector store metadata
        # await vector_store.update_property_metadata(prop_id, {"status": status})
        return {"updated": prop_id}
    except Exception as e:
        logger.error(f"Failed to update property {prop_id}: {e}")
        raise HTTPException(500, "Internal server error")