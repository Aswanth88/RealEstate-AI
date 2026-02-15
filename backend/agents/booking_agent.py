"""
Booking Agent — autonomous appointment proposal, confirmation, and rescheduling.
Uses real database for slot tracking instead of pure in-memory mock data.
Now also notifies property owners when a viewing is booked.
"""
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from loguru import logger

from services.ollama_service import ollama
from database import (
    create_appointment, update_appointment, get_lead_appointments,
    get_all_appointments, get_property, get_user
)
from config import settings

# Optional email service – if not configured, fallback to mock
try:
    from services.communications import send_email
except ImportError:
    async def send_email(to_email: str, subject: str, content: str):
        logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject} | Body: {content[:100]}...")

BOOKING_TRIGGERS = [
    "schedule", "book", "appointment", "viewing", "tour", "visit",
    "see the property", "show me", "can we meet", "available", "when can i",
    "set up a time", "come by", "walk through", "open house",
]

RESCHEDULE_TRIGGERS = [
    "reschedule", "change", "move the appointment", "different time",
    "can't make it", "cancel", "postpone", "something came up",
]


def get_available_slots(exclude_booked: bool = True) -> List[Dict]:
    """
    Generate available appointment slots for the next 14 days.
    Excludes slots already booked in the database.
    """
    now = datetime.utcnow()
    slots = []

    # Build candidate slots
    for day_offset in range(1, 15):
        slot_date = now + timedelta(days=day_offset)
        if slot_date.weekday() < 5:  # Mon-Fri
            hours = [9, 11, 14, 16]
        else:  # Sat-Sun
            hours = [10, 12, 14]

        for hour in hours:
            dt = slot_date.replace(hour=hour, minute=0, second=0, microsecond=0)
            slots.append({
                "datetime": dt.isoformat(),
                "display": dt.strftime("%A, %B %d at %I:%M %p"),
                "duration_minutes": 60,
            })

    if not exclude_booked:
        return slots[:10]

    # Filter out already-booked slots by checking DB
    try:
        existing_appts = get_all_appointments()
        booked_times = set()
        for appt in existing_appts:
            if appt.get("status") in ("CONFIRMED", "PENDING") and appt.get("scheduled_at"):
                # Block the slot and 1hr window around it
                try:
                    booked_dt = datetime.fromisoformat(appt["scheduled_at"])
                    booked_times.add(booked_dt.replace(minute=0, second=0, microsecond=0).isoformat())
                except ValueError:
                    pass

        available = [s for s in slots if s["datetime"][:16] not in {bt[:16] for bt in booked_times}]
        return available[:10]
    except Exception as e:
        logger.warning(f"Could not check booked slots: {e}")
        return slots[:10]


class BookingAgent:
    async def attempt_booking(
        self,
        user_message: str,
        lead: Dict,
        lead_id: str,
        response_text: str,
        session: Dict,
        property_id: Optional[str] = None,   # <-- new parameter for property context
    ) -> Optional[Dict]:
        """Detect booking intent and create appointment. Notifies owner if property_id is provided."""
        msg_lower = user_message.lower()

        # Check for reschedule intent first
        if any(t in msg_lower for t in RESCHEDULE_TRIGGERS):
            return await self._handle_reschedule(user_message, lead, lead_id, session)

        # Check for booking intent
        if not any(t in msg_lower for t in BOOKING_TRIGGERS):
            if not any(t in response_text.lower() for t in ["schedule", "viewing", "appointment"]):
                return None

        # Check if we already have a confirmed appointment for this session
        existing = get_lead_appointments(lead_id)
        if existing and any(a["status"] == "CONFIRMED" for a in existing):
            return None  # Already booked, skip

        # Extract preferred time from message
        preferred_slot = await self._extract_preferred_time(user_message, lead)
        slots = get_available_slots(exclude_booked=True)

        if not slots:
            # All slots somehow full — extend range
            slots = get_available_slots(exclude_booked=False)

        if preferred_slot:
            best_slot = preferred_slot
        else:
            best_slot = slots[0] if slots else {
                "datetime": (datetime.utcnow() + timedelta(days=2)).replace(hour=14, minute=0, second=0, microsecond=0).isoformat(),
                "display": "in 2 days at 2:00 PM",
                "duration_minutes": 60,
            }

        # Determine property address from session context
        property_address = session.get("target_property", "")
        if not property_address and lead.get("location"):
            property_address = f"Properties in {lead.get('location')} per your criteria"

        # Create appointment in DB
        appt_data = {
            "title": f"Property Viewing — {lead.get('name', 'Prospect')}",
            "scheduled_at": best_slot["datetime"],
            "duration_minutes": best_slot.get("duration_minutes", 60),
            "location": lead.get("location", "To be confirmed"),
            "property_address": property_address,
            "status": "CONFIRMED",
            "notes": (
                f"Budget: ${lead.get('budget_max', 0):,} | "
                f"Intent: {lead.get('intent', '')} | "
                f"Bedrooms: {lead.get('bedrooms', 'TBD')} | "
                f"Financing: {lead.get('financing', 'TBD')}"
            ),
        }

        appt_id = create_appointment(lead_id, appt_data)
        appt_data["id"] = appt_id
        appt_data["display"] = best_slot.get("display", best_slot["datetime"][:16])

        logger.info(f"Appointment created: {appt_id} for lead {lead_id} at {best_slot['display']}")

        # ─── Notify property owner if this appointment is for a specific property ───
        if property_id:
            prop = get_property(property_id)
            if prop and prop.get("owner_id"):
                owner = get_user(prop["owner_id"])
                if owner and owner.get("email"):
                    send_email(
                        to_email=owner["email"],
                        subject="New viewing scheduled for your property",
                        content=f"""
A viewing has been scheduled for your property:

Property: {prop['address']}
Date: {best_slot['display']}
Lead: {lead.get('name', 'Unknown')} – {lead.get('phone', 'No phone')} {lead.get('email', '')}

You can view appointment details in the CRM.
                        """
                    )
                    logger.info(f"Owner {owner['email']} notified about viewing for property {property_id}")
        else:
            logger.debug("No property_id provided, skipping owner notification.")

        return appt_data

    async def inject_confirmation(
        self, response_text: str, appointment: Dict, lead: Dict
    ) -> str:
        """Append appointment confirmation to response"""
        display_time = appointment.get("display", appointment.get("scheduled_at", "")[:16])
        confirmation = (
            f"\n\n✅ **Appointment Confirmed!** I've scheduled your property viewing for "
            f"**{display_time}** (1 hour). "
            f"You'll receive a confirmation shortly. "
            f"Is there anything specific you'd like to focus on during the tour — "
            f"storage, natural light, neighborhood walk, anything?"
        )
        return response_text + confirmation

    async def _extract_preferred_time(
        self, message: str, lead: Dict
    ) -> Optional[Dict]:
        """Use LLM to extract a specific time mention from user message"""
        slots = get_available_slots(exclude_booked=True)
        if not slots:
            return None

        slots_text = "\n".join(f"- {s['display']}: {s['datetime']}" for s in slots[:6])

        result = await ollama.generate_json(
            prompt=f"""The user said: "{message}"

Available appointment slots:
{slots_text}

If the user mentioned a specific day/time preference, match it to the nearest available slot.
If no preference mentioned, return null.

Return JSON only:
{{
  "matched": true|false,
  "datetime": null or "ISO datetime string from the slots list above",
  "display": null or "display string from the slots list above"
}}""",
            model=settings.OLLAMA_FAST_MODEL
        )

        if result and result.get("matched") and result.get("datetime"):
            return {
                "datetime": result["datetime"],
                "display": result.get("display", result["datetime"][:16]),
            }
        return None

    async def _handle_reschedule(
        self, message: str, lead: Dict, lead_id: str, session: Dict
    ) -> Optional[Dict]:
        """Handle appointment reschedule request"""
        appointments = get_lead_appointments(lead_id)
        confirmed = [a for a in appointments if a["status"] == "CONFIRMED"]
        if not confirmed:
            return None

        old_appt = confirmed[-1]
        slots = get_available_slots(exclude_booked=True)

        # Try to pick a slot different from the current one
        current_dt = old_appt.get("scheduled_at", "")
        candidate_slots = [s for s in slots if s["datetime"] != current_dt]
        new_slot = candidate_slots[0] if candidate_slots else (slots[0] if slots else None)

        if not new_slot:
            return None

        # Mark old appointment as rescheduled
        update_appointment(old_appt["id"], {
            "status": "RESCHEDULED",
            "notes": (old_appt.get("notes", "") + f" | Rescheduled on {datetime.utcnow().strftime('%Y-%m-%d')}").strip(),
        })

        # Create new appointment
        new_appt_data = {
            "title": old_appt.get("title", "Property Viewing"),
            "scheduled_at": new_slot["datetime"],
            "duration_minutes": 60,
            "location": old_appt.get("location", ""),
            "property_address": old_appt.get("property_address", ""),
            "status": "CONFIRMED",
            "notes": f"Rescheduled from {old_appt.get('scheduled_at', '')[:10]}",
        }
        new_id = create_appointment(lead_id, new_appt_data)
        new_appt_data["id"] = new_id
        new_appt_data["display"] = new_slot["display"]
        new_appt_data["rescheduled"] = True

        logger.info(f"Appointment rescheduled for lead {lead_id}: {new_slot['display']}")
        return new_appt_data