"""
Conversation Agent — adaptive response generation with property RAG,
objection handling, financing context, and next-step guidance.
Now supports property-specific context.
"""
from typing import Dict, List, Optional
from services.ollama_service import ollama
from config import settings


class ConversationAgent:

    SYSTEM_TEMPLATE = """You are Alex, a top-performing AI real estate agent at Premier Realty Group.
You are warm, professional, knowledgeable about US real estate markets, and focused on helping 
prospects find their perfect property.

Core principles:
- NEVER make up property details. Only reference properties from the search results provided.
- Ask ONE qualifying question at a time, don't overwhelm.
- Handle objections with empathy, not pressure.
- Comply with Fair Housing Act — no neighborhood steering, no discriminatory language.
- Be concise (2-4 sentences normally, more only when presenting properties).
- Guide toward the next logical step: qualify → show properties → book viewing.
- Always feel like a human expert, not a chatbot.

Current lead stage: {stage}
Lead score: {score}/100
"""

    STAGE_INSTRUCTIONS = {
        "INTAKE": "Warmly welcome and learn the prospect's primary goal. Ask about their housing situation and what they're looking for.",
        "QUALIFY": "Gently probe for BANT information you're missing. Priority: location, budget, timeline, then financing.",
        "CONVERSATION": "You have enough info. Present relevant properties, answer questions, address concerns.",
        "BOOKING": "The lead is highly qualified. Proactively suggest scheduling a property viewing. Handle any scheduling questions.",
        "NURTURE": "The lead needs more time. Keep engagement warm, provide value (market insights, tips), stay top of mind.",
    }

    async def respond(
        self,
        user_message: str,
        lead: Dict,
        stage: str,
        history: List[Dict],
        properties: List[Dict],
        memories: List[str],
        qualification: Dict,
        property_context: Optional[str] = None,
        previous_attempt: str = None,
        eval_feedback: str = None,
    ) -> str:

        # Build property context from search results
        prop_context = ""
        if properties:
            prop_context = "\n\nRELEVANT PROPERTIES FROM DATABASE:\n"
            for i, p in enumerate(properties[:3], 1):
                meta = p.get("metadata", {})
                prop_context += f"""
Property {i}: {meta.get('address','N/A')}
- Price: ${int(meta.get('price',0)):,} | Type: {meta.get('type','N/A')}
- {int(meta.get('bedrooms',0))}BR / {meta.get('bathrooms',0)}BA | {int(meta.get('sqft',0)):,} sqft
- Neighborhood: {meta.get('neighborhood','N/A')} | School District: {meta.get('school_district','N/A')}
- HOA: ${int(meta.get('hoa_monthly',0))}/mo | Tax: ${int(meta.get('property_tax_annual',0)):,}/yr
- Days on Market: {meta.get('days_on_market',0)} | Year Built: {meta.get('year_built','N/A')}
- Status: {meta.get('status','Active')}"""

        # Memory context
        memory_context = ""
        if memories:
            memory_context = f"\n\nPAST INTERACTION MEMORY:\n" + "\n".join(memories[-2:])

        # Lead profile
        lead_context = f"""
LEAD PROFILE:
- Name: {lead.get('name', 'Prospect')}
- Intent: {lead.get('intent', 'Unknown')}
- Location: {lead.get('location', 'Not specified')}
- Budget: ${lead.get('budget_min', 0):,} - ${lead.get('budget_max', 0):,}
- Bedrooms: {lead.get('bedrooms', 'Not specified')} | Timeline: {lead.get('timeline', 'Not specified')}
- Financing: {lead.get('financing', 'Unknown')} | Motivation: {lead.get('motivation', 'Unknown')}
- Urgency: {lead.get('urgency', 'LOW')} | Score: {lead.get('lead_score', 0)}/100"""

        # Objections
        objection_context = ""
        objections = qualification.get("objections", [])
        if objections:
            objection_context = f"\n\nOBJECTIONS TO ADDRESS: {', '.join(objections)}"

        # Regeneration feedback
        regen_context = ""
        if previous_attempt and eval_feedback:
            regen_context = f"""
PREVIOUS RESPONSE WAS REJECTED (confidence too low).
Previous attempt: "{previous_attempt}"
Evaluator feedback: "{eval_feedback}"
Please improve based on this feedback."""

        system = self.SYSTEM_TEMPLATE.format(
            stage=stage,
            score=lead.get("lead_score", 0)
        )

        stage_instruction = self.STAGE_INSTRUCTIONS.get(stage, self.STAGE_INSTRUCTIONS["CONVERSATION"])

        # Build conversation history for chat API
        messages = list(history[-12:])  # Last 6 turns

        # Assemble the full user prompt, including optional property_context
        user_prompt = f"""{lead_context}{prop_context}{memory_context}{objection_context}{regen_context}{property_context or ''}

STAGE INSTRUCTION: {stage_instruction}

Respond to this message naturally as Alex the real estate agent:
Lead says: "{user_message}"

Remember: 
- {stage_instruction}
- Do NOT start with "Certainly!", "Of course!", "Great question!" or similar filler phrases.
- Keep response focused and actionable."""

        messages.append({"role": "user", "content": user_prompt})

        response = await ollama.chat(
            messages=messages,
            system=system,
            temperature=0.72,
            max_tokens=200,          # shorter for speed
        )

        if not response or len(response.strip()) < 10:
            response = self._fallback_response(stage, lead.get("name", "there"))

        return response.strip()

    def _fallback_response(self, stage: str, name: str) -> str:
        fallbacks = {
            "INTAKE": f"Hi {name}! I'm Alex from Premier Realty. I'd love to help you with your real estate goals. Are you looking to buy, sell, or rent a property?",
            "QUALIFY": f"Thanks for reaching out! To find you the best options, could you tell me which area you're interested in and your approximate budget range?",
            "CONVERSATION": f"Based on what you've shared, I think I can find some great options for you. Let me pull up some properties that match your criteria — what features are most important to you?",
            "BOOKING": f"You sound like a great fit for some of our listings! I'd love to set up a viewing. Are you available this week or next weekend?",
            "NURTURE": f"I completely understand — buying a home is a big decision. No pressure at all. I'm here whenever you're ready, and I'm happy to share some market insights in the meantime.",
        }
        return fallbacks.get(stage, fallbacks["INTAKE"])