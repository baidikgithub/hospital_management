import pytest

from src.modules.queues.estimates import average_service_minutes, estimate_wait


def test_uses_default_until_there_are_enough_visits():
    assert average_service_minutes([2, 2], default=10) == 10
    assert average_service_minutes([4, 5, 6], default=10) == 5


def test_average_never_drops_below_a_minute():
    assert average_service_minutes([0.1, 0.1, 0.1], default=10) == 1


@pytest.mark.parametrize(
    ("ahead", "counters", "expected"),
    [
        (0, [], 0),  # nobody has opened a counter yet: assume one
        (3, [], 30),
        (0, [4], 4),  # next in line waits for the current visit to end
        (2, [4], 24),
        (0, [7, 2], 2),  # first counter to free up takes them
        (2, [0, 0], 10),  # two counters clear two people at a time
        (3, [5, 0], 15),
    ],
)
def test_estimate_wait(ahead, counters, expected):
    assert estimate_wait(ahead, 10, counters) == expected


def test_rounds_up():
    assert estimate_wait(1, 7.2, [0]) == 8
