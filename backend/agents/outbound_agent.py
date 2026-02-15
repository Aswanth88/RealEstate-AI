"""
Outbound Agent — generates nurture sequences, objection-handling follow-ups,
and re-engagement campaigns for cold/warm leads
"""
from datetime import datetime, timedelta
from typing import Dict, List
from loguru import logger
from services.ollama_service import ollama
from database import create_campaign, get_all_campaigns
from config import settings


class OutboundAgent:

    CAMPAIGN_TYPES = {
        "nurture": {
            "sequence_days": [1, 3, 7, 14, 30],
            "channels": ["email", "sms"],
        },
        "reengagement": {
            "sequence_days": [1, 5, 10],
            "channels": ["email", "sms"],
        },
        "objection_followup": {
            "sequence_days": [1, 4],
            "channels": ["email"],
        },
        "appointment_reminder": {
            "sequence_days": [-1, 0],  # 1 day before, day of
            "channels": ["sms", "email"],
        }
    }

    async def schedule_nurture(self, lead_id: str, lead: Dict):
        """Schedule a full nurture sequence for a lead"""
        sequences = await self._generate_nurture_sequence(lead)
        now = datetime.utcnow()

        for i, (day_offset, content) in enumerate(sequences):
            scheduled = (now + timedelta(days=day_offset)).isoformat()
            for channel in ["email", "sms"]:
                camp_data = {
                    "campaign_type": "nurture",
                    "channel": channel,
                    "subject": content.get("subject", f"Follow up #{i+1}"),
                    "message_content": content.get(f"{channel}_body", content.get("body", "")),
                    "scheduled_at": scheduled,
                }
                create_campaign(lead_id, camp_data)
        logger.info(f"Nurture sequence scheduled for lead {lead_id}: {len(sequences)} messages")

    async def schedule_reengagement(self, lead_id: str, lead: Dict):
        """Re-engage cold leads after inactivity"""
        content = await self._generate_reengagement(lead)
        create_campaign(lead_id, {
            "campaign_type": "reengagement",
            "channel": "email",
            "subject": content.get("subject", "Checking in on your property search"),
            "message_content": content.get("body", ""),
            "scheduled_at": datetime.utcnow().isoformat(),
        })

    async def generate_objection_followup(self, lead_id: str, lead: Dict, objection: str) -> Dict:
        """Generate a targeted follow-up addressing a specific objection"""
        prompt = f"""Write a follow-up message for a real estate lead who raised this objection.

LEAD: {lead.get('name', 'Prospect')} | Intent: {lead.get('intent')} | Budget: ${lead.get('budget_max', 0):,}
OBJECTION: "{objection}"

Generate a helpful, non-pushy response that addresses this concern.
Return JSON:
{{
  "subject": "email subject line",
  "email_body": "professional email body (150-200 words)",
  "sms_body": "brief SMS (max 160 chars)",
  "talking_points": ["3 key points to address the objection"]
}}"""

        result = await ollama.generate_json(prompt, model=settings.OLLAMA_MAIN_MODEL)
        if result:
            create_campaign(lead_id, {
                "campaign_type": "objection_followup",
                "channel": "email",
                "subject": result.get("subject", "Addressing your concerns"),
                "message_content": result.get("email_body", ""),
                "scheduled_at": datetime.utcnow().isoformat(),
            })
        return result or {}

    async def generate_market_update(self, lead_id: str, lead: Dict) -> str:
        """Generate a personalized market update for the lead's target area"""
        prompt = f"""Write a brief, valuable real estate market update for:
Location: {lead.get('location', 'Austin, TX')}
Lead type: {lead.get('intent', 'buyer')}
Budget: ${lead.get('budget_max', 0):,}

Include: inventory trends, price movements, interest rate context, 1 actionable tip.
Keep it under 200 words, conversational, not salesy."""

        return await ollama.generate(prompt, model=settings.OLLAMA_FAST_MODEL, temperature=0.6)

    async def _generate_nurture_sequence(self, lead: Dict) -> List[tuple]:
        """Generate a personalized multi-touch nurture sequence"""
        prompt = f"""Create a 5-touch nurture email/SMS sequence for a real estate lead.

LEAD PROFILE:
- Name: {lead.get('name', 'Prospect')}
- Intent: {lead.get('intent', 'buy')}
- Location: {lead.get('location', 'Austin, TX')}
- Budget: ${lead.get('budget_max', 0):,}
- Bedrooms: {lead.get('bedrooms', '3')}
- Score: {lead.get('lead_score', 25)}/100
- Timeline: {lead.get('timeline', 'unknown')}

Generate 5 messages. Return JSON array:
[
  {{
    "day_offset": 1,
    "subject": "email subject",
    "body": "shared message body (email + sms version combined, 150 words max)",
    "email_body": "email version (200 words)",
    "sms_body": "sms version (150 chars max)",
    "purpose": "what this message accomplishes"
  }},
  ... 5 total (days 1, 3, 7, 14, 30)
]"""

        result = await ollama.generate_json(prompt, model=settings.OLLAMA_MAIN_MODEL)
        if isinstance(result, list):
            return [(item.get("day_offset", i+1), item) for i, item in enumerate(result)]
        return [
            (1, {"subject": "Following up on your property search", "body": f"Hi {lead.get('name','there')}, just checking in on your property search. Ready to find your dream home?"}),
            (3, {"subject": "New listings in your area", "body": "Several new properties matching your criteria just hit the market. Want to take a look?"}),
            (7, {"subject": "Market update: Austin real estate", "body": "The market is moving fast. Here's what you need to know about buying in your timeframe."}),
        ]

    async def _generate_reengagement(self, lead: Dict) -> Dict:
        prompt = f"""Write a re-engagement email for a real estate lead who went cold.

Lead: {lead.get('name', 'Prospect')} | Last interest: {lead.get('intent', 'buy')} in {lead.get('location', 'Austin')}

Make it warm, reference their original search, offer value (market update), no pressure.
Return JSON: {{"subject": "...", "body": "150 word email body"}}"""

        result = await ollama.generate_json(prompt, model=settings.OLLAMA_FAST_MODEL)
        return result or {
            "subject": "Checking in on your property search",
            "body": f"Hi {lead.get('name', 'there')}, we haven't spoken in a while and wanted to check in. The market has changed — would love to update you on what's available in your price range."
        }
