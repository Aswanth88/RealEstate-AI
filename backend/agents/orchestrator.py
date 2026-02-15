"""
Agent Orchestrator — Multi-agent loop with parallel execution for speed.
Optimizations:
  - Combined intake + qualifier into one LLM call (halves calls)
  - Fixed type conversion for numeric fields
  - Added property context injection and owner notifications
  - Added call insights generation for recorded calls
  - Added handoff detection for "talk to human" requests
"""
import asyncio
from datetime import datetime
from typing import Dict, Optional, Any
from loguru import logger

from config import settings
from database import (
    create_lead, get_lead, update_lead, create_conversation,
    update_conversation, get_conversation, create_appointment,
    log_audit, create_campaign, get_property, get_user,
)
from services.ollama_service import ollama
from services.vector_store import vector_store
from services.connection_manager import ConnectionManager
from agents.intake_agent import IntakeAgent
from agents.qualifier_agent import QualifierAgent
from agents.conversation_agent import ConversationAgent
from agents.booking_agent import BookingAgent
from agents.evaluator_agent import EvaluatorAgent
from agents.outbound_agent import OutboundAgent
from agents.compliance_agent import ComplianceAgent


class AgentOrchestrator:
    def __init__(self):
        self.intake = IntakeAgent()
        self.qualifier = QualifierAgent()
        self.conversation = ConversationAgent()
        self.booking = BookingAgent()
        self.evaluator = EvaluatorAgent()
        self.outbound = OutboundAgent()
        self.compliance = ComplianceAgent()
        self._sessions: Dict[str, Dict] = {}

    async def initialize(self):
        ollama_ok = await ollama.check_health()
        if not ollama_ok:
            logger.warning("Ollama not reachable at startup — will retry on first request")
        else:
            logger.info("Ollama is online")
        logger.info("Orchestrator ready")

    async def check_ollama(self) -> bool:
        return await ollama.check_health()

    async def start_conversation(
        self,
        lead_id: str,
        channel: str,
        lead_name: str,
        property_id: Optional[str] = None,
        websocket=None,
        manager: Optional[ConnectionManager] = None,
    ) -> str:
        lead = get_lead(lead_id)
        if not lead:
            lead_id = create_lead({"name": lead_name, "channel": channel})
            lead = get_lead(lead_id)

        conv_id = create_conversation(lead_id, channel)

        self._sessions[lead_id] = {
            "conv_id": conv_id,
            "history": [],
            "stage": "INTAKE",
            "turn_count": 0,
            "lead": lead,
            "nurture_scheduled": False,
            "property_id": property_id,
        }

        log_audit({
            "lead_id": lead_id,
            "conversation_id": conv_id,
            "action": "CONVERSATION_START",
            "agent_name": "Orchestrator",
            "input_summary": f"Channel: {channel}, property: {property_id}",
            "output_summary": "Session started",
            "model_used": settings.OLLAMA_MAIN_MODEL,
            "confidence_score": 1.0,
        })

        return conv_id

    async def _intake_and_qualify(self, user_message: str, lead: Dict, history: list) -> tuple:
        """Combine intake and qualification into a single LLM call."""
        history_text = "\n".join(
            f"{'User' if m['role']=='user' else 'Agent'}: {m['content']}"
            for m in history[-6:]
        ) if history else "No prior conversation."

        prompt = f"""Extract lead info AND qualify the lead in one JSON response.

LEAD PROFILE:
- Name: {lead.get('name', 'Unknown')}
- Intent: {lead.get('intent', '')}
- Location: {lead.get('location', '')}
- Budget: ${lead.get('budget_min',0):,} - ${lead.get('budget_max',0):,}
- Bedrooms: {lead.get('bedrooms','')}
- Timeline: {lead.get('timeline','')}

HISTORY:
{history_text}

USER MESSAGE: "{user_message}"

Return JSON with two top-level keys:
1. "intake": {{ name, phone, email, intent, location, budget_min, budget_max, bedrooms, timeline, motivation, financing, ... }} (use null for missing)
2. "qualification": {{
       "lead_score": 0-100,
       "urgency": "LOW|MEDIUM|HIGH|IMMEDIATE",
       "readiness": "COLD|WARM|HOT|READY_TO_BUY",
       "objections": [...],
       "buying_signals": [...],
       "risk_factors": [...],
       "sentiment": "POSITIVE|NEUTRAL|NEGATIVE",
       "next_action": "string",
       "qualification_notes": "string"
   }}"""

        result = await ollama.generate_json(prompt, model=settings.OLLAMA_FAST_MODEL)
        intake = result.get("intake", {})
        qualification = result.get("qualification", {})
        return intake, qualification

    async def process_message(
        self,
        lead_id: str,
        conv_id: str,
        user_message: str,
        channel: str = "chat",
        websocket=None,
        manager: Optional[ConnectionManager] = None,
    ) -> Dict[str, Any]:
        session = self._sessions.get(lead_id, {
            "conv_id": conv_id,
            "history": [],
            "stage": "INTAKE",
            "turn_count": 0,
            "lead": get_lead(lead_id) or {},
            "nurture_scheduled": False,
            "property_id": None,
        })
        self._sessions[lead_id] = session
        session["turn_count"] += 1
        lead = get_lead(lead_id) or session["lead"]

        # ── Handoff detection ───────────────────────────────────────────
        HANDOFF_TRIGGERS = ["talk to a human", "speak to an agent", "real person", "human agent", "talk to someone"]
        msg_lower = user_message.lower()
        if any(trigger in msg_lower for trigger in HANDOFF_TRIGGERS):
            response = "I understand you'd like to speak with a human agent. I'll transfer you now. One of our team members will be with you shortly. In the meantime, feel free to ask me any questions!"
            session["handoff"] = True
            session["history"].append({"role": "user", "content": user_message})
            session["history"].append({"role": "assistant", "content": response})
            return {
                "response": response,
                "confidence": 1.0,
                "agent_stage": "HANDOFF",
                "lead_score": lead.get("lead_score", 0),
                "lead_status": lead.get("status", "NEW"),
                "next_action": "Awaiting human agent",
                "crm_updated": False,
                "appointment": None,
                "properties_shown": 0,
                "qualification": {},
            }

        # ── Compliance gate ─────────────────────────────────────────────
        compliance_ok, compliance_note = await self.compliance.check(user_message)
        if not compliance_ok:
            response = (
                "I want to make sure our conversation stays professional and "
                "compliant with Fair Housing guidelines. Let me help you find the "
                "right property based on your housing needs. "
                "What features are most important to you?"
            )
            session["history"].append({"role": "user", "content": user_message})
            session["history"].append({"role": "assistant", "content": response})
            return {
                "response": response,
                "confidence": 0.95,
                "agent_stage": "COMPLIANCE",
                "lead_score": lead.get("lead_score", 0),
                "lead_status": lead.get("status", "NEW"),
                "next_action": "Continue within compliance guidelines",
                "crm_updated": False,
                "appointment": None,
                "properties_shown": 0,
                "qualification": {},
            }

        # ── Combined intake + qualification ─────────────────────────────
        parsed, qualification = await self._intake_and_qualify(
            user_message, lead, session["history"]
        )

        # ── Update CRM ─────────────────────────────────────────────────
        crm_updates = self._build_crm_updates(lead, parsed, qualification)
        if crm_updates:
            update_lead(lead_id, crm_updates)
            lead = get_lead(lead_id)

        # ── Determine stage ────────────────────────────────────────────
        stage = self._determine_stage(lead, session, qualification)
        session["stage"] = stage

        # ── Property search + memory recall (parallel) ─────────────────
        properties = []
        memories = []
        if stage in ("CONVERSATION", "BOOKING") and lead.get("location"):
            budget_max = lead.get("budget_max") or 2_000_000
            bedrooms = lead.get("bedrooms") or 0
            query = f"{bedrooms}BR home in {lead.get('location', '')} under ${budget_max:,}"
            properties, memories = await asyncio.gather(
                vector_store.search_properties(
                    query,
                    n_results=3,
                    filters={"max_price": budget_max, "min_bedrooms": bedrooms},
                ),
                vector_store.recall_memory(lead_id, user_message, n=3),
            )
        else:
            memories = await vector_store.recall_memory(lead_id, user_message, n=3)

        # ── Build property context if a specific property is attached ──
        property_context = None
        if session.get("property_id"):
            prop = get_property(session["property_id"])
            if prop:
                property_context = (
                    f"\n\nThe lead is interested in this specific property:\n"
                    f"Address: {prop['address']}\n"
                    f"Price: ${prop['price']:,}\n"
                    f"Bedrooms: {prop['bedrooms']}\n"
                    f"Bathrooms: {prop['bathrooms']}\n"
                    f"Description: {prop['description']}"
                )
            else:
                # Fallback to vector store if not in DB
                props = await vector_store.search_properties(
                    f"property id {session['property_id']}", n_results=1
                )
                if props:
                    m = props[0]['metadata']
                    property_context = f"\n\nThe lead is interested in: {m.get('address', 'a property')}"

        # ── Generate response ──────────────────────────────────────────
        response_text = await self.conversation.respond(
            user_message=user_message,
            lead=lead,
            stage=stage,
            history=session["history"],
            properties=properties,
            memories=memories,
            qualification=qualification,
            property_context=property_context,
        )

        # ── Booking detection ──────────────────────────────────────────
        appointment = None
        if stage == "BOOKING" or self._wants_appointment(user_message, response_text):
            appointment = await self.booking.attempt_booking(
                user_message=user_message,
                lead=lead,
                lead_id=lead_id,
                response_text=response_text,
                session=session,
                property_id=session.get("property_id"),
            )
            if appointment:
                response_text = await self.booking.inject_confirmation(
                    response_text, appointment, lead
                )
                update_lead(lead_id, {
                    "next_action": f"Appointment confirmed: {appointment.get('scheduled_at', '')}",
                    "status": "APPOINTMENT_SET",
                })
                lead = get_lead(lead_id)

        # ── Fire-and-forget: memory and transcript ─────────────────────
        asyncio.create_task(vector_store.store_memory(
            lead_id=lead_id,
            turn_id=str(session["turn_count"]),
            text=f"User: {user_message}\nAgent: {response_text}",
            metadata={"stage": stage, "score": lead.get("lead_score", 0)},
        ))

        asyncio.create_task(self._update_transcript(
            conv_id=conv_id,
            session=dict(session),
            user_message=user_message,
            response_text=response_text,
            stage=stage,
            confidence=0.80,
            qualification=qualification,
        ))

        # ── Nurture scheduling ─────────────────────────────────────────
        if stage == "NURTURE" and not session.get("nurture_scheduled"):
            session["nurture_scheduled"] = True
            asyncio.create_task(self.outbound.schedule_nurture(lead_id, lead))

        # ── Update history ─────────────────────────────────────────────
        session["history"].append({"role": "user", "content": user_message})
        session["history"].append({"role": "assistant", "content": response_text})
        if len(session["history"]) > 40:
            session["history"] = session["history"][-40:]

        lead = get_lead(lead_id) or lead
        return {
            "response": response_text,
            "lead_score": lead.get("lead_score", 0),
            "lead_status": lead.get("status", "NEW"),
            "next_action": lead.get("next_action", ""),
            "crm_updated": bool(crm_updates),
            "appointment": appointment,
            "confidence": 0.80,
            "agent_stage": stage,
            "properties_shown": len(properties),
            "qualification": qualification,
        }

    async def end_conversation(self, lead_id: str, conv_id: str) -> Dict:
        session = self._sessions.get(lead_id, {})
        history = session.get("history", [])
        lead = get_lead(lead_id) or {}

        if not history:
            self._sessions.pop(lead_id, None)
            return {}

        conversation_text = "\n".join(
            f"{'Lead' if m['role'] == 'user' else 'Agent'}: {m['content']}"
            for m in history
        )

        summary_result = await self._generate_call_summary(conversation_text, lead)

        update_conversation(conv_id, {
            "ended_at": datetime.utcnow().isoformat(),
            "summary": summary_result.get("summary", ""),
            "action_items": summary_result.get("action_items", []),
            "insights": summary_result,
        })

        lead_updates = {
            "notes": (
                lead.get("notes", "") + "\n"
                f"[{datetime.utcnow().strftime('%Y-%m-%d')}] "
                f"{summary_result.get('summary', '')}"
            ).strip(),
            "next_action": summary_result.get("next_best_action", ""),
        }
        for field in ("competitor_mentions", "risk_flags", "objections"):
            if summary_result.get(field):
                lead_updates[field] = summary_result[field]

        update_lead(lead_id, lead_updates)
        self._sessions.pop(lead_id, None)

        log_audit({
            "lead_id": lead_id,
            "conversation_id": conv_id,
            "action": "CONVERSATION_END",
            "agent_name": "Orchestrator",
            "output_summary": summary_result.get("summary", "")[:400],
            "model_used": settings.OLLAMA_FAST_MODEL,
            "confidence_score": 1.0,
        })

        return summary_result

    async def generate_call_insights(self, transcript: str, lead_id: Optional[str] = None) -> Dict:
        """
        Generate call insights from a transcript and optionally store them for a lead.
        Used by the /api/call/analyze endpoint.
        """
        lead = get_lead(lead_id) if lead_id else {}
        summary_result = await self._generate_call_summary(transcript, lead)

        if lead_id:
            # Append to lead notes
            lead = get_lead(lead_id)
            notes = lead.get("notes", "") + f"\n[{datetime.utcnow().strftime('%Y-%m-%d')}] Call analysis: {summary_result.get('summary')}"
            update_lead(lead_id, {"notes": notes})

            # Create a conversation record for this call
            conv_id = create_conversation(lead_id, "call")
            update_conversation(conv_id, {
                "transcript": [{"user": transcript, "agent": ""}],
                "summary": summary_result.get("summary", ""),
                "action_items": summary_result.get("action_items", []),
                "insights": summary_result
            })

            # Helper to ensure all list elements are strings (hashable)
            def ensure_strings(lst):
                if not lst:
                    return []
                return [str(item) for item in lst]

            # Update lead with extracted data – safely combine and deduplicate
            if summary_result.get("objections"):
                current = lead.get("objections") or []
                combined = ensure_strings(current) + ensure_strings(summary_result["objections"])
                update_lead(lead_id, {"objections": list(set(combined))})

            if summary_result.get("competitor_mentions"):
                current = lead.get("competitor_mentions") or []
                combined = ensure_strings(current) + ensure_strings(summary_result["competitor_mentions"])
                update_lead(lead_id, {"competitor_mentions": list(set(combined))})

            if summary_result.get("risk_flags"):
                current = lead.get("risk_flags") or []
                combined = ensure_strings(current) + ensure_strings(summary_result["risk_flags"])
                update_lead(lead_id, {"risk_flags": list(set(combined))})

            if summary_result.get("next_best_action"):
                update_lead(lead_id, {"next_action": summary_result["next_best_action"]})

            logger.info(f"Call insights stored for lead {lead_id}")

        return summary_result

    async def _update_transcript(self, conv_id, session, user_message, response_text, stage, confidence, qualification):
        try:
            conv = get_conversation(conv_id) or {"transcript": [], "objections": []}
            transcript = conv.get("transcript", [])
            transcript.append({
                "turn": session["turn_count"],
                "timestamp": datetime.utcnow().isoformat(),
                "user": user_message,
                "agent": response_text,
                "stage": stage,
                "confidence": confidence,
            })
            update_conversation(conv_id, {
                "transcript": transcript,
                "sentiment": qualification.get("sentiment", "NEUTRAL"),
                "objections": list(set(
                    (conv.get("objections") or []) +
                    (qualification.get("objections") or [])
                )),
            })
        except Exception as e:
            logger.warning(f"Transcript update failed: {e}")

    def _build_crm_updates(self, lead, parsed, qualification):
        updates = {}

        def to_number(val):
            if isinstance(val, (int, float)):
                return val
            if isinstance(val, str):
                cleaned = val.replace('$', '').replace(',', '').strip()
                if cleaned.lower() in ('null', 'none', ''):
                    return None
                try:
                    if '.' in cleaned:
                        return float(cleaned)
                    else:
                        return int(cleaned)
                except (ValueError, TypeError):
                    return None
            return None

        # Text fields
        for field in ("intent", "location", "timeline", "motivation", "financing", "property_type"):
            val = parsed.get(field)
            if val and not lead.get(field):
                updates[field] = val

        # Numeric fields
        for field in ("budget_min", "budget_max", "bedrooms"):
            raw_val = parsed.get(field)
            if raw_val is not None:
                num_val = to_number(raw_val)
                if num_val is not None and num_val > 0 and not lead.get(field):
                    updates[field] = num_val

        # Contact fields
        for field in ("name", "phone", "email"):
            val = parsed.get(field)
            if val and (not lead.get(field) or lead.get(field) in ("Unknown", "", None)):
                updates[field] = val

        # --- Lead score: handle None safely ---
        new_score = qualification.get("lead_score")
        if new_score is None:
            new_score = 0
        elif isinstance(new_score, str):
            try:
                new_score = int(float(new_score))
            except:
                new_score = 0
        elif not isinstance(new_score, (int, float)):
            new_score = 0

        current_score = lead.get("lead_score")
        if current_score is None:
            current_score = 0

        if new_score > current_score:
            updates["lead_score"] = new_score

        if qualification.get("urgency"):
            updates["urgency"] = qualification["urgency"]

        # Status based on score
        score = updates.get("lead_score", lead.get("lead_score", 0))
        if score >= settings.LEAD_HOT_THRESHOLD:
            updates["status"] = "HOT"
        elif score >= settings.LEAD_WARM_THRESHOLD:
            updates["status"] = "WARM"
        elif lead.get("status") == "NEW":
            updates["status"] = "CONTACTED"

        if qualification.get("next_action"):
            updates["next_action"] = qualification["next_action"]

        new_obj = qualification.get("objections") or []
        if new_obj:
            existing = lead.get("objections") or []
            updates["objections"] = list(set(existing + new_obj))

        return updates

    def _determine_stage(self, lead, session, qualification):
        score = lead.get("lead_score", 0)
        turn = session.get("turn_count", 1)

        if turn <= 1:
            return "INTAKE"
        if not lead.get("intent") or not lead.get("location"):
            return "QUALIFY"
        if score >= 60 and not lead.get("budget_max"):
            return "QUALIFY"
        if score >= 60 and lead.get("location") and lead.get("budget_max"):
            return "BOOKING"
        if score >= 30:
            return "CONVERSATION"
        return "NURTURE"

    def _wants_appointment(self, user_msg, agent_response):
        triggers = [
            "schedule", "book", "appointment", "viewing", "tour", "visit",
            "show me", "see the property", "available", "set up a time",
            "come by", "walk through", "when can i", "can we meet",
        ]
        combined = (user_msg + " " + agent_response).lower()
        return any(t in combined for t in triggers)

    async def _generate_call_summary(self, conversation_text, lead):
        prompt = f"""Analyze this real estate sales conversation and extract insights.

CONVERSATION:
{conversation_text[:3000]}

LEAD PROFILE:
Name: {lead.get('name')} | Intent: {lead.get('intent')} | Score: {lead.get('lead_score')}

Return ONLY valid JSON with this exact structure:
{{
  "summary": "2-3 sentence summary",
  "sentiment": "POSITIVE|NEUTRAL|NEGATIVE",
  "objections": [...],
  "competitor_mentions": [...],
  "risk_flags": [...],
  "action_items": [...],
  "next_best_action": "...",
  "buying_signals": [...],
  "qualification_summary": "..."
}}"""

        result = await ollama.generate_json(prompt, model=settings.OLLAMA_FAST_MODEL)
        if not result:
            result = {
                "summary": "Conversation completed.",
                "sentiment": "NEUTRAL",
                "objections": [],
                "competitor_mentions": [],
                "risk_flags": [],
                "action_items": [],
                "next_best_action": "Follow up within 24 hours",
                "buying_signals": [],
                "qualification_summary": "Assessment pending",
            }
        return result