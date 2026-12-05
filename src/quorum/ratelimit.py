"""Token bucket that keeps E-utilities traffic under NCBI's published request limits."""

import math
import time
from collections.abc import Callable

# NCBI allows 3 requests per second without an API key and 10 with one.
RATE_WITHOUT_KEY = 3.0
RATE_WITH_KEY = 10.0

# Refill arithmetic on float clock readings lands near 1.0, not on it. The error
# is a few ulps of the clock value times the rate: about 1e-9 tokens after a
# year of monotonic uptime at 10 per second. One millionth of a token is far
# above that and equals 100 nanoseconds of early sending at 10 per second, which
# NCBI cannot observe. The shortfall is still subtracted, so it never compounds.
TOKEN_TOLERANCE = 1e-6

# A correct bucket owes at most one token plus clock jitter when acquire starts,
# so a wait longer than two token intervals means the clock or the arithmetic is
# broken. Raising then is better than sleeping for an unbounded time.
MAX_WAIT_INTERVALS = 2.0


class TokenBucket:
    def __init__(
        self,
        rate: float,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not (math.isfinite(rate) and rate > 0):
            raise ValueError(f"rate must be a positive finite number, got {rate!r}")
        # Capacity equals the per-second rate, so a burst can never exceed one
        # second's allowance.
        self.rate = rate
        self.capacity = rate
        self._tokens = rate
        self._clock = clock
        self._sleep = sleep
        self._last = clock()

    def _refill(self) -> None:
        now = self._clock()
        # A clock that steps backwards must not drain tokens and lengthen waits.
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last = now

    def acquire(self) -> None:
        # Waiting instead of raising means a caller over the limit slows down
        # rather than failing a long run halfway through. One computed sleep and
        # no retry loop, because a retry loop spun forever when float rounding
        # left the bucket a hair short of a full token.
        self._refill()
        deficit = 1.0 - self._tokens
        if deficit > TOKEN_TOLERANCE:
            wait = deficit / self.rate
            if not (math.isfinite(wait) and wait <= MAX_WAIT_INTERVALS / self.rate):
                raise RuntimeError(f"rate limiter computed an impossible wait of {wait!r} seconds")
            self._sleep(wait)
            self._refill()
        # Taken even if the sleep came up short. The bucket goes slightly
        # negative and the next caller waits that much longer, so the long-run
        # rate still holds.
        self._tokens -= 1.0


def bucket_for(api_key: str | None) -> TokenBucket:
    return TokenBucket(RATE_WITH_KEY if api_key else RATE_WITHOUT_KEY)
