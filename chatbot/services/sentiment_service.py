import json
import logging
import re
from typing import Optional

import requests
from django.conf import settings

logger = logging.getLogger("chatbot")

ALLOWED_SENTIMENTS = {"POSITIVE", "NEUTRAL", "NEGATIVE", "ANGRY"}
FALLBACK_SENTIMENT = "NEUTRAL"

SENTIMENT_PROMPT = """You are a sentiment classifier for a food-delivery customer support chatbot.
Classify the customer's message into exactly one of: POSITIVE, NEUTRAL, NEGATIVE, ANGRY.

Return JSON only, with no extra text:
{{"sentiment": "ANGRY", "confidence": 0.94}}

Customer message:
{message}
"""


def analyze_sentiment(message: str) -> dict:
    """Return sentiment using the NVIDIA API, or NEUTRAL if unavailable."""
    api_key = getattr(settings, "NVIDIA_API_KEY", "") or ""
    if not api_key.strip():
        logger.warning("Sentiment analysis unavailable. NVIDIA_API_KEY is not set.")
        return {"sentiment": FALLBACK_SENTIMENT, "confidence": 0.0}

    try:
        response = requests.post(
            settings.NVIDIA_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "model": settings.NVIDIA_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": SENTIMENT_PROMPT.format(message=message),
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 80,
            },
            timeout=8,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = _parse_sentiment_payload(content)
        if parsed:
            return parsed
        logger.warning("Sentiment analysis unavailable. Invalid AI response: %s", content)
    except Exception as exc:
        logger.warning("Sentiment analysis unavailable: %s", exc)

    return {"sentiment": FALLBACK_SENTIMENT, "confidence": 0.0}


def _parse_sentiment_payload(content: str) -> Optional[dict]:
    # Match JSON object in response, handling code blocks or surrounding text
    match = re.search(r"\{[^{}]*\}", content, re.DOTALL)
    if not match:
        match = re.search(r"\{.*\}", content, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None

    sentiment = str(data.get("sentiment", "")).upper()
    if sentiment not in ALLOWED_SENTIMENTS:
        return None

    try:
        confidence = float(data.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0

    return {"sentiment": sentiment, "confidence": confidence}
