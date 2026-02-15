"""Leads router"""
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from database import (create_lead, get_lead, update_lead, get_all_leads,
                      delete_lead, get_lead_conversations, get_lead_appointments,
                      get_audit_logs, create_campaign)
from agents.outbound_agent import OutboundAgent

router = APIRouter()
outbound = OutboundAgent()

class LeadCreate(BaseModel):
    name: str = "Unknown"
    phone: str = ""
    email: str = ""
    channel: str = "chat"
    intent: str = ""
    location: str = ""
    budget_max: int = 0

class LeadUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    status: Optional[str] = None
    lead_score: Optional[int] = None
    intent: Optional[str] = None
    location: Optional[str] = None
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None
    bedrooms: Optional[int] = None
    timeline: Optional[str] = None
    motivation: Optional[str] = None
    urgency: Optional[str] = None
    financing: Optional[str] = None
    notes: Optional[str] = None
    next_action: Optional[str] = None
    assigned_agent: Optional[str] = None

@router.post("/")
async def create(data: LeadCreate, bg: BackgroundTasks):
    lid = create_lead(data.dict())
    lead = get_lead(lid)
    return {"id": lid, "lead": lead}

@router.get("/")
async def list_leads():
    return get_all_leads()

@router.get("/{lead_id}")
async def get(lead_id: str):
    lead = get_lead(lead_id)
    if not lead: raise HTTPException(404, "Lead not found")
    return lead

@router.patch("/{lead_id}")
async def update(lead_id: str, data: LeadUpdate):
    if not get_lead(lead_id): raise HTTPException(404, "Lead not found")
    updates = {k: v for k, v in data.dict().items() if v is not None}
    update_lead(lead_id, updates)
    return get_lead(lead_id)

@router.delete("/{lead_id}")
async def delete(lead_id: str):
    if not get_lead(lead_id): raise HTTPException(404, "Lead not found")
    delete_lead(lead_id)
    return {"deleted": lead_id}

@router.get("/{lead_id}/conversations")
async def get_conversations(lead_id: str):
    return get_lead_conversations(lead_id)

@router.get("/{lead_id}/appointments")
async def get_appointments(lead_id: str):
    return get_lead_appointments(lead_id)

@router.get("/{lead_id}/audit")
async def get_audit(lead_id: str):
    return get_audit_logs(lead_id)

@router.post("/{lead_id}/nurture")
async def trigger_nurture(lead_id: str, bg: BackgroundTasks):
    lead = get_lead(lead_id)
    if not lead: raise HTTPException(404)
    bg.add_task(outbound.schedule_nurture, lead_id, lead)
    return {"scheduled": True}

@router.post("/{lead_id}/reengagement")
async def trigger_reengagement(lead_id: str, bg: BackgroundTasks):
    lead = get_lead(lead_id)
    if not lead: raise HTTPException(404)
    bg.add_task(outbound.schedule_reengagement, lead_id, lead)
    return {"scheduled": True}

@router.get("/{lead_id}/market-update")
async def market_update(lead_id: str):
    lead = get_lead(lead_id)
    if not lead: raise HTTPException(404)
    content = await outbound.generate_market_update(lead_id, lead)
    return {"content": content}
