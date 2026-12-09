"""Re-accommodation workflow for disrupted SkyHaven passengers (Part 3).

A graph Workflow: deterministic code makes every decision (is the booking
disrupted? which flights are allowed? did the customer pick a valid option?)
and the model is used for the one thing it is best at — writing the message.
"""

from __future__ import annotations

import os
import re
from typing import Any

from google.adk import Agent, Event, Workflow
from google.adk.events import RequestInput
from google.adk.workflow import DEFAULT_ROUTE, JoinNode

from skyhaven_desk.data import BOOKINGS, FLIGHTS, PARTNER_FLIGHTS, SEATS

MODEL = os.getenv("ADK_MODEL", "gemini-3.5-flash")
BOOKING_REF = re.compile(r"\bSKY[A-Z0-9]{3}\b")
MAX_OPTIONS = 3


def load_booking(node_input: Any):
    """Find the booking reference in the customer's message and check its flight."""
    text = node_input if isinstance(node_input, str) else str(node_input)
    match = BOOKING_REF.search(text.upper())
    booking = BOOKINGS.get(match.group(0)) if match else None
    if booking is None:
        yield Event(route="not_found")
        return
    flight = FLIGHTS[booking["flight"]]
    yield Event(
        state={
            "booking_ref": match.group(0),
            "passenger": booking["passenger"],
            "cabin": booking["cabin"],
            "flight_number": booking["flight"],
            "disruption_reason": flight.get("reason", ""),
        },
        route="disrupted"
        if flight["flight_status"] == "CANCELLED"
        else "unaffected",
    )


def explain_not_found():
    yield Event(
        message="I couldn't find a SkyHaven booking reference (it looks like SKY7Q2). Could you send it again?"
    )


def explain_unaffected(flight_number: str):
    yield Event(
        message=f"Good news: {flight_number} is still operating, so your booking doesn't need to change."
    )


def search_skyhaven(flight_number: str, cabin: str) -> list[dict]:
    """Same-route SkyHaven flights with a seat in the booked cabin."""
    cancelled = FLIGHTS[flight_number]
    return [
        {
            "flight_number": n,
            "carrier": "SkyHaven",
            "departs": f["departs"],
            "arrives": f["arrives"],
        }
        for n, f in FLIGHTS.items()
        if f["origin"] == cancelled["origin"]
        and f["destination"] == cancelled["destination"]
        and f["flight_status"] != "CANCELLED"
        and SEATS.get(n, {}).get(cabin, 0) > 0
    ]


def search_partners(flight_number: str, cabin: str) -> list[dict]:
    """Interline partner flights on the same route with a seat in the booked cabin."""
    cancelled = FLIGHTS[flight_number]
    return [
        {
            "flight_number": n,
            "carrier": f["carrier"],
            "departs": f["departs"],
            "arrives": f["arrives"],
        }
        for n, f in PARTNER_FLIGHTS.items()
        if f["origin"] == cancelled["origin"]
        and f["destination"] == cancelled["destination"]
        and f["seats"].get(cabin, 0) > 0
    ]


def apply_rebooking_policy(node_input: dict[str, list[dict]]):
    """Merge both searches and keep the earliest arrivals.

    Policy lives in code, not in a prompt: it is reviewed, versioned and tested.
    """
    merged = node_input["search_skyhaven"] + node_input["search_partners"]
    options = sorted(merged, key=lambda o: o["arrives"])[:MAX_OPTIONS]
    if not options:
        yield Event(route="no_options")
        return
    numbered = [{"option": i + 1, **o} for i, o in enumerate(options)]
    yield Event(state={"options": numbered}, route="has_options")


def escalate_to_human(booking_ref: str):
    yield Event(
        message=(
            f"I'm sorry — there are no seats left on today's alternatives for {booking_ref}. "
            "I've passed your booking to our disruption team, who will contact you within the hour."
        )
    )


write_offer = Agent(
    name="write_offer",
    model=MODEL,
    instruction="""
Write a short, warm message to {passenger}, whose SkyHaven flight {flight_number}
was cancelled (reason: {disruption_reason}). Apologise once.
List these rebooking options exactly as given, one per line, with option
number, carrier, flight number, departure and arrival time:
{options}
End by asking them to reply with the option number they want.
Do not add options, prices or promises that are not listed above.
""",
    output_key="offer_text",
)


def ask_customer(options: list[dict]):
    """Pause the workflow until the customer picks an option."""
    yield RequestInput(
        message=f"Reply with the option number (1–{len(options)}) you would like.",
        payload={"options": options},
    )


def confirm_choice(node_input: Any, options: list[dict]):
    """Accept '2', 'option 2', 'the second one is fine'... and nothing invalid."""
    words = {
        "first": 1,
        "second": 2,
        "third": 3,
        "one": 1,
        "two": 2,
        "three": 3,
    }
    text = str(node_input).lower()
    digits = re.findall(r"\d+", text)
    choice = (
        int(digits[0])
        if digits
        else next((v for k, v in words.items() if k in text), None)
    )
    chosen = next((o for o in options if o["option"] == choice), None)
    if chosen is None:
        yield Event(
            message=f"Please reply with an option number between 1 and {len(options)}.",
            route="invalid",
        )
        return
    yield Event(state={"chosen": chosen}, route="valid")


def rebook(booking_ref: str, cabin: str, chosen: dict):
    """Commit the change. In production: the reservation system's API."""
    if chosen["carrier"] == "SkyHaven":
        SEATS[chosen["flight_number"]][cabin] -= 1
    else:
        PARTNER_FLIGHTS[chosen["flight_number"]]["seats"][cabin] -= 1
    BOOKINGS[booking_ref]["flight"] = chosen["flight_number"]
    yield Event(
        message=(
            f"Done — {booking_ref} is now on {chosen['carrier']} {chosen['flight_number']}, "
            f"departing {chosen['departs']}. Your new boarding pass is on its way by email."
        )
    )


join_searches = JoinNode(name="join_searches")

root_agent = Workflow(
    name="skyhaven_reaccommodation",
    edges=[
        ("START", load_booking),
        (
            load_booking,
            {
                DEFAULT_ROUTE: explain_not_found,
                "unaffected": explain_unaffected,
                "disrupted": (search_skyhaven, search_partners),
            },
        ),
        (
            (search_skyhaven, search_partners),
            join_searches,
            apply_rebooking_policy,
        ),
        (
            apply_rebooking_policy,
            {
                DEFAULT_ROUTE: escalate_to_human,
                "has_options": write_offer,
            },
        ),
        (write_offer, ask_customer, confirm_choice),
        (confirm_choice, {DEFAULT_ROUTE: ask_customer, "valid": rebook}),
    ],
)
