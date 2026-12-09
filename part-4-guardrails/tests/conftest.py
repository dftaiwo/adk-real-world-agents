import copy

import pytest

from skyhaven_guarded import data


@pytest.fixture(autouse=True)
def fresh_data():
    """Tools mutate the in-memory 'database'; restore it after every test."""
    names = ("BOOKINGS", "SEATS", "PARTNER_FLIGHTS", "REFUNDS")
    snapshot = {name: copy.deepcopy(getattr(data, name)) for name in names}
    yield
    for name, value in snapshot.items():
        target = getattr(data, name)
        target.clear()
        if isinstance(target, list):
            target.extend(value)
        else:
            target.update(value)
