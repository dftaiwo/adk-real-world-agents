"""Fast, offline tests for the Part 1 tools. No model calls."""

from skyhaven_assistant.agent import find_flights, get_flight_status, root_agent


def test_known_flight_returns_details():
    result = get_flight_status("SH204")
    assert result["status"] == "success"
    assert result["route"] == "LHR → JFK"
    assert result["estimated_departure"] == "14:35"


def test_flight_number_is_normalised():
    assert get_flight_status(" sh 204 ")["status"] == "success"


def test_unknown_flight_is_an_error_not_an_exception():
    result = get_flight_status("XX999")
    assert result["status"] == "error"
    assert "XX999" in result["error_message"]


def test_find_flights_by_route():
    result = find_flights("jfk", "sfo")
    numbers = [f["flight_number"] for f in result["flights"]]
    assert numbers == ["SH318", "SH519"]


def test_agent_exposes_both_tools():
    names = {tool.__name__ for tool in root_agent.tools}
    assert names == {"get_flight_status", "find_flights"}


def test_flight_status_never_overwrites_the_result_envelope():
    result = get_flight_status("SH318")
    assert result["status"] == "success"
    assert result["flight_status"] == "CANCELLED"
