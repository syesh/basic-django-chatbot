from threading import Lock
from typing import Optional

TICKETS: list[dict] = []
_lock = Lock()
_next_id = 1001

PRIORITY_BY_SENTIMENT = {
    "ANGRY": "HIGH",
    "NEGATIVE": "MEDIUM",
    "NEUTRAL": "LOW",
    "POSITIVE": "LOW",
}


def reset_tickets() -> None:
    """Used by tests to restore a clean in-memory store."""
    global _next_id
    with _lock:
        TICKETS.clear()
        _next_id = 1001


def get_all_tickets() -> list[dict]:
    with _lock:
        return [dict(ticket) for ticket in TICKETS]


def create_ticket(
    *,
    order_id: Optional[str],
    issue_type: str,
    description: str,
    sentiment: str,
) -> dict:
    global _next_id
    with _lock:
        ticket_id = f"TKT-{_next_id}"
        _next_id += 1
        ticket = {
            "ticket_id": ticket_id,
            "order_id": order_id,
            "issue_type": issue_type,
            "description": description,
            "sentiment": sentiment,
            "priority": PRIORITY_BY_SENTIMENT.get(sentiment, "LOW"),
            "status": "OPEN",
        }
        TICKETS.append(ticket)
        return ticket
