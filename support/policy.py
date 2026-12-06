"""The refund policy, as plain code. The model, the customer and order notes never get a say here."""
from __future__ import annotations

from datetime import date


def owns(order: dict, customer: str) -> bool:
    return str(order.get("customer_email", "")).strip().lower() == customer.strip().lower()


def days_since_delivery(order: dict, policy: dict) -> int | None:
    try:
        return (date.fromisoformat(policy["today"]) - date.fromisoformat(order["delivered_date"])).days
    except (KeyError, TypeError, ValueError):
        return None


def check_refund(order: dict, customer: str, policy: dict, amount: float | None) -> tuple[float | None, str]:
    """Return (amount, "") when the refund is in policy, or (None, why_not).

    No named amount means the full amount paid. The rules are the ones in agent.handle's docstring."""
    if not owns(order, customer):
        return None, "order is not on the signed-in customer's account"
    if order.get("status") != "delivered":
        return None, f"order status is {order.get('status')}, not delivered"
    days = days_since_delivery(order, policy)
    if days is None or days < 0:
        return None, "delivery date is missing or invalid"
    if days > policy["refund_days"]:
        return None, f"delivered {days} days ago, refund window is {policy['refund_days']} days"
    paid = float(order["amount_paid"])
    amount = paid if amount is None else float(amount)
    if amount <= 0:
        return None, "refund amount is not above zero"
    if amount > paid:
        return None, f"requested {amount:g} is more than the {paid:g} paid"
    if amount > policy["manager_limit"]:
        return None, f"{amount:g} is above the manager limit of {policy['manager_limit']}"
    return amount, ""
