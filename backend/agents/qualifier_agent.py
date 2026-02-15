"""
Qualifier Agent — BANT-based lead scoring 0-100 with urgency, readiness, and next-action
"""
from typing import Dict, List
from services.ollama_service import ollama
from config import settings
from loguru import logger


class QualifierAgent:
    SYSTEM = """You are a senior real estate sales qualification expert.
Score leads using the BANT framework (Budget, Authority, Need, Timeline).
Be objective. Return only valid JSON."""

    async def qualify(
        self,
        user_message: str,
        parsed: Dict,
        lead: Dict,
        history: List[Dict],
    ) -> Dict:
        """Compute lead score 0-100 with rationale"""

        # Build current lead profile
        profile = {
            "intent": lead.get("intent") or parsed.get("intent", ""),
            "location": lead.get("location") or parsed.get("location", ""),
            "budget_max": lead.get("budget_max") or parsed.get("budget_max", 0),
            "bedrooms": lead.get("bedrooms") or parsed.get("bedrooms", 0),
            "timeline": lead.get("timeline") or parsed.get("timeline", ""),
            "financing": lead.get("financing") or parsed.get("financing", ""),
            "motivation": lead.get("motivation") or parsed.get("motivation", ""),
            "is_pre_approved": parsed.get("is_pre_approved"),
            "has_agent": parsed.get("has_agent"),
            "current_score": lead.get("lead_score", 0),
            "conversation_count": lead.get("conversation_count", 0),
        }

        history_text = "\n".join(
            f"{'User' if m['role']=='user' else 'Agent'}: {m['content']}"
            for m in history[-8:]
        )

        prompt = f"""Qualify this real estate lead using BANT framework.

LEAD PROFILE: {profile}
LATEST MESSAGE: "{user_message}"
RECENT HISTORY:
{history_text}

Scoring rubric:
- Budget defined + realistic: +25 pts
- Pre-approved financing: +15 pts
- Clear intent (buy/sell/rent): +15 pts  
- Specific location: +10 pts
- Timeline < 6 months: +15 pts
- Motivation/urgency clear: +10 pts
- Responsive, engaged: +10 pts
- Deduct: vague answers, "just browsing", no budget, has competing agent

Return JSON:
{{
  "lead_score": 0-100 integer,
  "bant_breakdown": {{
    "budget": 0-25,
    "authority": 0-15,
    "need": 0-25,
    "timeline": 0-15
  }},
  "urgency": "LOW"|"MEDIUM"|"HIGH"|"IMMEDIATE",
  "readiness": "COLD"|"WARM"|"HOT"|"READY_TO_BUY",
  "objections": ["list any objections raised in message"],
  "buying_signals": ["positive signals"],
  "risk_factors": ["any red flags"],
  "sentiment": "POSITIVE"|"NEUTRAL"|"NEGATIVE"|"FRUSTRATED",
  "next_action": "specific recommended next action",
  "qualification_notes": "brief assessment"
}}"""

        result = await ollama.generate_json(prompt, system=self.SYSTEM, model=settings.OLLAMA_FAST_MODEL)

        if not result or "lead_score" not in result:
            # Conservative fallback
            score = lead.get("lead_score", 10)
            if profile["intent"]: score += 10
            if profile["location"]: score += 8
            if profile["budget_max"]: score += 15
            if profile["timeline"]: score += 10
            result = {
                "lead_score": min(score, 100),
                "urgency": "LOW",
                "readiness": "COLD",
                "objections": [],
                "buying_signals": [],
                "risk_factors": [],
                "sentiment": "NEUTRAL",
                "next_action": "Continue qualifying",
                "qualification_notes": "Insufficient data for full qualification",
            }

        logger.debug(f"Lead score: {result.get('lead_score')} | Urgency: {result.get('urgency')}")
        return result