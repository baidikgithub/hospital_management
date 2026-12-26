"""Wait-time arithmetic. Pure functions, no database."""

import heapq
import math
from collections.abc import Sequence

# Below this many finished visits, today's average is mostly noise.
MIN_SAMPLES = 3


def average_service_minutes(recent_minutes: Sequence[float], default: float) -> float:
    if len(recent_minutes) < MIN_SAMPLES:
        return float(default)
    return max(1.0, sum(recent_minutes) / len(recent_minutes))


def estimate_wait(people_ahead: int, average: float, counters_free_in: Sequence[float]) -> int:
    """Whole minutes until a person with `people_ahead` waiting in front of them is called.

    `counters_free_in` holds, per open counter, the minutes until it is free. Each
    person ahead takes the counter that frees up first and keeps it for `average`.
    """
    counters = list(counters_free_in) or [0.0]
    heapq.heapify(counters)
    for _ in range(people_ahead):
        heapq.heapreplace(counters, counters[0] + average)
    return math.ceil(counters[0])
