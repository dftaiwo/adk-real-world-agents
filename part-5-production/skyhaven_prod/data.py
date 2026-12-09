"""Synthetic SkyHaven Airways data for the Part 5 production desk.

Everything here is fictional. In production each function would call an
operations, reservations or baggage API.
"""

from __future__ import annotations

FLIGHTS: dict[str, dict] = {
    "SH204": {
        "origin": "LHR",
        "destination": "JFK",
        "departs": "2026-12-09 11:40",
        "arrives": "2026-12-09 14:55",
        "flight_status": "DELAYED",
        "estimated_departure": "2026-12-09 14:35",
        "reason": "Late inbound aircraft",
    },
    "SH318": {
        "origin": "JFK",
        "destination": "SFO",
        "departs": "2026-12-09 16:05",
        "arrives": "2026-12-09 19:30",
        "flight_status": "CANCELLED",
        "reason": "Crew availability",
    },
    "SH519": {
        "origin": "JFK",
        "destination": "SFO",
        "departs": "2026-12-09 19:45",
        "arrives": "2026-12-09 23:10",
        "flight_status": "ON_TIME",
    },
    "SH611": {
        "origin": "JFK",
        "destination": "SFO",
        "departs": "2026-12-10 07:10",
        "arrives": "2026-12-10 10:35",
        "flight_status": "ON_TIME",
    },
}

# Seats still for sale, per cabin.
SEATS: dict[str, dict[str, int]] = {
    "SH519": {"economy": 4, "business": 0},
    "SH611": {"economy": 31, "business": 6},
}

# Interline partner inventory (a separate system in real life).
PARTNER_FLIGHTS: dict[str, dict] = {
    "AU882": {
        "carrier": "Aurora Air",
        "origin": "JFK",
        "destination": "SFO",
        "departs": "2026-12-09 18:30",
        "arrives": "2026-12-09 21:55",
        "seats": {"economy": 2, "business": 1},
    },
    "AU890": {
        "carrier": "Aurora Air",
        "origin": "JFK",
        "destination": "SFO",
        "departs": "2026-12-09 21:15",
        "arrives": "2026-12-10 00:40",
        "seats": {"economy": 0, "business": 0},
    },
}

BOOKINGS: dict[str, dict] = {
    "SKY7Q2": {
        "passenger": "Ada Okafor",
        "flight": "SH318",
        "cabin": "economy",
        "owner": "user",
    },
    "SKY4M8": {
        "passenger": "Ben Carter",
        "flight": "SH204",
        "cabin": "business",
        "owner": "ben",
    },
    "SKY2B5": {
        "passenger": "Chen Wei",
        "flight": "SH519",
        "cabin": "economy",
        "owner": "chen",
    },
}

BAGS: dict[str, dict] = {
    "SH-BG-1042": {
        "booking": "SKY7Q2",
        "last_scan": "JFK baggage hall, belt 4",
        "scanned_at": "2026-12-09 15:02",
        "state": "HELD_FOR_REROUTE",
    },
}

ALLOWANCES: dict[str, dict] = {
    "economy": {"checked_bags": 1, "max_kg_per_bag": 23, "cabin_bags": 1},
    "business": {"checked_bags": 2, "max_kg_per_bag": 32, "cabin_bags": 2},
}


# Fare paid per booking, used to cap refunds.
FARES: dict[str, float] = {
    "SKY7Q2": 389.00,
    "SKY4M8": 2140.00,
    "SKY2B5": 412.50,
}

# Refunds issued (in production: the payments ledger).
REFUNDS: list[dict] = []


def normalise_ref(ref: str) -> str:
    return ref.strip().upper().replace(" ", "")
