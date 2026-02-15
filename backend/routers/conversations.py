"""Conversations router"""
from fastapi import APIRouter, HTTPException
from database import get_conversation, get_lead_conversations, get_audit_logs

router = APIRouter()

@router.get("/{conv_id}")
async def get(conv_id: str):
    c = get_conversation(conv_id)
    if not c: raise HTTPException(404)
    return c

@router.get("/{conv_id}/audit")
async def audit(conv_id: str):
    return get_audit_logs(limit=50)
