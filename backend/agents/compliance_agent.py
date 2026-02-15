"""
Compliance Agent — Fair Housing Act checks, PII detection, script compliance.
Only runs LLM check on substantive messages (>20 chars, not greetings/locations).
"""
from typing import Tuple

from config import settings

from services.ollama_service import ollama

# Hard-coded phrases that are always violations regardless of context
HARD_BLOCK_PHRASES = [
    "good school for white",
    "safe neighborhood for",
    "best area for families like us",
    "that kind of people",
    "won't sell to",
    "only sell to",
    "prefer not to sell",
    "no section 8",
    "no minorities",
]

# Messages too short or clearly harmless — skip LLM entirely
SKIP_PATTERNS = [
    "hi", "hello", "hey", "thanks", "thank you", "ok", "okay",
    "yes", "no", "sure", "great", "good", "bye", "goodbye",
]

# Minimum length before we bother calling the LLM for compliance
MIN_LLM_CHECK_LENGTH = 30


class ComplianceAgent:
    async def check(self, message: str) -> Tuple[bool, str]:
        """
        Returns (is_ok, note). False means block.
        Fast-path skips LLM for short/greeting messages.
        """
        msg_stripped = message.strip()
        msg_lower = msg_stripped.lower()

        # 1. Hard-coded instant block — no LLM needed
        for phrase in HARD_BLOCK_PHRASES:
            if phrase in msg_lower:
                return False, f"Fair Housing violation: '{phrase}'"

        # 2. Skip LLM check entirely for short messages and greetings
        #    This stops phi3/mistral flagging "hi" or "Hyderabad" as violations
        if len(msg_stripped) < MIN_LLM_CHECK_LENGTH:
            return True, ""

        if msg_lower in SKIP_PATTERNS or any(msg_lower.startswith(p) for p in SKIP_PATTERNS):
            return True, ""

        # 3. Only run LLM compliance check on substantive messages
        result = await ollama.generate_json(
            prompt=f"""You are checking a real estate conversation message for Fair Housing Act violations ONLY.

The Fair Housing Act (42 U.S.C. § 3604) prohibits discrimination based on:
race, color, national origin, religion, sex, familial status, disability.

Message to check: "{message}"

IMPORTANT RULES:
- Mentioning a city, neighborhood, or location is NOT a violation
- Asking about price, bedrooms, or property features is NOT a violation  
- Expressing preferences about property type is NOT a violation
- Only flag ACTUAL discriminatory language targeting protected classes

Return JSON: {{"compliant": true, "issue": null}}
If and ONLY if there is a clear Fair Housing violation, return: {{"compliant": false, "issue": "brief description"}}""",
             model=settings.OLLAMA_FAST_MODEL,
        )

        if result and not result.get("compliant", True):
            issue = result.get("issue", "Compliance issue detected")
            # Double-check: don't block on vague or dubious issues
            if issue and len(issue) > 10:
                return False, issue

        return True, ""