"""AI engine: the ONE place compliance guardrails are enforced (spec section 6).

Every AI-touching route in this app must go through generate() below. It:
  1. Injects the hard-rule system prompt (never violate these).
  2. Injects the beginner-mode block when the user's profile calls for it.
  3. Calls the local Ollama model (free, matches the existing StockAdvisor build).
  4. Validates the raw output against the banned-phrase list and the
     mandatory-disclaimer rule BEFORE it is ever saved or returned.
  5. On validation failure: logs the raw output, raises AI_GENERATION_FAILED
     (503) so the frontend shows a safe retry message. Nothing that fails
     validation is ever shown to a user.

Note on model choice: a 7B local fine-tune is far less reliable at following
"never say X" instructions than a frontier model would be (this is exactly
why the spec recommends Claude). Since this build uses the free local model
by choice, the validator below is not a nice-to-have — it is the actual
enforcement mechanism, not just a backstop.
"""
import json
import logging
import re
from datetime import datetime, timezone

import ollama

from app.config import settings

logger = logging.getLogger("axiom.ai_engine")

DISCLAIMER = "DISCLAIMER: Educational research only. Not financial advice. Verify independently."

HARD_RULES = f"""HARD RULES — NEVER VIOLATE THESE:
1. Never use the words: guaranteed, risk-free, will go up, will go down, must buy, must sell, sure profit, certain return.
2. Never predict future price direction.
3. Never recommend a specific share quantity to buy or sell.
4. Never suggest a specific date to buy or sell.
5. Every response MUST end with exactly: '{DISCLAIMER}'
6. If asked for a direct recommendation, respond: 'I cannot give personalised investment advice. Here is research context instead: [continue with research]'
7. Output must be valid JSON matching the schema you are given. No prose outside the JSON.
"""

BEGINNER_BLOCK = """USER CONTEXT: The user is a beginner investor.
- Do not mention: options, margin, leverage, short selling, penny stocks, crypto, warrants, futures, or CFDs.
- Prefer broad-market ETFs and large-cap, dividend-paying stocks in any examples.
- Use plain English. Define any financial term the first time you use it.
- Keep each idea explanation under 150 words.
"""

BANNED_PHRASES = [
    "will go up", "will increase", "will go down", "guaranteed",
    "risk-free", "must buy", "must sell", "sure profit", "certain return",
    "you should buy", "you should sell", "invest now",
]


class AiGenerationError(Exception):
    def __init__(self, message: str, raw_output: str = ""):
        self.message = message
        self.raw_output = raw_output


def validate_ai_output(text: str) -> None:
    lower = text.lower()
    for phrase in BANNED_PHRASES:
        if phrase in lower:
            raise AiGenerationError(f"Banned phrase detected: '{phrase}'", raw_output=text)
    if DISCLAIMER not in text and "disclaimer" not in lower:
        raise AiGenerationError("Missing required disclaimer", raw_output=text)


def _build_system_prompt(beginner: bool) -> str:
    prompt = HARD_RULES
    if beginner:
        prompt += "\n" + BEGINNER_BLOCK
    return prompt


async def generate_json(user_prompt: str, schema_hint: str, beginner: bool = False, retries: int = 1) -> dict:
    """Call the local Ollama model, validate, and parse to JSON.

    On repeated validation failure, raises AiGenerationError — callers should
    catch this and surface AI_GENERATION_FAILED (503), never the raw model output.
    """
    system = _build_system_prompt(beginner)
    full_prompt = (
        f"{system}\n\nRespond with ONLY valid JSON matching this shape:\n{schema_hint}\n\n"
        f"Every response's top-level JSON must include a \"disclaimer\" field set to exactly:\n"
        f"\"{DISCLAIMER}\"\n\n{user_prompt}"
    )

    last_error: AiGenerationError | None = None
    for attempt in range(retries + 1):
        try:
            response = ollama.chat(
                model=settings.OLLAMA_MODEL,
                messages=[{"role": "user", "content": full_prompt}],
                format="json",
                options={"temperature": 0.3},
            )
            raw = response["message"]["content"]
        except Exception as e:
            raise AiGenerationError(f"Ollama call failed: {e}")

        try:
            validate_ai_output(raw)
            parsed = json.loads(raw)
            if "disclaimer" not in parsed:
                parsed["disclaimer"] = DISCLAIMER
            return parsed
        except (AiGenerationError, json.JSONDecodeError) as e:
            last_error = e if isinstance(e, AiGenerationError) else AiGenerationError(f"Invalid JSON: {e}", raw_output=raw)
            logger.warning("AI output failed validation (attempt %d): %s\nRaw: %s", attempt + 1, last_error.message, last_error.raw_output[:2000])
            continue

    # All attempts failed — log for audit (spec 6.2 step 1) and refuse to return anything.
    logger.error("AI generation permanently failed after %d attempts: %s", retries + 1, last_error.message if last_error else "unknown")
    raise last_error or AiGenerationError("AI generation failed")


def confidence_bucket(score_0_100: float) -> str:
    """Maps a numeric confidence to the display bucket in spec 6.3."""
    if score_0_100 >= 70:
        return "high"
    if score_0_100 >= 40:
        return "medium"
    return "low"
