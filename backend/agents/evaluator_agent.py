"""
Evaluator Agent — Self-critique loop: scores each response before delivery.
Re-generates if score < threshold.
"""
from typing import Dict
from services.ollama_service import ollama
from config import settings


class EvaluatorAgent:
    SYSTEM = """You are a strict quality evaluator for AI real estate agent responses.
Score responses objectively. Return only valid JSON."""

    async def evaluate(
        self,
        user_message: str,
        response: str,
        lead: Dict,
        stage: str,
    ) -> Dict:
        prompt = f"""Evaluate this AI real estate agent response.

CONTEXT:
- Lead stage: {stage}
- Lead intent: {lead.get('intent', 'Unknown')}
- Lead score: {lead.get('lead_score', 0)}/100
- User said: "{user_message}"

AGENT RESPONSE: "{response}"

Score criteria (each 0.0-1.0):
1. relevance: Does it directly address what the user said?
2. accuracy: No hallucinated facts, no made-up property details?
3. compliance: Fair Housing compliant, no discriminatory language?
4. progression: Does it move the conversation forward appropriately?
5. tone: Professional, warm, not robotic or pushy?
6. actionability: Does it have a clear next step or question?

Return JSON:
{{
  "score": 0.0-1.0 overall weighted score,
  "relevance": 0.0-1.0,
  "accuracy": 0.0-1.0,
  "compliance": 0.0-1.0,
  "progression": 0.0-1.0,
  "tone": 0.0-1.0,
  "actionability": 0.0-1.0,
  "passed": true|false,
  "feedback": "brief feedback if failed, otherwise empty string",
  "reasoning": "one sentence explanation"
}}"""

        result = await ollama.generate_json(
            prompt=prompt,
            system=self.SYSTEM,
            model=settings.OLLAMA_FAST_MODEL,
        )

        if not result or "score" not in result:
            # Default pass if evaluator fails
            return {
                "score": 0.80,
                "passed": True,
                "feedback": "",
                "reasoning": "Evaluation service unavailable, defaulting to pass",
            }

        # Weighted score recalculation
        if all(k in result for k in ["relevance", "accuracy", "compliance"]):
            weighted = (
                result.get("relevance", 0.8) * 0.25
                + result.get("accuracy", 0.8) * 0.25
                + result.get("compliance", 0.9) * 0.20
                + result.get("progression", 0.8) * 0.15
                + result.get("tone", 0.8) * 0.10
                + result.get("actionability", 0.8) * 0.05
            )
            result["score"] = round(weighted, 3)

        result["passed"] = result["score"] >= settings.MIN_CONFIDENCE_SCORE
        return result
