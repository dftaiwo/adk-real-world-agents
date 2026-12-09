"""Synthetic order data for CartNest, a fictional online store.

In production these functions would call your order and returns services.
The agent code only ever goes through them, so swapping the fake data for a
real backend changes nothing above this file.
"""

from __future__ import annotations

import uuid
from datetime import date

# A fixed "today" keeps the demos and tests reproducible. Use the real clock
# (and the customer's time zone) in production.
STORE_TODAY = date(2026, 12, 9)

# Store-wide settings. The agent copies these into `app:` state on each run.
STORE_CONFIG = {"return_window_days": 30}

CUSTOMERS: dict[str, dict] = {
    "cust-ada": {"first_name": "Ada"},
    "cust-ben": {"first_name": "Ben"},
}

# `adk web` starts every conversation as user id "user". Map it to a demo
# customer so the Dev UI works. A real backend never needs this table: it
# passes the authenticated customer id as the user id.
DEMO_USER_ALIASES = {"user": "cust-ada"}

ORDERS: dict[str, dict] = {
    "CN-1001": {
        "customer_id": "cust-ada",
        "order_status": "DELIVERED",
        "placed_on": "2026-11-24",
        "delivered_on": "2026-11-28",
        "items": [
            {
                "sku": "KET-200",
                "name": "Halden electric kettle",
                "price": 39.00,
                "returnable": True,
            },
            {
                "sku": "MUG-4",
                "name": "Stoneware mug set (4)",
                "price": 24.00,
                "returnable": True,
            },
            {
                "sku": "BRD-ENG",
                "name": "Engraved chopping board",
                "price": 32.00,
                "returnable": False,
            },
        ],
    },
    "CN-1002": {
        "customer_id": "cust-ada",
        "order_status": "DELIVERED",
        "placed_on": "2026-09-30",
        "delivered_on": "2026-10-03",
        "items": [
            {
                "sku": "LMP-11",
                "name": "Arc desk lamp",
                "price": 58.00,
                "returnable": True,
            },
        ],
    },
    "CN-1003": {
        "customer_id": "cust-ada",
        "order_status": "IN_TRANSIT",
        "placed_on": "2026-12-07",
        "delivered_on": None,
        "items": [
            {
                "sku": "THR-02",
                "name": "Wool throw blanket",
                "price": 45.00,
                "returnable": True,
            },
        ],
    },
    "CN-2001": {
        "customer_id": "cust-ben",
        "order_status": "DELIVERED",
        "placed_on": "2026-11-30",
        "delivered_on": "2026-12-02",
        "items": [
            {
                "sku": "HDP-9",
                "name": "Wireless headphones",
                "price": 89.00,
                "returnable": True,
            },
        ],
    },
}

# Returns recorded by start_return, keyed by return-authorisation id.
RETURNS: dict[str, dict] = {}


def customer_for(user_id: str) -> str | None:
    """Map an authenticated user id to a CartNest customer id."""
    customer_id = DEMO_USER_ALIASES.get(user_id, user_id)
    return customer_id if customer_id in CUSTOMERS else None


def orders_for(customer_id: str) -> list[tuple[str, dict]]:
    return [
        (oid, o) for oid, o in ORDERS.items() if o["customer_id"] == customer_id
    ]


def owned_order(customer_id: str, order_id: str) -> dict | None:
    """Return the order only if this customer owns it; otherwise None."""
    order = ORDERS.get(order_id.strip().upper())
    if order is None or order["customer_id"] != customer_id:
        return None
    return order


def find_return(order_id: str, sku: str) -> tuple[str, dict] | None:
    for ra_id, record in RETURNS.items():
        if record["order_id"] == order_id and record["sku"] == sku:
            return ra_id, record
    return None


def record_return(
    customer_id: str, order_id: str, sku: str, reason: str
) -> str:
    ra_id = "RA-" + uuid.uuid4().hex[:8].upper()
    RETURNS[ra_id] = {
        "customer_id": customer_id,
        "order_id": order_id,
        "sku": sku,
        "reason": reason,
        "created_on": STORE_TODAY.isoformat(),
    }
    return ra_id
