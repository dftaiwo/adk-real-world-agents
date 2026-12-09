"""Offline tests for the coordinator team's wiring and tools."""

from skyhaven_desk import data
from skyhaven_desk.agent import app, root_agent
from skyhaven_desk.tools import (
    find_alternative_flights,
    get_baggage_allowance,
    rebook_booking,
)


def test_coordinator_has_three_specialists_with_modes():
    modes = {agent.name: agent.mode for agent in root_agent.sub_agents}
    assert modes == {
        "flight_status_agent": "single_turn",
        "baggage_agent": "single_turn",
        "rebooking_agent": "task",
    }


def test_coordinator_only_has_auto_injected_delegation_tools():
    # ADK 2.x adds one delegation tool per sub-agent, named after it.
    assert sorted(tool.name for tool in root_agent.tools) == [
        "baggage_agent",
        "flight_status_agent",
        "rebooking_agent",
    ]


def test_app_enables_context_cache():
    assert app.context_cache_config is not None


def test_alternatives_respect_cabin_availability():
    options = find_alternative_flights("SKY7Q2")["options"]
    assert [o["flight_number"] for o in options] == ["SH519", "SH611"]
    data.SEATS["SH519"]["economy"] = 0
    options = find_alternative_flights("SKY7Q2")["options"]
    assert [o["flight_number"] for o in options] == ["SH611"]


def test_rebook_refuses_full_cabin():
    result = rebook_booking("SKY7Q2", "SH519")
    assert result["status"] == "success"
    data.SEATS["SH519"]["economy"] = 0
    assert rebook_booking("SKY2B5", "SH519")["status"] == "error"


def test_allowance_result_is_built_explicitly():
    assert get_baggage_allowance("Business") == {
        "status": "success",
        "cabin": "business",
        "checked_bags": 2,
        "max_kg_per_bag": 32,
        "cabin_bags": 2,
    }
