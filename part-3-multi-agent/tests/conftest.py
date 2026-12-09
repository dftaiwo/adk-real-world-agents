import copy

import pytest

from skyhaven_desk import data


@pytest.fixture(autouse=True)
def fresh_data():
    """Tools mutate the in-memory 'database'; restore it after every test."""
    snapshot = {
        name: copy.deepcopy(getattr(data, name))
        for name in ("BOOKINGS", "SEATS", "PARTNER_FLIGHTS")
    }
    yield
    for name, value in snapshot.items():
        target = getattr(data, name)
        target.clear()
        target.update(value)
