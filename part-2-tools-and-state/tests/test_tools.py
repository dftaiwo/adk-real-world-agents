"""Fast, offline tests for the Part 2 tools. No model calls.

The tools receive a *real* google.adk Context, built over an in-memory session,
so state writes go through exactly the same State object ADK uses at run time.
"""

import pytest
from google.adk import Agent, Context
from google.adk.agents.invocation_context import InvocationContext
from google.adk.sessions import InMemorySessionService, Session
from google.adk.tools import FunctionTool
from pydantic import ValidationError

from cartnest_assistant import store_data
from cartnest_assistant.agent import root_agent
from cartnest_assistant.ticket import ReturnTicket
from cartnest_assistant.tools import (
    MAX_LOOKUPS_PER_TURN,
    get_order,
    list_my_orders,
    load_store_config,
    remember_contact_preference,
    start_return,
)


def make_context(
    user_id: str = "cust-ada", state: dict | None = None
) -> Context:
    """A real ADK Context for one invocation, as the authenticated backend would start it."""
    session = Session(
        id="s-1",
        app_name="cartnest_assistant",
        user_id=user_id,
        state=state or {},
    )
    invocation = InvocationContext(
        session_service=InMemorySessionService(),
        invocation_id="inv-1",
        agent=Agent(name="test_agent", model="gemini-3.5-flash"),
        session=session,
    )
    return Context(invocation)


@pytest.fixture(autouse=True)
def empty_returns():
    store_data.RETURNS.clear()
    yield
    store_data.RETURNS.clear()


# --- Identity comes from the session ----------------------------------------


def test_list_my_orders_only_shows_the_callers_orders():
    ids = [
        o["order_id"]
        for o in list_my_orders(make_context("cust-ada"))["orders"]
    ]
    assert ids == ["CN-1003", "CN-1001", "CN-1002"]
    ids = [
        o["order_id"]
        for o in list_my_orders(make_context("cust-ben"))["orders"]
    ]
    assert ids == ["CN-2001"]


def test_customer_cannot_read_another_customers_order():
    ben = make_context("cust-ben")
    result = get_order("CN-1001", ben)  # Ada's order id, passed explicitly
    assert result["status"] == "error"
    assert "Halden" not in str(result)
    assert "current_order_id" not in ben.state


def test_foreign_and_missing_orders_get_the_same_answer():
    foreign = get_order("CN-1001", make_context("cust-ben"))["error_message"]
    missing = get_order("CN-9999", make_context("cust-ben"))["error_message"]
    assert foreign.replace("CN-1001", "X") == missing.replace("CN-9999", "X")


def test_customer_cannot_return_another_customers_item():
    result = start_return(
        "CN-1001", "KET-200", "mine now", make_context("cust-ben")
    )
    assert result["status"] == "error"
    assert store_data.RETURNS == {}


def test_dev_ui_user_is_mapped_to_the_demo_customer():
    assert get_order("CN-1001", make_context("user"))["status"] == "success"


def test_unknown_user_gets_nothing():
    assert list_my_orders(make_context("mallory"))["status"] == "error"
    assert get_order("CN-1001", make_context("mallory"))["status"] == "error"


def test_model_never_sees_the_tool_context_parameter():
    for tool in root_agent.tools:
        schema = (
            FunctionTool(tool)._get_declaration().parameters_json_schema or {}
        )
        assert "tool_context" not in schema.get("properties", {})


# --- State scopes -------------------------------------------------------------


def test_get_order_remembers_the_current_order_in_session_state():
    ctx = make_context()
    get_order(" cn-1001 ", ctx)
    assert ctx.state["current_order_id"] == "CN-1001"
    assert ctx.actions.state_delta["current_order_id"] == "CN-1001"


def test_contact_preference_is_saved_in_user_state():
    ctx = make_context()
    assert remember_contact_preference("SMS", ctx)["status"] == "success"
    assert ctx.actions.state_delta == {"user:contact_channel": "sms"}


def test_invalid_contact_preference_is_not_saved():
    ctx = make_context()
    assert (
        remember_contact_preference("carrier pigeon", ctx)["status"] == "error"
    )
    assert "user:contact_channel" not in ctx.state


def test_lookup_cap_uses_temp_state():
    ctx = make_context()
    for _ in range(MAX_LOOKUPS_PER_TURN):
        assert get_order("CN-1001", ctx)["status"] == "success"
    assert get_order("CN-1001", ctx)["status"] == "error"
    assert ctx.state["temp:order_lookups"] == MAX_LOOKUPS_PER_TURN + 1


def test_callback_copies_store_config_into_app_state():
    ctx = make_context()
    load_store_config(ctx)
    assert ctx.actions.state_delta == {"app:return_window_days": 30}
    again = make_context(state={"app:return_window_days": 30})
    load_store_config(again)
    assert again.actions.state_delta == {}  # no event when nothing changed


# --- start_return validation ------------------------------------------------


def test_start_return_records_the_return():
    ctx = make_context()
    result = start_return("CN-1001", "ket-200", "Lid arrived cracked", ctx)
    assert result["status"] == "success"
    assert result["return_id"].startswith("RA-")
    assert result["refund_amount"] == 39.00
    record = store_data.RETURNS[result["return_id"]]
    assert (record["customer_id"], record["sku"]) == ("cust-ada", "KET-200")
    assert ctx.state["last_return_id"] == result["return_id"]


def test_repeat_return_is_idempotent():
    first = start_return("CN-1001", "KET-200", "cracked", make_context())
    second = start_return("CN-1001", "KET-200", "cracked", make_context())
    assert second["return_id"] == first["return_id"]
    assert second["already_requested"] is True
    assert len(store_data.RETURNS) == 1


def test_return_window_is_enforced():
    result = start_return(
        "CN-1002", "LMP-11", "changed my mind", make_context()
    )
    assert result["status"] == "error"
    assert "67 days ago" in result["error_message"]


def test_return_window_comes_from_app_state():
    ctx = make_context(state={"app:return_window_days": 90})
    assert (
        start_return("CN-1002", "LMP-11", "changed my mind", ctx)["status"]
        == "success"
    )


def test_personalised_items_cannot_be_returned():
    result = start_return(
        "CN-1001", "BRD-ENG", "wrong name engraved", make_context()
    )
    assert result["status"] == "error"
    assert "personalised" in result["error_message"]


def test_undelivered_orders_cannot_be_returned():
    assert (
        start_return("CN-1003", "THR-02", "too itchy", make_context())["status"]
        == "error"
    )


def test_return_needs_a_reason():
    assert (
        start_return("CN-1001", "MUG-4", "   ", make_context())["status"]
        == "error"
    )


# --- Structured output schema -------------------------------------------------


def test_return_ticket_rejects_unknown_categories():
    with pytest.raises(ValidationError):
        ReturnTicket(
            return_id="RA-1",
            order_id="CN-1001",
            sku="KET-200",
            reason_category="vibes",
            summary="x",
            needs_human_follow_up=False,
        )
