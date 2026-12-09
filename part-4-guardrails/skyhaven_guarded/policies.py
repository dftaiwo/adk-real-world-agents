"""Business policies enforced in code, before a tool runs.

These are the rules an airline's operations and legal teams sign off. They live
in code (reviewed, versioned, unit-tested) instead of in a prompt.
"""

from __future__ import annotations

from typing import Any

from google.adk import Context
from google.adk.tools.base_tool import BaseTool

from .data import BOOKINGS, FARES, FLIGHTS, REFUNDS, normalise_ref

REFUND_APPROVAL_THRESHOLD = 150.00  # above this, a human must approve
REFUND_HARD_LIMIT = 1000.00  # above this, the agent may not refund at all
DISRUPTED = {"CANCELLED", "DELAYED"}


def refund_needs_approval(booking_ref: str, amount: float, reason: str) -> bool:
    """require_confirmation callable: small refunds go straight through."""
    return amount > REFUND_APPROVAL_THRESHOLD


def disruption_policy(
    tool: BaseTool, args: dict[str, Any], tool_context: Context
) -> dict | None:
    """before_tool_callback for rebooking_agent.

    Returning a dict skips the tool and hands that dict to the model as the
    tool's result. Returning None lets the call proceed.
    """
    if tool.name not in {"rebook_booking", "issue_refund"}:
        return None
    ref = normalise_ref(args.get("booking_ref", ""))
    booking = BOOKINGS.get(ref)
    if booking is None:
        return None  # the tool itself reports "not found"
    flight_status = FLIGHTS[booking["flight"]]["flight_status"]

    if tool.name == "rebook_booking" and flight_status not in DISRUPTED:
        return _refuse(
            "Free rebooking is only available for delayed or cancelled flights. "
            "Offer to connect the customer with a human agent for a paid change."
        )

    if tool.name == "issue_refund":
        amount = float(args.get("amount", 0))
        already = sum(r["amount"] for r in REFUNDS if r["booking_ref"] == ref)
        if flight_status != "CANCELLED":
            return _refuse(
                "Refunds through chat are only available for cancelled flights."
            )
        if amount <= 0:
            return _refuse("The refund amount must be positive.")
        if amount > REFUND_HARD_LIMIT:
            return _refuse(
                f"Refunds above ${REFUND_HARD_LIMIT:,.0f} must be handled by a human agent. "
                "Tell the customer a colleague will contact them."
            )
        if already + amount > FARES[ref]:
            return _refuse(
                f"The refund would exceed the fare paid (${FARES[ref]:,.2f}, "
                f"${already:,.2f} already refunded)."
            )
    return None


def _refuse(reason: str) -> dict:
    return {"status": "blocked_by_policy", "error_message": reason}
