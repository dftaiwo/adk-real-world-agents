"""Offline tests for the re-accommodation workflow's deterministic nodes.

Function nodes are plain Python, so the policy can be tested without a model.
"""

from skyhaven_desk import data
from skyhaven_reaccommodation.agent import (
    apply_rebooking_policy,
    confirm_choice,
    load_booking,
    rebook,
    root_agent,
    search_partners,
    search_skyhaven,
)


def only(events):
    events = list(events)
    assert len(events) == 1
    return events[0]


def test_cancelled_booking_routes_to_disrupted():
    event = only(load_booking("Hi, booking sky7q2 was cancelled"))
    assert event.actions.route == "disrupted"
    assert event.actions.state_delta["flight_number"] == "SH318"


def test_operating_flight_routes_to_unaffected():
    assert only(load_booking("SKY4M8")).actions.route == "unaffected"


def test_missing_reference_routes_to_not_found():
    assert (
        only(load_booking("my flight is cancelled!!")).actions.route
        == "not_found"
    )


def test_partner_search_skips_sold_out_flights():
    numbers = [o["flight_number"] for o in search_partners("SH318", "economy")]
    assert numbers == ["AU882"]


def test_policy_keeps_three_earliest_arrivals_across_carriers():
    found = {
        "search_skyhaven": search_skyhaven("SH318", "economy"),
        "search_partners": search_partners("SH318", "economy"),
    }
    event = only(apply_rebooking_policy(found))
    assert event.actions.route == "has_options"
    options = event.actions.state_delta["options"]
    assert [o["flight_number"] for o in options] == ["AU882", "SH519", "SH611"]
    assert [o["option"] for o in options] == [1, 2, 3]


def test_policy_escalates_when_nothing_is_available():
    event = only(
        apply_rebooking_policy({"search_skyhaven": [], "search_partners": []})
    )
    assert event.actions.route == "no_options"


OPTIONS = [
    {"option": 1, "flight_number": "AU882"},
    {"option": 2, "flight_number": "SH519"},
]


def test_choice_parsing_accepts_natural_replies():
    for reply, expected in [
        ("2", "SH519"),
        ("option 1", "AU882"),
        ("the second one please", "SH519"),
    ]:
        event = only(confirm_choice(reply, OPTIONS))
        assert event.actions.route == "valid"
        assert event.actions.state_delta["chosen"]["flight_number"] == expected


def test_choice_parsing_rejects_out_of_range():
    assert only(confirm_choice("7", OPTIONS)).actions.route == "invalid"


def test_rebook_moves_booking_and_takes_a_seat():
    chosen = {
        "flight_number": "SH519",
        "carrier": "SkyHaven",
        "departs": "2026-12-09 19:45",
    }
    only(rebook("SKY7Q2", "economy", chosen))
    assert data.BOOKINGS["SKY7Q2"]["flight"] == "SH519"
    assert data.SEATS["SH519"]["economy"] == 3


def test_workflow_is_a_graph_with_a_human_pause():
    assert root_agent.name == "skyhaven_reaccommodation"
    assert len(root_agent.edges) == 6


async def test_unrecognised_message_takes_the_safe_default_route():
    """Runs the real graph; this path makes no model call, so it works offline."""
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    runner = InMemoryRunner(agent=root_agent, app_name="wf")
    session = await runner.session_service.create_session(
        app_name="wf", user_id="user"
    )
    texts = []
    async for event in runner.run_async(
        user_id="user",
        session_id=session.id,
        new_message=types.Content(
            role="user", parts=[types.Part(text="my flight is cancelled")]
        ),
    ):
        if (
            event.content
            and event.content.parts
            and event.content.parts[0].text
        ):
            texts.append(event.content.parts[0].text)
    assert texts == [
        "I couldn't find a SkyHaven booking reference (it looks like SKY7Q2). Could you send it again?"
    ]
