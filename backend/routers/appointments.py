"""Appointments router"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_all_appointments, update_appointment, create_appointment

router = APIRouter()


class AppointmentUpdate(BaseModel):
    status: Optional[str] = None
    scheduled_at: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None


@router.get("/")
async def list_all():
    return get_all_appointments()


@router.patch("/{appt_id}")
async def update(appt_id: str, data: AppointmentUpdate):
    updates = {k: v for k, v in data.dict().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    update_appointment(appt_id, updates)
    return {"updated": appt_id}


@router.post("/")
async def create(lead_id: str, data: dict):
    aid = create_appointment(lead_id, data)
    return {"id": aid}