import re
from typing import Optional

from chatbot.services import coupon_service, order_service, ticket_service
from chatbot.services.sentiment_service import analyze_sentiment

ORDER_STATUS = "ORDER_STATUS"
COUPON = "COUPON"
COMPLAINT = "COMPLAINT"
DELIVERY_ISSUE = "DELIVERY_ISSUE"
ORDER_NOT_READY = "ORDER_NOT_READY"
GENERAL_QUERY = "GENERAL_QUERY"
UNKNOWN = "UNKNOWN"

TICKET_INTENTS = {COMPLAINT, DELIVERY_ISSUE, ORDER_NOT_READY}

ISSUE_TYPE_BY_INTENT = {
    DELIVERY_ISSUE: "DELIVERY_DELAY",
    ORDER_NOT_READY: "ORDER_NOT_READY",
    COMPLAINT: "COMPLAINT",
}

ISSUE_LABEL_BY_TYPE = {
    "DELIVERY_DELAY": "Delivery delay",
    "ORDER_NOT_READY": "Order preparation delay",
    "COMPLAINT": "Order complaint",
}

ORDER_STATUS_KEYWORDS = (
    "where is",
    "where's",
    "track",
    "status",
    "check my order",
    "check order",
    "check on my order",
    "check on order",
    "happening with",
    "order #",
    "order status",
    "order update",
)
COUPON_KEYWORDS = (
    "coupon",
    "coupons",
    "discount",
    "discounts",
    "offer",
    "offers",
    "promo",
    "promos",
    "voucher",
    "vouchers",
)
DELIVERY_KEYWORDS = (
    "late",
    "hasn't arrived",
    "hasnt arrived",
    "not arrived",
    "didn't arrive",
    "didnt arrive",
    "never arrived",
    "not delivered",
    "still waiting",
    "delayed",
    "food hasn't",
    "food hasnt",
    "taking too long",
    "taking so long",
)
NOT_READY_KEYWORDS = (
    "not ready",
    "still not ready",
    "hasn't prepared",
    "hasnt prepared",
    "haven't prepared",
    "havent prepared",
    "not prepared",
)
COMPLAINT_KEYWORDS = (
    "complain",
    "complaint",
    "hate",
    "terrible",
    "ridiculous",
    "worst",
    "angry",
    "unhappy",
    "problem with",
    "wrong",
    "missing",
    "issue with",
    "cold",
    "disappointing",
    "bad",
    "horrible",
    "spoiled",
    "spilled",
    "damaged",
    "stale",
    "inedible",
)
GENERAL_KEYWORDS = ("hello", "hi", "hey", "thanks", "thank you", "help")


def handle_message(message: str) -> dict:
    if message is None:
        cleaned = ""
    elif not isinstance(message, str):
        cleaned = str(message).strip()
    else:
        cleaned = message.strip()

    if not cleaned:
        return {
            "message": "Please enter a message so I can help you.",
            "intent": UNKNOWN,
            "sentiment": "NEUTRAL",
            "ticket_created": False,
        }

    sentiment_result = analyze_sentiment(cleaned)
    sentiment = sentiment_result["sentiment"]
    intent = detect_intent(cleaned)
    order_id = extract_order_id(cleaned)

    if intent == ORDER_STATUS:
        return _order_status_result(order_id, sentiment)

    if intent == COUPON:
        result = _response(coupon_service.format_coupons(), intent, sentiment, False)
        result["coupons"] = coupon_service.get_all_coupons()
        return result

    if intent in TICKET_INTENTS:
        return _issue_reply(cleaned, intent, sentiment, order_id)

    if intent == GENERAL_QUERY:
        return _response(
            "Hi! 👋 I can help with order tracking, coupons, and delivery issues. "
            'Try "Where is my order 123?" or "Do you have any coupons?"',
            intent,
            sentiment,
            False,
        )

    return _response(
        "I'm sorry, I didn't quite understand that.\n\n"
        "I can help you with:\n"
        "• Order tracking\n"
        "• Coupons and offers\n"
        "• Delivery issues\n"
        "• Order complaints",
        UNKNOWN,
        sentiment,
        False,
    )


def detect_intent(message: str) -> str:
    text = (message or "").strip().lower()

    # Direct order ID entry like "123", "#123"
    if re.fullmatch(r"#?\d{1,6}", text):
        return ORDER_STATUS

    if _contains_any(text, NOT_READY_KEYWORDS):
        return ORDER_NOT_READY
    if _contains_any(text, DELIVERY_KEYWORDS):
        return DELIVERY_ISSUE
    if _contains_any(text, COMPLAINT_KEYWORDS):
        return COMPLAINT
    if _contains_any(text, COUPON_KEYWORDS):
        return COUPON
    if _contains_any(text, ORDER_STATUS_KEYWORDS) or (
        ("order" in text or text.startswith("#")) and extract_order_id(message)
    ):
        return ORDER_STATUS
    if _contains_any(text, GENERAL_KEYWORDS):
        return GENERAL_QUERY
    return UNKNOWN


def extract_order_id(message: str) -> Optional[str]:
    raw = (message or "").strip()
    if not raw:
        return None

    # 1. Standalone order ID input: "123", "#123"
    standalone = re.fullmatch(r"#?(\d{1,6})", raw)
    if standalone:
        return standalone.group(1)

    # 2. Explicit patterns: "order 123", "order #123", "order id: 123", "order no. 123", "#123"
    explicit_match = re.search(
        r"(?:\border\s*(?:id|number|no\.?|num)?\s*[-:#]?\s*|#)\s*(\d{1,6})\b",
        raw,
        re.IGNORECASE,
    )
    if explicit_match:
        return explicit_match.group(1)

    # 3. Contextual queries: "track 123", "status of 123", "where is 123", "check 123"
    context_match = re.search(
        r"\b(?:track(?:ing)?|where\s*(?:is|\x27s)|status(?:\s+of)?|check)\s+(?:my\s+)?#?\s*(\d{1,6})\b",
        raw,
        re.IGNORECASE,
    )
    if context_match:
        return context_match.group(1)

    return None


def _order_status_result(order_id: Optional[str], sentiment: str) -> dict:
    if not order_id:
        return _response(
            "Sure! Please provide your order ID so I can check the status.\n"
            'For example: "Where is my order 123?"',
            ORDER_STATUS,
            sentiment,
            False,
        )

    clean_order_id = str(order_id).strip().lstrip("#").strip()
    order = order_service.get_order(clean_order_id)
    if not order:
        return _response(
            f"I couldn't find order #{clean_order_id}.\n\n"
            "Please check the order ID and try again.",
            ORDER_STATUS,
            sentiment,
            False,
        )

    result = _response(
        order_service.format_order(clean_order_id, order),
        ORDER_STATUS,
        sentiment,
        False,
    )
    result["order"] = {
        "order_id": clean_order_id,
        "status": order["status"],
        "restaurant": order["restaurant"],
        "items": list(order["items"]),
        "estimated_delivery": order["estimated_delivery"],
    }
    return result


def _issue_reply(message: str, intent: str, sentiment: str, order_id: Optional[str]) -> dict:
    issue_type = ISSUE_TYPE_BY_INTENT[intent]
    clean_order_id = str(order_id).strip().lstrip("#").strip() if order_id else None
    ticket = ticket_service.create_ticket(
        order_id=clean_order_id,
        issue_type=issue_type,
        description=message,
        sentiment=sentiment,
    )
    issue_label = ISSUE_LABEL_BY_TYPE[issue_type]
    apology = _apology(sentiment, intent)
    order_line = f"Order: #{clean_order_id}\n" if clean_order_id else ""
    reply = (
        f"{apology}\n\n"
        "I've created a support ticket for you.\n\n"
        f"Ticket ID: {ticket['ticket_id']}\n"
        f"Issue: {issue_label}\n"
        f"{order_line}"
        f"Priority: {ticket['priority']}\n"
        f"Status: Open\n\n"
        "Our support team will look into this."
    )
    return {
        "message": reply,
        "intent": intent,
        "sentiment": sentiment,
        "ticket_created": True,
        "ticket_id": ticket["ticket_id"],
        "ticket": {
            "ticket_id": ticket["ticket_id"],
            "order_id": ticket["order_id"],
            "issue_type": ticket["issue_type"],
            "sentiment": ticket["sentiment"],
            "priority": ticket["priority"],
            "status": ticket["status"],
        },
    }


def _apology(sentiment: str, intent: str) -> str:
    if sentiment == "ANGRY":
        if intent == DELIVERY_ISSUE:
            return (
                "I'm really sorry about this. I understand how frustrating "
                "it is to wait for an order that hasn't arrived."
            )
        return "I'm really sorry about this. I understand how frustrating that can be."
    if intent == ORDER_NOT_READY:
        return "I'm sorry about the wait."
    if intent == DELIVERY_ISSUE:
        return "I'm sorry about the delay. I understand how frustrating that can be."
    return "I'm sorry you had this experience. We'll help get this sorted."


def _response(message: str, intent: str, sentiment: str, ticket_created: bool) -> dict:
    return {
        "message": message,
        "intent": intent,
        "sentiment": sentiment,
        "ticket_created": ticket_created,
    }


def _contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    for kw in keywords:
        pattern = (r"\b" if kw[0].isalnum() else "") + re.escape(kw) + (r"(?:s|es)?\b" if kw[-1].isalnum() else "")
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False
