"""Tools for the SkyHaven specialist agents."""

from __future__ import annotations

from .data import ALLOWANCES, BAGS, BOOKINGS, FLIGHTS, SEATS, normalise_ref


def get_flight_status(flight_number: str) -> dict:
    """Get the live status of a SkyHaven Airways flight.

    Args:
        flight_number: SkyHaven flight number, for example "SH204".

    Returns:
        "status": "success" with departure/arrival times and flight_status, or
        "status": "error" with an error_message.
    """
    number = normalise_ref(flight_number)
    flight = FLIGHTS.get(number)
    if flight is None:
        return {
            "status": "error",
            "error_message": f"No SkyHaven flight {number}.",
        }
    return {
        "status": "success",
        "flight_number": number,
        "route": f"{flight['origin']} → {flight['destination']}",
        "scheduled_departure": flight["departs"],
        "estimated_departure": flight.get(
            "estimated_departure", flight["departs"]
        ),
        "flight_status": flight["flight_status"],
        "reason": flight.get("reason"),
    }


def get_baggage_allowance(cabin: str) -> dict:
    """Get the checked and cabin baggage allowance for a cabin class.

    Args:
        cabin: "economy" or "business".
    """
    allowance = ALLOWANCES.get(cabin.strip().lower())
    if allowance is None:
        return {
            "status": "error",
            "error_message": "Cabin must be economy or business.",
        }
    return {
        "status": "success",
        "cabin": cabin.strip().lower(),
        "checked_bags": allowance["checked_bags"],
        "max_kg_per_bag": allowance["max_kg_per_bag"],
        "cabin_bags": allowance["cabin_bags"],
    }


def track_bag(bag_tag: str) -> dict:
    """Find the last scan of a checked bag.

    Args:
        bag_tag: The bag tag number printed on the receipt, e.g. "SH-BG-1042".
    """
    bag = BAGS.get(normalise_ref(bag_tag))
    if bag is None:
        return {
            "status": "error",
            "error_message": "No bag found with that tag.",
        }
    return {
        "status": "success",
        "last_scan": bag["last_scan"],
        "scanned_at": bag["scanned_at"],
        "bag_state": bag["state"],
    }


def get_booking(booking_ref: str) -> dict:
    """Look up a booking and the status of its flight.

    Args:
        booking_ref: Six-character booking reference, e.g. "SKY7Q2".
    """
    ref = normalise_ref(booking_ref)
    booking = BOOKINGS.get(ref)
    if booking is None:
        return {"status": "error", "error_message": f"No booking {ref}."}
    flight = FLIGHTS[booking["flight"]]
    return {
        "status": "success",
        "booking_ref": ref,
        "passenger": booking["passenger"],
        "flight_number": booking["flight"],
        "cabin": booking["cabin"],
        "flight_status": flight["flight_status"],
    }


def find_alternative_flights(booking_ref: str) -> dict:
    """List SkyHaven flights on the same route with seats in the booked cabin.

    Args:
        booking_ref: Six-character booking reference, e.g. "SKY7Q2".
    """
    ref = normalise_ref(booking_ref)
    booking = BOOKINGS.get(ref)
    if booking is None:
        return {"status": "error", "error_message": f"No booking {ref}."}
    current = FLIGHTS[booking["flight"]]
    options = [
        {
            "flight_number": number,
            "departs": f["departs"],
            "arrives": f["arrives"],
        }
        for number, f in FLIGHTS.items()
        if number != booking["flight"]
        and f["origin"] == current["origin"]
        and f["destination"] == current["destination"]
        and f["flight_status"] != "CANCELLED"
        and SEATS.get(number, {}).get(booking["cabin"], 0) > 0
    ]
    return {"status": "success", "cabin": booking["cabin"], "options": options}


def rebook_booking(booking_ref: str, new_flight_number: str) -> dict:
    """Move a booking onto a different SkyHaven flight.

    Only call this after the customer has explicitly chosen the new flight.

    Args:
        booking_ref: Six-character booking reference.
        new_flight_number: The flight the customer chose, e.g. "SH519".
    """
    ref, number = normalise_ref(booking_ref), normalise_ref(new_flight_number)
    booking = BOOKINGS.get(ref)
    if booking is None:
        return {"status": "error", "error_message": f"No booking {ref}."}
    if SEATS.get(number, {}).get(booking["cabin"], 0) <= 0:
        return {
            "status": "error",
            "error_message": f"No {booking['cabin']} seats on {number}.",
        }
    SEATS[number][booking["cabin"]] -= 1
    booking["flight"] = number
    return {
        "status": "success",
        "booking_ref": ref,
        "new_flight_number": number,
    }
