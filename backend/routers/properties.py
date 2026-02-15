from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Optional
from services.vector_store import vector_store

router = APIRouter(prefix="/api/properties", tags=["Properties"])

class SearchQuery(BaseModel):
    query: str
    max_price: Optional[int] = None
    min_bedrooms: Optional[int] = None

@router.post("/search")
async def search_properties(search: SearchQuery):
    filters = {}
    if search.max_price:
        filters["max_price"] = search.max_price
    if search.min_bedrooms:
        filters["min_bedrooms"] = search.min_bedrooms
    results = await vector_store.search_properties(search.query, n_results=10, filters=filters)
    return results