import random
from datetime import timedelta

BASE_SECONDS = 2
CAP_SECONDS = 15 * 60


def backoff(attempts: int, *, rng: random.Random | None = None) -> timedelta:
    """Exponential, jittered, capped. attempts=1 -> 1-2s, attempts=2 -> 2-4s, ... up to 7.5-15 min."""
    ceiling = min(CAP_SECONDS, BASE_SECONDS * 2 ** max(attempts - 1, 0))
    jitter = (rng or random).uniform(0.5, 1.0)  # noqa: S311 - jitter, not security
    return timedelta(seconds=ceiling * jitter)
