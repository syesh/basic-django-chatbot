from typing import Optional

from chatbot.data.orders import ORDERS


def get_all_orders() -> dict:
    return ORDERS


def get_order(order_id: str) -> Optional[dict]:
    if not order_id:
        return None
    cleaned = str(order_id).strip().lstrip("#")
    return ORDERS.get(cleaned)


def format_order(order_id: str, order: dict) -> str:
    items = ", ".join(order["items"])
    return (
        f"Your order #{order_id} is currently {order['status']}.\n\n"
        f"Restaurant: {order['restaurant']}\n"
        f"Items: {items}\n"
        f"Estimated delivery: {order['estimated_delivery']}"
    )
