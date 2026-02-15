"""Campaigns router"""
from fastapi import APIRouter, HTTPException
from database import get_all_campaigns, update_campaign
from datetime import datetime
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class CampaignUpdate(BaseModel):
    status: Optional[str] = None
    sent_at: Optional[str] = None
    response: Optional[str] = None

@router.get("/")
async def list_all():
    return get_all_campaigns()

@router.patch("/{camp_id}/send")
async def mark_sent(camp_id: str):
    update_campaign(camp_id, {"status": "SENT", "sent_at": datetime.utcnow().isoformat()})
    return {"sent": camp_id}

@router.patch("/{camp_id}")
async def update(camp_id: str, data: CampaignUpdate):
    updates = {k: v for k, v in data.dict().items() if v is not None}
    update_campaign(camp_id, updates)
    return {"updated": camp_id}
