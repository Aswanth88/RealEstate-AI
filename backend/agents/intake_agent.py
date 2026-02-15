"""
Intake Agent — NER + intent extraction from raw user message
"""
import json
from typing import Dict, List
from loguru import logger
from services.ollama_service import ollama
from config import settings


class IntakeAgent:
    SYSTEM = """You are an expert real estate intake agent AI. Your job is to extract structured information 
from a prospect's message. Be precise. If information is not mentioned, use null.
Always return valid JSON only, no markdown, no extra text."""

    async def parse(self, message: str, lead: Dict, history: List[Dict]) -> Dict:
        """Extract structured data from user message"""
        history_text = "\n".join(
            f"{'User' if m['role']=='user' else 'Agent'}: {m['content']}"
            for m in history[-6:]
        ) if history else "No prior conversation."

        prompt = f"""Extract real estate prospect information from this message.

EXISTING LEAD DATA:
- Name: {lead.get('name','Unknown')}
- Intent: {lead.get('intent','')}
- Location: {lead.get('location','')}
- Budget: ${lead.get('budget_min',0):,} - ${lead.get('budget_max',0):,}
- Bedrooms: {lead.get('bedrooms','')}
- Timeline: {lead.get('timeline','')}

CONVERSATION HISTORY:
{history_text}

NEW MESSAGE: "{message}"

Extract any NEW information mentioned. Return JSON:
{{
  "name": null or "extracted name",
  "phone": null or "phone number",
  "email": null or "email address",
  "intent": null or "BUY"|"SELL"|"RENT"|"INVEST",
  "location": null or "city/neighborhood/zip",
  "budget_min": null or integer,
  "budget_max": null or integer,
  "bedrooms": null or integer,
  "bathrooms": null or number,
  "property_type": null or "residential"|"condo"|"townhome"|"commercial"|"land",
  "timeline": null or "immediately"|"1-3 months"|"3-6 months"|"6-12 months"|"1+ years",
  "motivation": null or "relocation"|"upsizing"|"downsizing"|"investment"|"first-time buyer"|"lifestyle change",
  "financing": null or "cash"|"conventional"|"FHA"|"VA"|"pre-approved"|"needs pre-approval",
  "features_wanted": [],
  "has_agent": null or boolean,
  "is_pre_approved": null or boolean,
  "urgency_signal": null or "LOW"|"MEDIUM"|"HIGH",
  "sentiment": "POSITIVE"|"NEUTRAL"|"NEGATIVE"|"FRUSTRATED",
  "questions_asked": []
}}"""

        result = await ollama.generate_json(prompt, system=self.SYSTEM, model=settings.OLLAMA_FAST_MODEL)
        
        # Fallback defaults
        defaults = {
            "intent": None, "location": None, "budget_min": None, "budget_max": None,
            "bedrooms": None, "bathrooms": None, "property_type": None, "timeline": None,
            "motivation": None, "financing": None, "features_wanted": [],
            "has_agent": None, "is_pre_approved": None, "urgency_signal": None,
            "sentiment": "NEUTRAL", "questions_asked": [], "name": None,
            "phone": None, "email": None
        }
        defaults.update({k: v for k, v in result.items() if v is not None})
        return defaults
