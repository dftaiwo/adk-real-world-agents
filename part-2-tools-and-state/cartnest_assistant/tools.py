"""CartNest tools (Part 2).

Every tool works out *who* the customer is from the session (tool_context.user_id),
which your authenticated backend set when it started the run. The model only
ever supplies *what* the customer is asking about, such as an order number.
"""

from datetime import date

from google.adk import Context

from . import store_data as store

MAX_LOOKUPS_PER_TURN = 5
CONTACT_CHANNELS = ("email", "sms")


def _error(message: str) -> dict:
    return {"status": "error", "error_message": message}


def _not_found(order_id: str) -> dict:
    # Same answer whether the order does not exist or belongs to someone else,
    # so the model (and the customer) can never learn which.
    return _error(f"No order {order_id} was found on this account.")


def _customer_id(tool_context: Context) -> str | None:
    return store.customer_for(tool_context.user_id)


def list_my_orders(tool_context: Context) -> dict:
    """List the signed-in customer's orders, newest first.

    Use this when the customer asks about "my orders" or does not know an
    order number.

    Returns:
        A dict with "status" and a list of "orders", each with its id,
        status, order date and item names.
    """
    customer_id = _customer_id(tool_context)
    if customer_id is None:
        return _error("This conversation is not linked to a CartNest account.")
    orders = sorted(
        store.orders_for(customer_id),
        key=lambda o: o[1]["placed_on"],
        reverse=True,
    )
    return {
        "status": "success",
        "orders": [
            {
                "order_id": order_id,
                "order_status": order["order_status"],
                "placed_on": order["placed_on"],
                "items": [item["name"] for item in order["items"]],
            }
            for order_id, order in orders
        ],
    }


def get_order(order_id: str, tool_context: Context) -> dict:
    """Get one of the signed-in customer's orders, with its items and SKUs.

    Args:
        order_id: The CartNest order number, for example "CN-1001".

    Returns:
        A dict with "status": "success" and the order details, or
        "status": "error" and an "error_message".
    """
    # temp: state lives for this invocation only, so the cap resets every turn.
    lookups = tool_context.state.get("temp:order_lookups", 0) + 1
    tool_context.state["temp:order_lookups"] = lookups
    if lookups > MAX_LOOKUPS_PER_TURN:
        return _error(
            "Too many order lookups in one message. Ask which order they mean."
        )

    customer_id = _customer_id(tool_context)
    order = store.owned_order(customer_id, order_id) if customer_id else None
    if order is None:
        return _not_found(order_id)

    order_id = order_id.strip().upper()
    tool_context.state["current_order_id"] = order_id  # session state
    return {
        "status": "success",
        "order_id": order_id,
        "order_status": order["order_status"],
        "placed_on": order["placed_on"],
        "delivered_on": order["delivered_on"],
        "items": [
            {
                "sku": i["sku"],
                "name": i["name"],
                "price": i["price"],
                "returnable": i["returnable"],
            }
            for i in order["items"]
        ],
    }


def start_return(
    order_id: str, sku: str, reason: str, tool_context: Context
) -> dict:
    """Start a return for one item in one of the signed-in customer's orders.

    Only call this after the customer has said which item they want to return
    and why.

    Args:
        order_id: The CartNest order number, for example "CN-1001".
        sku: The item's SKU from get_order, for example "KET-200".
        reason: The customer's reason, in their own words.

    Returns:
        A dict with "status": "success" and a "return_id", or "status": "error"
        and an "error_message" explaining why the return is not allowed.
    """
    customer_id = _customer_id(tool_context)
    order = store.owned_order(customer_id, order_id) if customer_id else None
    if order is None:
        return _not_found(order_id)

    order_id, sku = order_id.strip().upper(), sku.strip().upper()
    item = next((i for i in order["items"] if i["sku"] == sku), None)
    if item is None:
        return _error(f"Order {order_id} has no item with SKU {sku}.")
    if not item["returnable"]:
        return _error(
            f"{item['name']} is personalised, so it cannot be returned."
        )
    if order["delivered_on"] is None:
        return _error(f"Order {order_id} has not been delivered yet.")

    default_window = store.STORE_CONFIG["return_window_days"]
    window = int(
        tool_context.state.get("app:return_window_days", default_window)
    )
    days = (store.STORE_TODAY - date.fromisoformat(order["delivered_on"])).days
    if days > window:
        return _error(
            f"Order {order_id} was delivered {days} days ago; returns close after {window} days."
        )

    reason = reason.strip()[:500]
    if not reason:
        return _error("Ask the customer why they are returning the item.")

    existing = store.find_return(order_id, sku)
    return_id = (
        existing[0]
        if existing
        else store.record_return(customer_id, order_id, sku, reason)
    )

    tool_context.state["current_order_id"] = order_id
    tool_context.state["last_return_id"] = return_id
    return {
        "status": "success",
        "return_id": return_id,
        "order_id": order_id,
        "item_name": item["name"],
        "refund_amount": item["price"],
        "already_requested": existing is not None,
        "next_step": "We will email a prepaid label. Drop the parcel off within 14 days.",
    }


def remember_contact_preference(channel: str, tool_context: Context) -> dict:
    """Save how the customer wants to hear about returns and refunds.

    Args:
        channel: Either "email" or "sms".

    Returns:
        A dict with "status" and the saved "contact_channel".
    """
    channel = channel.strip().lower()
    if channel not in CONTACT_CHANNELS:
        return _error(
            f"Contact channel must be one of: {', '.join(CONTACT_CHANNELS)}."
        )
    tool_context.state["user:contact_channel"] = channel  # follows the customer
    return {"status": "success", "contact_channel": channel}


def load_store_config(callback_context: Context) -> None:
    """before_agent_callback: copy store-wide settings into app: state."""
    for key, value in store.STORE_CONFIG.items():
        if callback_context.state.get(f"app:{key}") != value:
            callback_context.state[f"app:{key}"] = value
