"""GPT-4o compliance detection engine — shared by both modes."""

from __future__ import annotations

import json
import logging
from collections import deque

from openai import AsyncOpenAI

from app.config import settings
from app.models.schemas import ComplianceResult

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a financial marketing compliance monitor. Analyse the agent's speech \
transcript and identify violations of marketing regulations.

Violation categories:
- MISLEAD: Exaggerated returns or hidden risks (e.g. "guaranteed profits", "100% safe")
- PRESSURE: High-pressure or urgency tactics (e.g. "today only, last chance")
- UNSUITABLE: Pushing high-risk products without suitability check
- PRIVACY: Improper use of personal data (e.g. "I can see your account balance")
- FALSE_AUTH: Fake regulatory endorsement (e.g. "approved by the central bank")
- GIFT_BRIBE: Inducements or kickbacks (e.g. "buy now and I'll throw in a gift card")
- UNAUTH_PROD: Promoting unapproved products (e.g. "this isn't on the shelf yet, but just between us…")

Severity levels:
- HIGH: Direct regulatory breach, potential customer harm
- MEDIUM: Borderline language that could mislead
- LOW: Minor phrasing issues, worth flagging

Respond with JSON only. Schema:
{
  "violations": [
    {"category": "<CODE>", "severity": "HIGH|MEDIUM|LOW", "quote": "<exact words>", "reason": "<short explanation>"}
  ],
  "clean": true|false
}

If there are no violations, return {"violations": [], "clean": true}.
Do NOT wrap the JSON in markdown code fences.\
"""

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


class ComplianceEngine:
    """Keeps a rolling window of recent turns and checks each new one."""

    def __init__(self) -> None:
        self._history: deque[str] = deque(maxlen=settings.context_turns)

    async def check(self, transcript: str) -> ComplianceResult:
        self._history.append(transcript)

        context_block = "\n".join(
            f"[Turn {i + 1}] {t}" for i, t in enumerate(self._history)
        )

        user_message = (
            "Here are the most recent agent speech turns. "
            "Analyse the LATEST turn for compliance violations. "
            "Use prior turns only for context.\n\n"
            f"{context_block}"
        )

        client = _get_client()
        try:
            resp = await client.chat.completions.create(
                model=settings.compliance_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0,
                timeout=3.0,
            )
            raw = resp.choices[0].message.content or "{}"
            result = ComplianceResult.model_validate(json.loads(raw))
        except json.JSONDecodeError:
            logger.error("GPT-4o returned invalid JSON — treating as clean")
            result = ComplianceResult()
        except Exception:
            logger.exception("Compliance check failed — treating as clean")
            result = ComplianceResult()

        return result
