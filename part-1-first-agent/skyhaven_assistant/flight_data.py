"""Synthetic flight data for SkyHaven Airways (a fictional airline).

In production these functions would call your operations API. Keeping the
data access behind small functions means the agent code never changes when
you swap the fake data for a real backend.
"""

FLIGHTS: dict[str, dict] = {
    "SH101": {
        "route": "LOS → LHR",
        "origin": "LOS",
        "destination": "LHR",
        "scheduled_departure": "09:15",
        "estimated_departure": "09:15",
        "gate": "E12",
        "flight_status": "ON_TIME",
    },
    "SH204": {
        "route": "LHR → JFK",
        "origin": "LHR",
        "destination": "JFK",
        "scheduled_departure": "11:40",
        "estimated_departure": "14:35",
        "gate": "B32",
        "flight_status": "DELAYED",
        "reason": "Late inbound aircraft",
    },
    "SH318": {
        "route": "JFK → SFO",
        "origin": "JFK",
        "destination": "SFO",
        "scheduled_departure": "16:05",
        "estimated_departure": None,
        "gate": None,
        "flight_status": "CANCELLED",
        "reason": "Crew availability",
    },
    "SH422": {
        "route": "LHR → JFK",
        "origin": "LHR",
        "destination": "JFK",
        "scheduled_departure": "17:20",
        "estimated_departure": "17:20",
        "gate": "B40",
        "flight_status": "ON_TIME",
    },
    "SH519": {
        "route": "JFK → SFO",
        "origin": "JFK",
        "destination": "SFO",
        "scheduled_departure": "19:45",
        "estimated_departure": "19:45",
        "gate": "C7",
        "flight_status": "ON_TIME",
    },
}


def lookup_flight(flight_number: str) -> dict | None:
    return FLIGHTS.get(flight_number.strip().upper().replace(" ", ""))


def flights_between(origin: str, destination: str) -> list[tuple[str, dict]]:
    origin, destination = origin.strip().upper(), destination.strip().upper()
    return [
        (number, flight)
        for number, flight in FLIGHTS.items()
        if flight["origin"] == origin and flight["destination"] == destination
    ]
